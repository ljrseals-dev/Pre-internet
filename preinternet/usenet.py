"""Local mbox ingestion for historical Usenet collections."""
from __future__ import annotations
import hashlib
import mailbox
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

def _date(value: str | None) -> str | None:
    if not value: return None
    try:
        parsed=parsedate_to_datetime(value)
        if parsed.tzinfo is None: parsed=parsed.replace(tzinfo=timezone.utc)
        return parsed.isoformat()
    except (TypeError,ValueError,OverflowError): return None

def parse_mbox(path:Path,*,collection_id:str,source_url:str|None=None)->list[dict[str,Any]]:
    """Parse an operator-supplied mbox file; never contacts a news server."""
    if not collection_id.strip() or not path.is_file():
        raise ValueError("collection_id and an existing mbox file are required")
    observed=datetime.now(timezone.utc).isoformat()
    records=[]; seen:set[str]=set()
    box=mailbox.mbox(str(path))
    try:
        for index,message in enumerate(box):
            message_id=str(message.get("Message-ID","")).strip().strip("<>")
            raw=message.as_bytes(); digest=hashlib.sha256(raw).hexdigest()
            stable=message_id or digest
            if stable in seen: continue
            seen.add(stable)
            groups=[part.strip() for part in str(message.get("Newsgroups","")).split(",") if part.strip()]
            references=str(message.get("References","")).split()
            records.append({
                "id":f"usenet-{collection_id}-{stable}",
                "domain":None,
                "url":source_url or f"urn:preinternet:mbox:{collection_id}:{index}",
                "canonical_url":None,
                "source_repository":collection_id,
                "platform":"usenet",
                "content_type":"text",
                "mime_type":"message/rfc822",
                "language":None,
                "title":str(message.get("Subject","")) or None,
                "description":"Parsed from operator-supplied mbox; raw message preserved by source collection.",
                "file_size_bytes":len(raw),
                "content_hash":digest,
                "hash_algorithm":"sha256",
                "artifact_path":None,
                "acquired_at":observed,
                "first_seen":observed,
                "last_seen":observed,
                "published_at":_date(message.get("Date")),
                "crawl_date":observed,
                "download_status":"not_applicable",
                "ocr_status":"not_applicable",
                "rights_status":"unknown",
                "is_duplicate":False,
                "duplicate_of":None,
                "social_metadata":{
                    "author_id":None,
                    "author_handle":str(message.get("From","")) or None,
                    "post_id":None,
                    "message_id":message_id or None,
                    "newsgroup":groups[0] if groups else None,
                    "parent_id":references[-1].strip("<>") if references else None,
                    "references":[item.strip("<>") for item in references],
                    "subject":str(message.get("Subject","")) or None
                },
                "provenance":{
                    "source_url":source_url or f"urn:preinternet:mbox:{collection_id}",
                    "captured_by":"preinternet-mbox-parser",
                    "license":None,
                    "notes":"Local mbox parse only. Rights and original collection provenance remain unverified."
                },
                "extra":{"collection_id":collection_id,"mbox_index":index,"raw_message_sha256":digest}
            })
    finally:
        box.close()
    return records
