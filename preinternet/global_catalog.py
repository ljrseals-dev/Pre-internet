"""Normalized global entities, website captures, downloadable resources and streaming imports."""
from __future__ import annotations
import csv, hashlib, json, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

def utc_now():
    return datetime.now(timezone.utc).isoformat()

GLOBAL_SCHEMA_V3 = """
CREATE TABLE IF NOT EXISTS entities(
 entity_id TEXT PRIMARY KEY, entity_type TEXT NOT NULL, canonical_json TEXT NOT NULL,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS entity_identifiers(
 namespace TEXT NOT NULL, identifier TEXT NOT NULL, entity_id TEXT NOT NULL REFERENCES entities(entity_id),
 source_id TEXT, evidence_json TEXT NOT NULL DEFAULT '{}',
 PRIMARY KEY(namespace,identifier,entity_id)
);
CREATE INDEX IF NOT EXISTS idx_entity_identifiers_lookup ON entity_identifiers(namespace,identifier);
CREATE TABLE IF NOT EXISTS entity_relationships(
 subject_entity_id TEXT NOT NULL REFERENCES entities(entity_id),
 predicate TEXT NOT NULL, object_entity_id TEXT NOT NULL REFERENCES entities(entity_id),
 evidence_json TEXT NOT NULL DEFAULT '{}',
 PRIMARY KEY(subject_entity_id,predicate,object_entity_id)
);
CREATE TABLE IF NOT EXISTS website_captures(
 capture_id TEXT PRIMARY KEY, source_id TEXT NOT NULL, source_record_id TEXT NOT NULL,
 original_url TEXT NOT NULL, captured_at TEXT NOT NULL, crawl_id TEXT,
 mime_type TEXT, http_status INTEGER, digest TEXT, warc_filename TEXT,
 warc_offset INTEGER, warc_length INTEGER, provenance_json TEXT NOT NULL,
 UNIQUE(source_id,source_record_id)
);
CREATE INDEX IF NOT EXISTS idx_capture_url_time ON website_captures(original_url,captured_at);
CREATE INDEX IF NOT EXISTS idx_capture_crawl ON website_captures(crawl_id,captured_at);
CREATE INDEX IF NOT EXISTS idx_capture_digest ON website_captures(digest);
CREATE TABLE IF NOT EXISTS downloadable_resources(
 resource_id TEXT PRIMARY KEY, source_id TEXT NOT NULL, source_record_id TEXT NOT NULL,
 parent_entity_id TEXT REFERENCES entities(entity_id), original_url TEXT NOT NULL,
 format TEXT, mime_type TEXT, size_bytes INTEGER, compression TEXT, checksum TEXT,
 checksum_algorithm TEXT, language TEXT, availability_status TEXT NOT NULL DEFAULT 'unknown',
 acquisition_status TEXT NOT NULL DEFAULT 'not_acquired', rights_status TEXT NOT NULL DEFAULT 'unknown',
 rights_evidence_json TEXT NOT NULL DEFAULT '[]', discovered_at TEXT NOT NULL,
 last_verified_at TEXT, provenance_json TEXT NOT NULL,
 UNIQUE(source_id,source_record_id,original_url)
);
CREATE INDEX IF NOT EXISTS idx_resource_format ON downloadable_resources(format,mime_type);
CREATE INDEX IF NOT EXISTS idx_resource_rights ON downloadable_resources(rights_status,acquisition_status);
CREATE INDEX IF NOT EXISTS idx_resource_parent ON downloadable_resources(parent_entity_id);
CREATE TABLE IF NOT EXISTS dedup_candidates(
 candidate_id TEXT PRIMARY KEY, left_entity_id TEXT NOT NULL REFERENCES entities(entity_id),
 right_entity_id TEXT NOT NULL REFERENCES entities(entity_id), algorithm_version TEXT NOT NULL,
 confidence REAL NOT NULL CHECK(confidence>=0 AND confidence<=1),
 reason TEXT NOT NULL, evidence_json TEXT NOT NULL, review_status TEXT NOT NULL DEFAULT 'pending',
 created_at TEXT NOT NULL, UNIQUE(left_entity_id,right_entity_id,algorithm_version)
);
CREATE INDEX IF NOT EXISTS idx_dedup_review ON dedup_candidates(review_status,confidence);
CREATE TABLE IF NOT EXISTS ingestion_jobs(
 job_id TEXT PRIMARY KEY, input_path TEXT NOT NULL, input_sha256 TEXT NOT NULL,
 input_format TEXT NOT NULL, status TEXT NOT NULL, records_seen INTEGER NOT NULL DEFAULT 0,
 records_imported INTEGER NOT NULL DEFAULT 0, records_rejected INTEGER NOT NULL DEFAULT 0,
 started_at TEXT NOT NULL, finished_at TEXT, error TEXT
);
CREATE TABLE IF NOT EXISTS quarantined_records(
 quarantine_id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL REFERENCES ingestion_jobs(job_id),
 record_number INTEGER NOT NULL, raw_record TEXT NOT NULL, error TEXT NOT NULL, quarantined_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_quarantine_job ON quarantined_records(job_id,record_number);
CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
"""

def migrate_global_schema(db: sqlite3.Connection) -> None:
    with db:
        db.executescript(GLOBAL_SCHEMA_V3)
        db.execute("INSERT OR IGNORE INTO schema_migrations(version,applied_at) VALUES(3,?)",(utc_now(),))

def upsert_entity(db, entity_type: str, payload: dict, entity_id: str | None = None) -> str:
    if not entity_type.strip() or not isinstance(payload,dict): raise ValueError("entity_type and object payload are required")
    eid=entity_id or str(uuid.uuid4()); now=utc_now()
    with db:
        db.execute("""INSERT INTO entities VALUES(?,?,?,?,?) ON CONFLICT(entity_id) DO UPDATE SET
        entity_type=excluded.entity_type,canonical_json=excluded.canonical_json,updated_at=excluded.updated_at""",
        (eid,entity_type,json.dumps(payload,ensure_ascii=False,sort_keys=True),now,now))
    return eid

def add_website_capture(db, capture: dict) -> str:
    required=("source_id","source_record_id","original_url","captured_at","crawl_id","provenance")
    if any(k not in capture for k in required) or not isinstance(capture["provenance"],dict): raise ValueError("capture lacks required identity, timestamp, crawl or provenance")
    cid=str(uuid.uuid5(uuid.NAMESPACE_URL,f'{capture["source_id"]}:{capture["source_record_id"]}'))
    with db:
        db.execute("""INSERT INTO website_captures VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(source_id,source_record_id) DO UPDATE SET original_url=excluded.original_url,
        captured_at=excluded.captured_at,crawl_id=excluded.crawl_id,mime_type=excluded.mime_type,
        http_status=excluded.http_status,digest=excluded.digest,warc_filename=excluded.warc_filename,
        warc_offset=excluded.warc_offset,warc_length=excluded.warc_length,provenance_json=excluded.provenance_json""",
        (cid,capture["source_id"],capture["source_record_id"],capture["original_url"],capture["captured_at"],
         capture["crawl_id"],capture.get("mime_type"),capture.get("http_status"),capture.get("digest"),
         capture.get("warc_filename"),capture.get("warc_offset"),capture.get("warc_length"),
         json.dumps(capture["provenance"],sort_keys=True)))
    return cid

def add_downloadable_resource(db, resource: dict) -> str:
    required=("source_id","source_record_id","original_url","provenance")
    if any(k not in resource for k in required) or not isinstance(resource["provenance"],dict): raise ValueError("resource identity and provenance are required")
    if resource.get("size_bytes") is not None and (not isinstance(resource["size_bytes"],int) or resource["size_bytes"]<0): raise ValueError("size_bytes must be non-negative")
    rights=resource.get("rights_status","unknown")
    if rights not in {"unknown","metadata_only","review_required","approved","restricted","prohibited","public_domain_verified","license_verified"}: raise ValueError("invalid rights status")
    rights_evidence=resource.get("rights_evidence",[])
    if rights in {"approved","public_domain_verified","license_verified"} and (not isinstance(rights_evidence,(dict,list)) or not rights_evidence):
        raise ValueError("verified or approved resource rights require object/list evidence")
    rid=resource.get("resource_id") or str(uuid.uuid5(uuid.NAMESPACE_URL,f'{resource["source_id"]}:{resource["source_record_id"]}:{resource["original_url"]}'))
    with db:
        db.execute("""INSERT INTO downloadable_resources VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(source_id,source_record_id,original_url) DO UPDATE SET parent_entity_id=excluded.parent_entity_id,
        format=excluded.format,mime_type=excluded.mime_type,size_bytes=excluded.size_bytes,compression=excluded.compression,
        checksum=excluded.checksum,checksum_algorithm=excluded.checksum_algorithm,language=excluded.language,
        availability_status=excluded.availability_status,rights_status=excluded.rights_status,
        rights_evidence_json=excluded.rights_evidence_json,last_verified_at=excluded.last_verified_at,
        provenance_json=excluded.provenance_json""",
        (rid,resource["source_id"],resource["source_record_id"],resource.get("parent_entity_id"),resource["original_url"],
         resource.get("format"),resource.get("mime_type"),resource.get("size_bytes"),resource.get("compression"),
         resource.get("checksum"),resource.get("checksum_algorithm"),resource.get("language"),
         resource.get("availability_status","unknown"),resource.get("acquisition_status","not_acquired"),rights,
         json.dumps(rights_evidence,sort_keys=True),resource.get("discovered_at") or utc_now(),
         resource.get("last_verified_at"),json.dumps(resource["provenance"],sort_keys=True)))
    return rid

def create_dedup_candidate(db,left_id,right_id,confidence,reason,evidence,algorithm_version="candidate-v1"):
    if left_id==right_id or not 0<=confidence<=1: raise ValueError("invalid candidate pair or confidence")
    if not isinstance(evidence,(dict,list)) or not evidence: raise ValueError("evidence required")
    a,b=sorted((left_id,right_id)); cid=str(uuid.uuid5(uuid.NAMESPACE_URL,f"{a}:{b}:{algorithm_version}"))
    with db:
        db.execute("""INSERT OR IGNORE INTO dedup_candidates VALUES(?,?,?,?,?,?,?,?,?)""",
        (cid,a,b,algorithm_version,float(confidence),reason,json.dumps(evidence,sort_keys=True),"pending",utc_now()))
    return cid



def import_wikidata_dump(store, path: Path|str, *, limit=10000, batch_size=100, resume_job_id=None):
    from .wikidata_dump import iter_wikidata_dump, normalize_dump_entity
    target=Path(path).resolve()
    if not target.is_file() or limit<1 or not 1<=batch_size<=1000: raise ValueError("invalid dump path, limit or batch size")
    stat=target.stat(); snapshot={"path":str(target),"size":stat.st_size,"mtime_ns":stat.st_mtime_ns}
    source_id="wikidata-dump"
    import hashlib
    checkpoint_key=f"{source_id}:{hashlib.sha256(str(target).encode()).hexdigest()}"
    if resume_job_id:
        job=store.job(resume_job_id)
        if not job or job["source_id"]!=source_id: raise ValueError("resume job does not match Wikidata dump")
        query=json.loads(job["query_json"])
        if any(query.get(k)!=v for k,v in snapshot.items()): raise ValueError("dump file changed since the checkpoint was created")
        checkpoint=store.checkpoint(source_id,checkpoint_key) or {}
        if any(checkpoint.get(k)!=v for k,v in snapshot.items()): raise ValueError("dump checkpoint belongs to a different file snapshot")
        job_id=resume_job_id
        with store.db: store.db.execute("UPDATE discovery_jobs SET status='running',finished_at=NULL,error=NULL WHERE job_id=?",(job_id,))
    else:
        query={**snapshot,"batch_size":batch_size}
        job_id=store.start_job(source_id,query)
        checkpoint={}
    offset=int(checkpoint.get("offset",0)); line_base=int(checkpoint.get("line_number",0)); batch=[]; seen=0; last_offset=offset; last_line=line_base
    try:
        for next_offset,line_number,entity in iter_wikidata_dump(target,offset=offset):
            absolute_line=line_base+line_number
            record=normalize_dump_entity(entity)
            record["source_repository"]=source_id
            record["provenance"].update({"dump_file":target.name,"dump_line":absolute_line,
                                         "dump_snapshot_size":stat.st_size,"dump_mtime_ns":stat.st_mtime_ns})
            batch.append(record); seen+=1; last_offset=next_offset; last_line=absolute_line
            if len(batch)>=batch_size:
                store.persist_page(job_id,source_id,batch,{**snapshot,"offset":last_offset,"line_number":last_line},checkpoint_key=checkpoint_key)
                batch=[]
            if seen>=limit: break
        if batch:
            store.persist_page(job_id,source_id,batch,{**snapshot,"offset":last_offset,"line_number":last_line},checkpoint_key=checkpoint_key)
        status="bounded" if seen>=limit else "completed"
        store.finish_job(job_id,status)
        return {"job_id":job_id,"source_id":source_id,"status":status,"records_seen":seen,
                "checkpoint":store.checkpoint(source_id,checkpoint_key)}
    except Exception as exc:
        store.finish_job(job_id,"failed",str(exc)); raise

def global_search(db, query="", *, source_id=None, rights_status=None, platform=None, resource_format=None,
                  date_from=None, date_to=None, limit=50):
    if not 1 <= limit <= 10000: raise ValueError("limit must be 1..10000")
    filters=[]; params=[]; joins=""
    if source_id: filters.append("r.source_id=?"); params.append(source_id)
    if rights_status: filters.append("r.rights_status=?"); params.append(rights_status)
    if platform: filters.append("r.platform=?"); params.append(platform)
    if date_from: filters.append("r.published_at>=?"); params.append(date_from)
    if date_to: filters.append("r.published_at<=?"); params.append(date_to)
    if resource_format:
        joins+=" JOIN downloadable_resources d ON d.source_id=r.source_id AND d.source_record_id=r.source_record_id"
        filters.append("LOWER(d.format)=LOWER(?)"); params.append(resource_format.lstrip("."))
    where=(" WHERE "+" AND ".join(filters)) if filters else ""
    if query:
        has_fts=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='source_records_fts'").fetchone()
        tokens=[token.replace('"','""') for token in query.split() if token.strip()]
        if has_fts and tokens:
            fts_join=" JOIN source_records_fts f ON f.source_id=r.source_id AND f.source_record_id=r.source_record_id"
            try:
                rows=db.execute("SELECT DISTINCT r.payload_json FROM source_records r"+fts_join+joins+
                    where+(" AND " if where else " WHERE ")+"source_records_fts MATCH ?"+
                    " ORDER BY r.published_at IS NULL,r.published_at,r.source_id,r.source_record_id LIMIT ?",
                    (*params," AND ".join('"'+token+'"' for token in tokens),limit)).fetchall()
                return [json.loads(row["payload_json"]) for row in rows]
            except sqlite3.OperationalError:
                pass
        term=f"%{query.strip()}%"
        fallback=filters+["(r.title LIKE ? OR r.description LIKE ? OR r.source_record_id LIKE ?)"]
        rows=db.execute("SELECT DISTINCT r.payload_json FROM source_records r"+joins+
            " WHERE "+" AND ".join(fallback)+
            " ORDER BY r.published_at IS NULL,r.published_at,r.source_id,r.source_record_id LIMIT ?",
            (*params,term,term,term,limit)).fetchall()
    else:
        rows=db.execute("SELECT DISTINCT r.payload_json FROM source_records r"+joins+where+
            " ORDER BY r.published_at IS NULL,r.published_at,r.source_id,r.source_record_id LIMIT ?",
            (*params,limit)).fetchall()
    return [json.loads(row["payload_json"]) for row in rows]

def export_csv(db, output: Path|str) -> int:
    target=Path(output); target.parent.mkdir(parents=True,exist_ok=True)
    count=0
    with target.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=["id","source_repository","title","description","url","platform","published_at","rights_status","provenance"])
        writer.writeheader()
        for row in db.execute("SELECT payload_json FROM source_records ORDER BY source_id,source_record_id"):
            payload=json.loads(row["payload_json"])
            writer.writerow({key:(json.dumps(payload.get(key),ensure_ascii=False) if isinstance(payload.get(key),(dict,list)) else payload.get(key)) for key in writer.fieldnames})
            count+=1
    return count

def file_sha256(path: Path) -> str:
    digest=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""): digest.update(chunk)
    return digest.hexdigest()

def iter_jsonl(path: Path) -> Iterator[tuple[int,str,dict]]:
    with path.open(encoding="utf-8") as stream:
        for number,line in enumerate(stream,1):
            if not line.strip(): continue
            try: row=json.loads(line)
            except json.JSONDecodeError as exc: row=exc
            yield number,line.rstrip("\n"),row

def iter_csv(path: Path) -> Iterator[tuple[int,str,dict]]:
    with path.open(encoding="utf-8",newline="") as stream:
        reader=csv.DictReader(stream)
        if not reader.fieldnames: raise ValueError("CSV requires a header row")
        for number,row in enumerate(reader,2): yield number,json.dumps(row,ensure_ascii=False),dict(row)

def streaming_import(catalog, path: Path|str, fmt: str, quarantine: bool=True, batch_size: int=500) -> dict:
    path=Path(path); fmt=fmt.lower()
    if fmt not in {"jsonl","csv"}: raise ValueError("format must be jsonl or csv")
    if not 1<=batch_size<=5000: raise ValueError("batch_size must be 1..5000")
    job=str(uuid.uuid4()); digest=file_sha256(path); now=utc_now()
    with catalog.db:
        catalog.db.execute("INSERT INTO ingestion_jobs(job_id,input_path,input_sha256,input_format,status,started_at) VALUES(?,?,?,?,?,?)",
                           (job,str(path),digest,fmt,"running",now))
    seen=imported=rejected=0
    pending=[]; rejected_pending=[]
    has_fts=catalog.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='source_records_fts'").fetchone() is not None
    def flush():
        nonlocal imported,rejected
        if not pending and not rejected_pending: return
        with catalog.db:
            for row in pending:
                src,rid=row["source_repository"],row["id"]
                old=catalog.db.execute("SELECT first_seen_at FROM source_records WHERE source_id=? AND source_record_id=?",(src,rid)).fetchone()
                first=old["first_seen_at"] if old else utc_now()
                catalog.db.execute("""INSERT INTO source_records(source_id,source_record_id,title,description,platform,published_at,rights_status,download_status,ocr_status,payload_json,first_seen_at,last_seen_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(source_id,source_record_id) DO UPDATE SET
                title=excluded.title,description=excluded.description,platform=excluded.platform,published_at=excluded.published_at,
                rights_status=excluded.rights_status,payload_json=excluded.payload_json,last_seen_at=excluded.last_seen_at""",
                (src,rid,row.get("title"),row.get("description"),row.get("platform"),row.get("published_at"),row.get("rights_status","unknown"),
                 row.get("download_status","pending"),row.get("ocr_status","not_processed"),
                 json.dumps(row,ensure_ascii=False,sort_keys=True),first,utc_now()))
                if has_fts:
                    catalog.db.execute("DELETE FROM source_records_fts WHERE source_id=? AND source_record_id=?",(src,rid))
                    catalog.db.execute("INSERT INTO source_records_fts VALUES(?,?,?,?)",(src,rid,row.get("title") or "",row.get("description") or ""))
            if quarantine:
                for number,raw,error in rejected_pending:
                    catalog.db.execute("INSERT INTO quarantined_records(job_id,record_number,raw_record,error,quarantined_at) VALUES(?,?,?,?,?)",
                                       (job,number,raw,error,utc_now()))
            imported+=len(pending); rejected+=len(rejected_pending)
            catalog.db.execute("UPDATE ingestion_jobs SET records_seen=?,records_imported=?,records_rejected=? WHERE job_id=?",
                               (seen,imported,rejected,job))
        pending.clear(); rejected_pending.clear()
    iterator=iter_jsonl(path) if fmt=="jsonl" else iter_csv(path)
    try:
        for number,raw,row in iterator:
            seen+=1
            try:
                if isinstance(row,Exception): raise ValueError(f"invalid JSON: {row}")
                if fmt=="csv":
                    for key in ("id","source_repository","url","title","description","platform","published_at","rights_status","ocr_status","download_status"):
                        if row.get(key)=="": row[key]=None
                    provenance=row.get("provenance")
                    if isinstance(provenance,str): row["provenance"]=json.loads(provenance)
                for key in ("id","source_repository","url"):
                    if not isinstance(row.get(key),str) or not row[key].strip(): raise ValueError(f"{key} must be non-empty")
                if not isinstance(row.get("provenance"),dict) or not isinstance(row["provenance"].get("source_url"),str):
                    raise ValueError("provenance.source_url required")
                rights=row.get("rights_status") or "unknown"
                row["rights_status"]=rights
                row["download_status"]=row.get("download_status") or "pending"
                row["ocr_status"]=row.get("ocr_status") or "not_processed"
                if rights not in {"unknown","metadata_only","review_required","approved","restricted","prohibited","public_domain_verified","license_verified"}:
                    raise ValueError("invalid rights_status")
                decision=row.get("rights_decision") or {}
                if rights in {"approved","public_domain_verified","license_verified"} and (decision.get("status")!=rights or not decision.get("reviewer") or not decision.get("evidence")):
                    raise ValueError("approved or verified rights require a matching evidence-backed rights_decision")
                pending.append(row)
            except Exception as exc:
                if quarantine: rejected_pending.append((number,raw,str(exc)))
                else: raise
            if len(pending)+len(rejected_pending)>=batch_size: flush()
        flush()
        with catalog.db:
            catalog.db.execute("UPDATE ingestion_jobs SET status=?,records_seen=?,records_imported=?,records_rejected=?,finished_at=? WHERE job_id=?",
                               ("completed" if rejected==0 else "completed_with_rejections",seen,imported,rejected,utc_now(),job))
    except Exception as exc:
        flush()
        with catalog.db:
            catalog.db.execute("UPDATE ingestion_jobs SET status='failed',records_seen=?,records_imported=?,records_rejected=?,finished_at=?,error=? WHERE job_id=?",
                               (seen,imported,rejected,utc_now(),str(exc),job))
        raise
    return {"job_id":job,"status":"completed" if rejected==0 else "completed_with_rejections",
            "records_seen":seen,"records_imported":imported,"records_rejected":rejected,"sha256":digest}
