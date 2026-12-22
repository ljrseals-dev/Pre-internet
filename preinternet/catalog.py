"""Portable SQLite catalog for source-preserving historical metadata."""
from __future__ import annotations
import json, os, sqlite3, tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def _records(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8") as stream:
        for number,line in enumerate(stream,1):
            if not line.strip(): continue
            try: row=json.loads(line)
            except json.JSONDecodeError as exc: raise ValueError(f"{path}:{number}: invalid JSON: {exc.msg}") from exc
            if not isinstance(row,dict): raise ValueError(f"{path}:{number}: record must be an object")
            for key in ("id","source_repository","url"):
                if not isinstance(row.get(key),str) or not row[key].strip(): raise ValueError(f"{path}:{number}: {key} must be a non-empty string")
            if not isinstance(row.get("provenance"),dict) or not isinstance(row["provenance"].get("source_url"),str):
                raise ValueError(f"{path}:{number}: provenance.source_url is required")
            rights=row.get("rights_status","unknown")
            decision=row.get("rights_decision") or {}
            if rights in {"approved","public_domain_verified","license_verified"} and (decision.get("status")!=rights or not decision.get("reviewer") or not decision.get("evidence")):
                raise ValueError(f"{path}:{number}: approved or verified rights require evidence-backed rights_decision")
            yield row

class Catalog:
    """SQLite source-record store; payloads and provenance remain source-specific."""
    def __init__(self,database:Path|str):
        self.path=Path(database); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(str(self.path),timeout=30); self.db.row_factory=sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON"); self.db.execute("PRAGMA busy_timeout=30000")
        self.db.execute("PRAGMA journal_mode=WAL"); self.fts5=False
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS source_records(
            record_pk INTEGER PRIMARY KEY,source_id TEXT NOT NULL,source_record_id TEXT NOT NULL,
            title TEXT,description TEXT,platform TEXT,published_at TEXT,
            rights_status TEXT NOT NULL DEFAULT 'unknown',download_status TEXT NOT NULL DEFAULT 'pending',
            ocr_status TEXT NOT NULL DEFAULT 'not_processed',payload_json TEXT NOT NULL,
            first_seen_at TEXT NOT NULL,last_seen_at TEXT NOT NULL,UNIQUE(source_id,source_record_id));
          CREATE INDEX IF NOT EXISTS idx_records_source ON source_records(source_id);
          CREATE INDEX IF NOT EXISTS idx_records_platform ON source_records(platform);
          CREATE INDEX IF NOT EXISTS idx_records_date ON source_records(published_at);
          CREATE INDEX IF NOT EXISTS idx_records_rights ON source_records(rights_status);
          CREATE TABLE IF NOT EXISTS source_checkpoints(source_id TEXT PRIMARY KEY,checkpoint_json TEXT NOT NULL,updated_at TEXT NOT NULL);
        """)
        try:
            self.db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS source_records_fts USING fts5(source_id UNINDEXED,source_record_id UNINDEXED,title,description)")
            self.fts5=True
        except sqlite3.OperationalError: self.fts5=False
        self.db.commit()
    def close(self)->None: self.db.close()
    def __enter__(self)->"Catalog": return self
    def __exit__(self,*_:object)->None: self.close()

    def import_jsonl(self,path:Path|str)->int:
        count,now=0,_now()
        with self.db:
            for row in _records(Path(path)):
                source,source_record=row["source_repository"],row["id"]
                old=self.db.execute("SELECT first_seen_at FROM source_records WHERE source_id=? AND source_record_id=?",(source,source_record)).fetchone()
                first_seen=old["first_seen_at"] if old else now
                if old and self.fts5: self.db.execute("DELETE FROM source_records_fts WHERE source_id=? AND source_record_id=?",(source,source_record))
                self.db.execute("""INSERT INTO source_records
                  (source_id,source_record_id,title,description,platform,published_at,rights_status,download_status,ocr_status,payload_json,first_seen_at,last_seen_at)
                  VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(source_id,source_record_id) DO UPDATE SET
                  title=excluded.title,description=excluded.description,platform=excluded.platform,published_at=excluded.published_at,
                  rights_status=excluded.rights_status,download_status=excluded.download_status,ocr_status=excluded.ocr_status,
                  payload_json=excluded.payload_json,last_seen_at=excluded.last_seen_at""",
                  (source,source_record,row.get("title"),row.get("description"),row.get("platform"),row.get("published_at"),
                   row.get("rights_status","unknown"),row.get("download_status","pending"),row.get("ocr_status","not_processed"),
                   json.dumps(row,ensure_ascii=False,sort_keys=True),first_seen,now))
                if self.fts5: self.db.execute("INSERT INTO source_records_fts VALUES (?,?,?,?)",(source,source_record,row.get("title") or "",row.get("description") or ""))
                count+=1
        return count

    def search(self,query:str="",*,source_id:str|None=None,rights_status:str|None=None,platform:str|None=None,limit:int=50)->list[dict[str,Any]]:
        if not 1<=limit<=10000: raise ValueError("limit must be between 1 and 10000")
        clauses,params,join=[],[],""
        if query.strip() and self.fts5:
            join=" JOIN source_records_fts f ON f.source_id=r.source_id AND f.source_record_id=r.source_record_id"
            clauses.append("source_records_fts MATCH ?")
            params.append(" AND ".join('"'+t.replace('"','""')+'"' for t in query.split()))
        elif query.strip():
            clauses.append("(r.title LIKE ? OR r.description LIKE ?)"); params.extend([f"%{query.strip()}%"]*2)
        for col,val in (("source_id",source_id),("rights_status",rights_status),("platform",platform)):
            if val is not None: clauses.append(f"r.{col}=?"); params.append(val)
        where=" WHERE "+" AND ".join(clauses) if clauses else ""
        sql="SELECT r.payload_json FROM source_records r"+join+where+" ORDER BY r.published_at IS NULL,r.published_at,r.source_id LIMIT ?"
        params.append(limit)
        try: rows=self.db.execute(sql,params).fetchall()
        except sqlite3.OperationalError:
            if not(query.strip() and self.fts5): raise
            return self._like_search(query,source_id,rights_status,platform,limit)
        return [json.loads(r["payload_json"]) for r in rows]

    def _like_search(self,query,source,rights,platform,limit):
        clauses=["(title LIKE ? OR description LIKE ?)"]; params=[f"%{query.strip()}%"]*2
        for col,val in (("source_id",source),("rights_status",rights),("platform",platform)):
            if val is not None: clauses.append(f"{col}=?"); params.append(val)
        params.append(limit)
        rows=self.db.execute("SELECT payload_json FROM source_records WHERE "+" AND ".join(clauses)+" ORDER BY published_at LIMIT ?",params).fetchall()
        return [json.loads(r["payload_json"]) for r in rows]

    def export_jsonl(self,output:Path|str)->int:
        target=Path(output); target.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix=".catalog-export-",dir=str(target.parent)); count=0
        try:
            with os.fdopen(fd,"w",encoding="utf-8") as stream:
                for row in self.db.execute("SELECT payload_json FROM source_records ORDER BY source_id,source_record_id"):
                    stream.write(row["payload_json"]+"\n"); count+=1
                stream.flush(); os.fsync(stream.fileno())
            os.replace(tmp,target)
        except Exception:
            if os.path.exists(tmp): os.unlink(tmp)
            raise
        return count

    def set_checkpoint(self,source_id:str,checkpoint:dict[str,Any])->None:
        if not source_id.strip(): raise ValueError("source_id is required")
        with self.db:
            self.db.execute("""INSERT INTO source_checkpoints VALUES (?,?,?) ON CONFLICT(source_id) DO UPDATE SET
              checkpoint_json=excluded.checkpoint_json,updated_at=excluded.updated_at""",
              (source_id,json.dumps(checkpoint,ensure_ascii=False,sort_keys=True),_now()))
    def get_checkpoint(self,source_id:str)->dict[str,Any]|None:
        row=self.db.execute("SELECT checkpoint_json FROM source_checkpoints WHERE source_id=?",(source_id,)).fetchone()
        return json.loads(row["checkpoint_json"]) if row else None
    def count(self)->int: return int(self.db.execute("SELECT COUNT(*) FROM source_records").fetchone()[0])
