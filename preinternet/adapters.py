"""Shared adapter contract and first-party metadata adapters."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Mapping

@dataclass(frozen=True)
class SourcePage:
    records: list[dict[str, Any]]
    checkpoint: dict[str, Any] | None
    complete: bool

class SourceAdapter(ABC):
    source_id: str
    api_version: str | None = None
    request_delay_seconds: float = 1.0
    @abstractmethod
    def describe(self) -> dict[str, Any]: ...
    @abstractmethod
    def validate_configuration(self, config: Mapping[str, Any]) -> None: ...
    @abstractmethod
    def discover(self, query: Mapping[str, Any], checkpoint: Mapping[str, Any] | None = None) -> SourcePage: ...
    @abstractmethod
    def normalize(self, source_record: dict[str, Any]) -> dict[str, Any]: ...
    def next_checkpoint(self) -> dict[str, Any] | None: return None
    def health_check(self) -> dict[str, Any]:
        return {"source_id": self.source_id, "status": "configured", "network_checked": False}

class RfcEditorAdapter(SourceAdapter):
    source_id = "rfc-editor"
    api_version = "rfc-index-xml"
    def describe(self): return {"source_id": self.source_id, "name": "RFC Editor", "homepage": "https://www.rfc-editor.org/"}
    def validate_configuration(self, config):
        if not isinstance(config.get("page_size", 100), int) or not 1 <= config.get("page_size", 100) <= 500: raise ValueError("page_size must be 1..500")
        if not isinstance(config.get("cutoff_year", 1996), int): raise ValueError("cutoff_year must be an integer")
    def discover(self, query, checkpoint=None):
        from .rfc import discover_rfcs
        self.validate_configuration(query)
        offset = int((checkpoint or {}).get("offset", 0))
        cutoff_year=int(query.get("cutoff_year",1996))
        if checkpoint and checkpoint.get("cutoff_year") not in (None,cutoff_year):
            raise ValueError("RFC checkpoint belongs to a different cutoff year")
        records = discover_rfcs(cutoff_year=cutoff_year, timeout=float(query.get("timeout", 30)))
        size = min(int(query.get("page_size", 100)), int(query.get("_remaining_limit", query.get("page_size", 100))))
        page = records[offset:offset+size]
        end = offset + len(page)
        return SourcePage(page, {"offset": end,"cutoff_year":cutoff_year}, end >= len(records))
    def normalize(self, record): return dict(record)

class InternetArchiveAdapter(SourceAdapter):
    source_id = "internet-archive"
    api_version = "advancedsearch-v1"
    def describe(self): return {"source_id": self.source_id, "name": "Internet Archive", "homepage": "https://archive.org/"}
    def validate_configuration(self, config):
        if not isinstance(config.get("query"), str) or not config["query"].strip(): raise ValueError("Internet Archive query is required")
        if not isinstance(config.get("page_size", 100), int) or not 1 <= config.get("page_size", 100) <= 500: raise ValueError("page_size must be 1..500")
    def discover(self, query, checkpoint=None):
        from .internet_archive import discover_items
        self.validate_configuration(query)
        import hashlib
        page_no = int((checkpoint or {}).get("page", 1))
        fingerprint=hashlib.sha256(str(query["query"]).encode()).hexdigest()
        if checkpoint and checkpoint.get("query_fingerprint") not in (None,fingerprint):
            raise ValueError("Internet Archive checkpoint belongs to a different query")
        size = min(int(query.get("page_size", 100)), int(query.get("_remaining_limit", query.get("page_size", 100))))
        records = discover_items(str(query["query"]), rows=size, page=page_no, timeout=float(query.get("timeout", 30)))
        return SourcePage(records, {"page": page_no+1,"query_fingerprint":fingerprint}, len(records) < size)
    def normalize(self, record): return dict(record)


class CommonCrawlAdapter(SourceAdapter):
    """Metadata-only CDXJ adapter; WARC payloads are never fetched."""
    source_id = "common-crawl"
    api_version = "cdxj-index"
    request_delay_seconds = 3.0

    def describe(self):
        return {"source_id": self.source_id, "name": "Common Crawl CDXJ Index",
                "homepage": "https://commoncrawl.org/", "api": "https://index.commoncrawl.org/"}

    def list_collections(self, timeout=20.0):
        import json
        from .acquisition import _safe_request
        with _safe_request("https://index.commoncrawl.org/collinfo.json", {"index.commoncrawl.org"}, timeout) as response:
            raw=response.read(4*1024*1024+1)
        if len(raw)>4*1024*1024: raise ValueError("Common Crawl collection list exceeded 4 MiB")
        value=json.loads(raw)
        if not isinstance(value,list): raise ValueError("Common Crawl collection list must be an array")
        collections=[]
        for item in value:
            if not isinstance(item,dict) or not isinstance(item.get("id"),str): continue
            collections.append({"id":item["id"],"name":item.get("name"),"timegate":item.get("timegate"),
                                "cdx_api":item.get("cdx-api"),"from":item.get("from"),"to":item.get("to")})
        return collections

    def validate_configuration(self, config):
        import re
        crawl = config.get("crawl_id")
        pattern = config.get("url")
        if not isinstance(crawl, str) or not re.fullmatch(r"CC-MAIN-\d{4}-\d{2}", crawl):
            raise ValueError("crawl_id must match CC-MAIN-YYYY-NN")
        if not isinstance(pattern, str) or not pattern.strip() or len(pattern)>2048 or any(ch in pattern for ch in "\r\n"):
            raise ValueError("url must be a non-empty CDX URL pattern")
        page_size = config.get("page_size", 5)
        if not isinstance(page_size, int) or not 1 <= page_size <= 20:
            raise ValueError("page_size must be 1..20 CDX blocks")

    def discover(self, query, checkpoint=None):
        import hashlib, json, urllib.parse
        from .acquisition import AcquisitionError, _safe_request
        self.validate_configuration(query)
        page = int((checkpoint or {}).get("page", 0))
        record_offset = int((checkpoint or {}).get("record_offset", 0))
        fingerprint = hashlib.sha256(json.dumps({k:query.get(k) for k in ("crawl_id","url","filter","matchType","from","to","page_size")},sort_keys=True).encode()).hexdigest()
        if checkpoint and (checkpoint.get("crawl_id") not in (None, query["crawl_id"]) or
                           checkpoint.get("query_fingerprint") not in (None, fingerprint)):
            raise ValueError("Common Crawl checkpoint belongs to a different crawl or URL query")
        params = {"url": query["url"], "output": "json",
                  "pageSize": str(query.get("page_size", 5)), "page": str(page)}
        for key in ("filter", "matchType", "from", "to"):
            if query.get(key) is not None: params[key] = str(query[key])
        endpoint = "https://index.commoncrawl.org/" + query["crawl_id"] + "-index?" + urllib.parse.urlencode(params)
        try:
            with _safe_request(endpoint, {"index.commoncrawl.org"}, float(query.get("timeout", 30))) as response:
                raw = response.read(8 * 1024 * 1024 + 1)
        except AcquisitionError as exc:
            if "404" in str(exc): return SourcePage([], {"page": page + 1, "record_offset": 0,
                "crawl_id": query["crawl_id"], "query_fingerprint": fingerprint}, True)
            raise
        if len(raw) > 8 * 1024 * 1024: raise ValueError("Common Crawl page exceeded 8 MiB")
        rows = []
        for line_no, line in enumerate(raw.decode("utf-8").splitlines(), 1):
            if not line.strip(): continue
            try: row = json.loads(line)
            except json.JSONDecodeError as exc: raise ValueError(f"invalid CDXJ JSON line {line_no}") from exc
            if not isinstance(row, dict): raise ValueError("CDXJ record must be an object")
            for key in ("url", "timestamp", "filename", "offset", "length"):
                if key not in row: raise ValueError(f"CDXJ record missing {key}")
            if not isinstance(row["url"], str) or not row["url"].startswith(("http://", "https://")):
                raise ValueError("CDXJ capture URL is invalid")
            if not str(row["offset"]).isdigit() or not str(row["length"]).isdigit():
                raise ValueError("CDXJ WARC locator is invalid")
            row["crawl"] = query["crawl_id"]
            rows.append(row)
        if record_offset > len(rows): raise ValueError("Common Crawl page replay offset exceeds returned page")
        if not rows:
            return SourcePage([], {"page": page + 1, "record_offset": 0,
                "crawl_id": query["crawl_id"], "query_fingerprint": fingerprint}, True)
        batch_size = min(int(query.get("record_batch_size", 100)),
                         int(query.get("_remaining_limit", query.get("record_batch_size", 100))))
        if batch_size < 1: raise ValueError("remaining record limit must be positive")
        selected = rows[record_offset:record_offset + batch_size]
        next_offset = record_offset + len(selected)
        next_page = page + 1 if next_offset >= len(rows) else page
        next_record_offset = 0 if next_page != page else next_offset
        return SourcePage(selected, {"page": next_page, "record_offset": next_record_offset,
            "crawl_id": query["crawl_id"], "query_fingerprint": fingerprint}, False)

    def normalize(self, row):
        import hashlib
        from datetime import datetime
        identity = "|".join((str(row.get("crawl")),str(row.get("url")),str(row.get("timestamp")),str(row.get("digest",""))))
        capture_time = str(row["timestamp"])
        published = None
        if len(capture_time) == 14 and capture_time.isdigit():
            published = datetime.strptime(capture_time, "%Y%m%d%H%M%S").replace(tzinfo=__import__("datetime").timezone.utc).isoformat()
        return {"id": hashlib.sha256(identity.encode()).hexdigest(),
                "url": row["url"], "platform": "common-crawl", "captured_at": published,
                "rights_status": "unknown",
                "extra": {"crawl_id": row.get("crawl"), "timestamp_raw": capture_time,
                          "mime_type": row.get("mime"), "mime_detected": row.get("mime-detected"),
                          "http_status": row.get("status"), "digest": row.get("digest"),
                          "warc_filename": row.get("filename"), "warc_offset": int(row["offset"]),
                          "warc_length": int(row["length"]), "languages": row.get("languages")},
                "provenance": {"source_url": "https://index.commoncrawl.org/",
                               "source_record_url": row["url"], "crawl_id": row.get("crawl")}}

class WikidataAdapter(SourceAdapter):
    """Bounded wbsearchentities metadata adapter; bulk dumps use the dump reader."""
    source_id = "wikidata"
    api_version = "wikibase-wbsearchentities"
    request_delay_seconds = 2.0

    def describe(self):
        return {"source_id": self.source_id, "name": "Wikidata",
                "homepage": "https://www.wikidata.org/", "api": "https://www.wikidata.org/w/api.php"}

    def validate_configuration(self, config):
        if not isinstance(config.get("search"), str) or not config["search"].strip():
            raise ValueError("search is required")
        language = config.get("language", "en")
        if not isinstance(language, str) or not language.isalpha() or len(language)>12:
            raise ValueError("language must be a valid language code")
        limit = config.get("page_size", 50)
        if not isinstance(limit, int) or not 1 <= limit <= 50: raise ValueError("page_size must be 1..50")
        offset = int((config.get("_checkpoint") or {}).get("continue", 0))
        if offset < 0 or offset > 10000: raise ValueError("Wikidata search continuation exceeds supported bound")

    def discover(self, query, checkpoint=None):
        import json, urllib.parse
        from .acquisition import _safe_request
        self.validate_configuration(query)
        offset = int((checkpoint or {}).get("continue", 0))
        result_limit=min(int(query.get("page_size",50)),int(query.get("_remaining_limit",query.get("page_size",50))))
        params = {"action":"wbsearchentities", "search":query["search"],
                  "language":query.get("language","en"), "type":"item",
                  "limit":str(result_limit), "continue":str(offset), "format":"json"}
        endpoint = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode(params)
        with _safe_request(endpoint, {"www.wikidata.org"}, float(query.get("timeout",30))) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
        if len(raw)>4*1024*1024: raise ValueError("Wikidata response exceeded 4 MiB")
        payload=json.loads(raw)
        if not isinstance(payload,dict) or not isinstance(payload.get("search"),list):
            raise ValueError("Wikidata search response is malformed")
        rows=payload["search"]
        records=[]
        for row in rows:
            if not isinstance(row,dict) or not isinstance(row.get("id"),str): continue
            records.append(row)
        if records:
            detail_params={"action":"wbgetentities","ids":"|".join(row["id"] for row in records),
                           "props":"info|labels|descriptions|aliases|claims|sitelinks",
                           "languages":query.get("language","en"),"format":"json"}
            detail_url="https://www.wikidata.org/w/api.php?"+urllib.parse.urlencode(detail_params)
            with _safe_request(detail_url,{"www.wikidata.org"},float(query.get("timeout",30))) as detail_response:
                detail_raw=detail_response.read(8*1024*1024+1)
            if len(detail_raw)>8*1024*1024: raise ValueError("Wikidata entity detail response exceeded 8 MiB")
            detail_payload=json.loads(detail_raw)
            entities=detail_payload.get("entities",{}) if isinstance(detail_payload,dict) else {}
            for row in records:
                entity=entities.get(row["id"],{})
                row["entity_data"]=entity if isinstance(entity,dict) else {}
        next_offset=offset+len(rows)
        prior=checkpoint or {}
        if prior and (prior.get("search") not in (None,query["search"]) or prior.get("language") not in (None,query.get("language","en"))):
            raise ValueError("Wikidata checkpoint belongs to a different search or language")
        complete=len(rows)<result_limit or next_offset>=10000
        return SourcePage(records, {"continue":next_offset, "search":query["search"],
                                    "language":query.get("language","en")}, complete)

    def normalize(self, row):
        qid=row["id"]
        return {"id":qid, "url":row.get("concepturi") or f"https://www.wikidata.org/entity/{qid}",
                "title":row.get("label"), "description":row.get("description"),
                "platform":"wikidata", "rights_status":"metadata_only",
                "modified_at":(row.get("entity_data") or {}).get("modified"),
                "extra":{"qid":qid,"aliases":row.get("aliases",[]),"match":row.get("match"),
                         "language":row.get("repository","wikidata"),"entity_data":row.get("entity_data",{})},
                "provenance":{"source_url":"https://www.wikidata.org/w/api.php",
                              "source_record_url":row.get("concepturi")}}

\nADAPTERS = {"rfc-editor": RfcEditorAdapter, "internet-archive": InternetArchiveAdapter, "common-crawl": CommonCrawlAdapter, "wikidata": WikidataAdapter}
