"""Streaming reader for official Wikidata entity JSONL dumps (plain or bzip2)."""
from __future__ import annotations
import bz2, gzip, json
from pathlib import Path
from typing import Iterator

def iter_wikidata_dump(path: str|Path, *, offset: int=0, limit: int|None=None) -> Iterator[tuple[int,int,dict]]:
    """Yield (next_uncompressed_offset, line_number, entity) without loading the dump.

    Offsets are uncompressed stream offsets. Seeking into bzip2 may require
    decompression from the beginning; use a local indexed/uncompressed mirror for
    frequent random resumes. A source dump snapshot must remain unchanged.
    """
    target=Path(path)
    if not target.is_file(): raise FileNotFoundError(target)
    if offset<0 or (limit is not None and limit<1): raise ValueError("invalid dump offset or limit")
    opener=bz2.open if target.suffix.lower()==".bz2" else gzip.open if target.suffix.lower()==".gz" else open
    count=0
    with opener(target,"rb") as stream:
        if offset: stream.seek(offset)
        line_number=0
        while True:
            raw=stream.readline()
            if not raw: break
            line_number+=1
            next_offset=stream.tell()
            stripped=raw.strip()
            if not stripped or stripped in {b"[",b"]"}: continue
            if stripped.endswith(b","): stripped=stripped[:-1].rstrip()
            try: entity=json.loads(stripped)
            except (UnicodeDecodeError,json.JSONDecodeError) as exc:
                raise ValueError(f"invalid Wikidata dump JSON at stream offset {next_offset-len(raw)}") from exc
            if not isinstance(entity,dict) or not isinstance(entity.get("id"),str):
                raise ValueError("Wikidata dump row must be an entity object with an id")
            yield next_offset,line_number,entity
            count+=1
            if limit is not None and count>=limit: break

def normalize_dump_entity(entity: dict) -> dict:
    qid=entity["id"]
    labels=entity.get("labels") or {}
    descriptions=entity.get("descriptions") or {}
    label=labels.get("en",{}).get("value") if isinstance(labels.get("en"),dict) else None
    description=descriptions.get("en",{}).get("value") if isinstance(descriptions.get("en"),dict) else None
    return {"id":qid,"url":f"https://www.wikidata.org/entity/{qid}","title":label,
            "description":description,"modified_at":entity.get("modified"),
            "platform":"wikidata-dump","rights_status":"metadata_only",
            "extra":{"qid":qid,"lastrevid":entity.get("lastrevid"),"modified":entity.get("modified"),
                     "type":entity.get("type"),"labels":labels,"descriptions":descriptions,
                     "aliases":entity.get("aliases",{}),"claims":entity.get("claims",{}),
                     "sitelinks":entity.get("sitelinks",{}),
                     "claims_count":len(entity.get("claims") or {})},
            "provenance":{"source_url":"https://dumps.wikimedia.org/wikidatawiki/entities/",
                          "source_record_url":f"https://www.wikidata.org/entity/{qid}"}}
