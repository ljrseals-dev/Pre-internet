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
        records = discover_rfcs(cutoff_year=int(query.get("cutoff_year", 1996)), timeout=float(query.get("timeout", 30)))
        size = int(query.get("page_size", 100))
        page = records[offset:offset+size]
        end = offset + len(page)
        return SourcePage(page, {"offset": end}, end >= len(records))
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
        page_no = int((checkpoint or {}).get("page", 1))
        size = int(query.get("page_size", 100))
        records = discover_items(str(query["query"]), rows=size, page=page_no, timeout=float(query.get("timeout", 30)))
        return SourcePage(records, {"page": page_no+1}, len(records) < size)
    def normalize(self, record): return dict(record)

ADAPTERS = {"rfc-editor": RfcEditorAdapter, "internet-archive": InternetArchiveAdapter}
