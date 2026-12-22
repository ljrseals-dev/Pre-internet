"""Resumable metadata discovery with transactional checkpoint persistence."""
from __future__ import annotations
import json, sqlite3, time, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from .adapters import ADAPTERS, SourceAdapter
from .catalog import Catalog

RIGHTS_STATES = {"unknown","metadata_only","review_required","approved","restricted","prohibited","public_domain_verified","license_verified"}
def utc_now(): return datetime.now(timezone.utc).isoformat()

def parse_date_precision(value):
    """Preserve original date precision rather than inventing an exact timestamp."""
    import re
    if not value: return {"original":value,"precision":"unknown","start":None,"end":None}
    raw=value.strip()
    if re.fullmatch(r"\d{4}",raw): return {"original":value,"precision":"year","start":raw+"-01-01","end":raw+"-12-31"}
    if re.fullmatch(r"\d{4}-\d{2}",raw): return {"original":value,"precision":"month","start":raw+"-01","end":None}
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}",raw): return {"original":value,"precision":"day","start":raw,"end":raw}
    try:
        datetime.fromisoformat(raw.replace("Z","+00:00"))
        return {"original":value,"precision":"timestamp","start":raw,"end":raw}
    except ValueError: return {"original":value,"precision":"approximate","start":None,"end":None}

MIGRATION_2 = """
CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS canonical_entities(entity_id TEXT PRIMARY KEY, entity_type TEXT NOT NULL, canonical_json TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS source_record_entities(source_id TEXT NOT NULL, source_record_id TEXT NOT NULL, entity_id TEXT NOT NULL REFERENCES canonical_entities(entity_id), relation TEXT NOT NULL DEFAULT 'candidate', PRIMARY KEY(source_id,source_record_id,entity_id));
CREATE TABLE IF NOT EXISTS normalized_dates(source_id TEXT NOT NULL, source_record_id TEXT NOT NULL, date_kind TEXT NOT NULL, original_value TEXT, precision TEXT NOT NULL, start_value TEXT, end_value TEXT, PRIMARY KEY(source_id,source_record_id,date_kind));
CREATE INDEX IF NOT EXISTS idx_normalized_dates_start ON normalized_dates(date_kind,start_value);
CREATE INDEX IF NOT EXISTS idx_normalized_dates_precision ON normalized_dates(precision,date_kind);
CREATE TABLE IF NOT EXISTS rights_decisions(decision_id TEXT PRIMARY KEY, source_id TEXT NOT NULL, source_record_id TEXT NOT NULL, rights_status TEXT NOT NULL, evidence_json TEXT NOT NULL, reviewer TEXT NOT NULL, decided_at TEXT NOT NULL, supersedes_decision_id TEXT);
CREATE INDEX IF NOT EXISTS idx_rights_record ON rights_decisions(source_id,source_record_id,decided_at);
CREATE TABLE IF NOT EXISTS discovery_jobs(job_id TEXT PRIMARY KEY, source_id TEXT NOT NULL, status TEXT NOT NULL, query_json TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, records_seen INTEGER NOT NULL DEFAULT 0, pages_committed INTEGER NOT NULL DEFAULT 0, error TEXT);
CREATE INDEX IF NOT EXISTS idx_jobs_source ON discovery_jobs(source_id,started_at);
CREATE TABLE IF NOT EXISTS discovery_checkpoints(source_id TEXT PRIMARY KEY, checkpoint_json TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS checkpoint_history(history_id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL, source_id TEXT NOT NULL, checkpoint_json TEXT NOT NULL, committed_at TEXT NOT NULL, record_count INTEGER NOT NULL);
"""

class DiscoveryStore:
    def __init__(self,database):
        self.path=Path(database); self.path.parent.mkdir(parents=True,exist_ok=True)
        Catalog(self.path).close()  # create/retain the legacy catalog tables before additive migration
        self.db=sqlite3.connect(str(self.path),timeout=30); self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON"); self.db.execute("PRAGMA busy_timeout=30000"); self.db.execute("PRAGMA journal_mode=WAL")
        self.migrate()
    def close(self): self.db.close()
    def __enter__(self): return self
    def __exit__(self,*args): self.close()
    def migrate(self):
        with self.db:
            self.db.executescript(MIGRATION_2)
            self.db.execute("INSERT OR IGNORE INTO schema_migrations VALUES (?,?)",(2,utc_now()))
            from .global_catalog import migrate_global_schema
            migrate_global_schema(self.db)
            valid=tuple(sorted(RIGHTS_STATES))
            placeholders=",".join("?" for _ in valid)
            legacy=self.db.execute(f"SELECT source_id,source_record_id,rights_status,payload_json FROM source_records WHERE rights_status NOT IN ({placeholders})",valid).fetchall()
            for row in legacy:
                payload=json.loads(row["payload_json"])
                payload.setdefault("legacy_rights_status",row["rights_status"])
                payload["rights_status"]="review_required"
                self.db.execute("UPDATE source_records SET rights_status=?,payload_json=? WHERE source_id=? AND source_record_id=?",
                                ("review_required",json.dumps(payload,ensure_ascii=False,sort_keys=True),row["source_id"],row["source_record_id"]))
    def checkpoint(self,source_id,scope=None):
        key=scope or source_id
        row=self.db.execute("SELECT checkpoint_json FROM discovery_checkpoints WHERE source_id=?",(key,)).fetchone()
        return json.loads(row["checkpoint_json"]) if row else None
    def start_job(self,source_id,query):
        job=str(uuid.uuid4())
        with self.db: self.db.execute("INSERT INTO discovery_jobs(job_id,source_id,status,query_json,started_at) VALUES (?,?,?,?,?)",(job,source_id,"running",json.dumps(dict(query),sort_keys=True),utc_now()))
        return job
    def persist_page(self,job_id,source_id,records,checkpoint,checkpoint_key=None):
        now=utc_now()
        with self.db:
            for record in records:
                record.setdefault("ingested_at",now)
                rid=record.get("id")
                if not isinstance(rid,str) or not rid: raise ValueError("normalized record requires id")
                if record.get("source_repository") != source_id: raise ValueError("source identity mismatch")
                provenance=record.get("provenance")
                if not isinstance(provenance,dict) or not provenance.get("source_url"): raise ValueError("provenance.source_url required")
                rights=record.get("rights_status","unknown")
                if rights not in RIGHTS_STATES: raise ValueError("invalid rights status")
                decision=record.get("rights_decision") or {}
                if rights in {"approved","public_domain_verified","license_verified"} and (decision.get("status")!=rights or not decision.get("reviewer") or not decision.get("evidence")):
                    raise ValueError("approved or verified rights require a matching evidence-backed rights_decision")
                old=self.db.execute("SELECT first_seen_at FROM source_records WHERE source_id=? AND source_record_id=?",(source_id,rid)).fetchone()
                first=old["first_seen_at"] if old else now
                self.db.execute("""INSERT INTO source_records(source_id,source_record_id,title,description,platform,published_at,rights_status,download_status,ocr_status,payload_json,first_seen_at,last_seen_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(source_id,source_record_id) DO UPDATE SET title=excluded.title,description=excluded.description,platform=excluded.platform,published_at=excluded.published_at,rights_status=excluded.rights_status,payload_json=excluded.payload_json,last_seen_at=excluded.last_seen_at""",
                (source_id,rid,record.get("title"),record.get("description"),record.get("platform"),record.get("published_at"),rights,"pending",record.get("ocr_status","not_processed"),json.dumps(record,ensure_ascii=False,sort_keys=True),first,now))
                if self.db.execute("SELECT 1 FROM sqlite_master WHERE type=? AND name=?",( "table", "source_records_fts")).fetchone():
                    self.db.execute("DELETE FROM source_records_fts WHERE source_id=? AND source_record_id=?",(source_id,rid))
                    self.db.execute("INSERT INTO source_records_fts VALUES(?,?,?,?)",(source_id,rid,record.get("title") or "",record.get("description") or ""))
                extra=record.get("extra") or {}
                for date_kind in ("created_at","published_at","captured_at","digitized_at","modified_at","ingested_at"):
                    if date_kind not in record and f"{date_kind}_original" not in extra: continue
                    date=parse_date_precision(extra.get(f"{date_kind}_original") or record.get(date_kind))
                    self.db.execute("""INSERT INTO normalized_dates VALUES(?,?,?,?,?,?,?) ON CONFLICT(source_id,source_record_id,date_kind) DO UPDATE SET original_value=excluded.original_value,precision=excluded.precision,start_value=excluded.start_value,end_value=excluded.end_value""",
                    (source_id,rid,date_kind,date["original"],date["precision"],date["start"],date["end"]))
                if source_id=="common-crawl" and extra.get("warc_filename"):
                    from .global_catalog import add_website_capture
                    add_website_capture(self.db,{"source_id":source_id,"source_record_id":rid,
                        "original_url":record["url"],"captured_at":extra.get("timestamp_raw") or record.get("captured_at") or "",
                        "crawl_id":extra.get("crawl_id") or "unknown","mime_type":extra.get("mime_type"),
                        "http_status":int(extra["http_status"]) if str(extra.get("http_status","")).isdigit() else None,
                        "digest":extra.get("digest"),"warc_filename":extra.get("warc_filename"),
                        "warc_offset":extra.get("warc_offset"),"warc_length":extra.get("warc_length"),
                        "provenance":record["provenance"]})
                if source_id in {"wikidata","wikidata-dump"}:
                    from .global_catalog import upsert_entity
                    entity_data=extra.get("entity_data") or {}
                    entity_type="wikidata_property" if extra.get("type")=="property" or entity_data.get("type")=="property" else "wikidata_item"
                    entity_id=upsert_entity(self.db,entity_type,record,entity_id=rid)
                    self.db.execute("INSERT OR IGNORE INTO entity_identifiers(namespace,identifier,entity_id,source_id,evidence_json) VALUES(?,?,?,?,?)",
                                    ("wikidata_entity_id",rid,entity_id,source_id,json.dumps(record.get("provenance",{}),sort_keys=True)))
            if checkpoint is not None:
                encoded=json.dumps(checkpoint,sort_keys=True)
                key=checkpoint_key or source_id
                self.db.execute("INSERT INTO discovery_checkpoints VALUES(?,?,?) ON CONFLICT(source_id) DO UPDATE SET checkpoint_json=excluded.checkpoint_json,updated_at=excluded.updated_at",(key,encoded,now))
                self.db.execute("INSERT INTO checkpoint_history(job_id,source_id,checkpoint_json,committed_at,record_count) VALUES(?,?,?,?,?)",(job_id,source_id,encoded,now,len(records)))
            self.db.execute("UPDATE discovery_jobs SET records_seen=records_seen+?,pages_committed=pages_committed+1 WHERE job_id=?",(len(records),job_id))
    def record_rights_decision(self,source_id,record_id,status,evidence,reviewer,supersedes=None):
        if status not in RIGHTS_STATES: raise ValueError("invalid rights status")
        if not isinstance(evidence,(dict,list)) or not evidence: raise ValueError("rights evidence must be a non-empty object or list")
        if not isinstance(reviewer,str) or not reviewer.strip(): raise ValueError("reviewer is required")
        decision=str(uuid.uuid4()); now=utc_now()
        with self.db:
            if supersedes and not self.db.execute("SELECT 1 FROM rights_decisions WHERE decision_id=? AND source_id=? AND source_record_id=?",(supersedes,source_id,record_id)).fetchone():
                raise ValueError("superseded decision does not belong to this record")
            current=self.db.execute("SELECT rights_status FROM source_records WHERE source_id=? AND source_record_id=?",(source_id,record_id)).fetchone()
            if current and current["rights_status"] in {"restricted","prohibited"} and status != current["rights_status"]:
                raise ValueError("restricted/prohibited source records cannot be overridden")
            prior=self.db.execute("SELECT rights_status FROM rights_decisions WHERE source_id=? AND source_record_id=? ORDER BY decided_at DESC LIMIT 1",(source_id,record_id)).fetchone()
            if prior and prior["rights_status"] in {"restricted","prohibited"} and status != prior["rights_status"]:
                raise ValueError("restricted/prohibited rights decisions cannot be overridden")
            self.db.execute("INSERT INTO rights_decisions VALUES(?,?,?,?,?,?,?,?)",(decision,source_id,record_id,status,json.dumps(evidence,sort_keys=True),reviewer,now,supersedes))
            row=self.db.execute("SELECT payload_json FROM source_records WHERE source_id=? AND source_record_id=?",(source_id,record_id)).fetchone()
            if row:
                payload=json.loads(row["payload_json"])
                payload["rights_status"]=status
                payload["rights_decision"]={"status":status,"evidence":evidence,"reviewer":reviewer,"decided_at":now,"decision_id":decision}
                self.db.execute("UPDATE source_records SET rights_status=?,payload_json=?,last_seen_at=? WHERE source_id=? AND source_record_id=?",(status,json.dumps(payload,ensure_ascii=False,sort_keys=True),now,source_id,record_id))
        return decision
    def job(self,job_id):
        row=self.db.execute("SELECT * FROM discovery_jobs WHERE job_id=?",(job_id,)).fetchone()
        return dict(row) if row else None
    def finish_job(self,job_id,status,error=None):
        with self.db: self.db.execute("UPDATE discovery_jobs SET status=?,finished_at=?,error=? WHERE job_id=?",(status,utc_now(),error,job_id))

class DiscoveryRunner:
    def __init__(self,store,adapters=None): self.store=store; self.adapters=dict(adapters or {k:v() for k,v in ADAPTERS.items()})
    def run(self,source_id,query,*,limit=500,max_runtime=60.0,dry_run=True,network_authorized=False,retry_limit=3,request_delay=None,resume_job_id=None):
        if source_id not in self.adapters: raise KeyError(f"unknown or unimplemented source: {source_id}")
        if limit<1 or max_runtime<=0 or retry_limit<0 or (request_delay is not None and request_delay<0): raise ValueError("invalid execution bounds")
        adapter=self.adapters[source_id]; adapter.validate_configuration(query)
        if request_delay is None: request_delay=float(getattr(adapter,"request_delay_seconds",1.0))
        if dry_run: return {"status":"dry_run","source_id":source_id,"limit":limit,"network_requested":False}
        if not network_authorized: raise PermissionError("network discovery requires explicit authorization")
        if resume_job_id:
            prior=self.store.job(resume_job_id)
            if prior is None or prior["source_id"] != source_id: raise ValueError("resume job does not match source")
            job=resume_job_id
            with self.store.db: self.store.db.execute("UPDATE discovery_jobs SET status=?,finished_at=NULL,error=NULL WHERE job_id=?",("running",job))
        else:
            job=self.store.start_job(source_id,query)
        import hashlib
        query_fingerprint=hashlib.sha256(json.dumps(dict(query),sort_keys=True,separators=(",",":")).encode()).hexdigest()
        checkpoint_key=f"{source_id}:{query_fingerprint}"
        checkpoint=self.store.checkpoint(source_id,checkpoint_key)
        started=time.monotonic(); seen=0; complete=False
        try:
            while seen<limit and not complete and time.monotonic()-started<max_runtime:
                page=None
                for attempt in range(retry_limit+1):
                    try:
                        request_query=dict(query); request_query["_remaining_limit"]=limit-seen
                        page=adapter.discover(request_query,checkpoint); break
                    except Exception:
                        if attempt==retry_limit: raise
                        time.sleep(min(2**attempt,30))
                if page is None: raise RuntimeError("adapter returned no page")
                # Do not commit a page checkpoint when its full page cannot be persisted.
                if len(page.records) > limit-seen:
                    break
                normalized=[]
                for item in page.records:
                    record=adapter.normalize(item); record.setdefault("source_repository",source_id); record.setdefault("rights_status","unknown")
                    record["provenance"]=dict(record.get("provenance") or {})
                    record["provenance"].update({"discovery_job_id":job,"discovered_at":utc_now(),"source_api_version":adapter.api_version,"normalization_version":1,"source_checkpoint":checkpoint})
                    normalized.append(record)
                self.store.persist_page(job,source_id,normalized,page.checkpoint,checkpoint_key=checkpoint_key)
                seen+=len(normalized); checkpoint=page.checkpoint; complete=page.complete or not page.records
                if request_delay and not complete: time.sleep(request_delay)
            status="completed" if complete else "bounded"
            self.store.finish_job(job,status)
            return {"job_id":job,"source_id":source_id,"status":status,"records_seen":seen,"checkpoint":checkpoint}
        except Exception as exc:
            self.store.finish_job(job,"failed",str(exc)); raise
