"""Internet Archive metadata discovery and scanned-file cataloging.

This adapter catalogs item/file metadata only. It never assumes that an IA
item's availability or repository license grants redistribution rights.
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from .acquisition import AcquisitionError, USER_AGENT, utc_now

ADVANCED_SEARCH = "https://archive.org/advancedsearch.php"
METADATA_BASE = "https://archive.org/metadata/"
SCANNED_EXTENSIONS = {".pdf", ".djvu", ".tif", ".tiff", ".jp2", ".jpg", ".jpeg", ".png"}


def _get_json(url: str, timeout: float = 30.0) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(20 * 1024 * 1024 + 1)
    except Exception as exc:
        raise AcquisitionError(f"Internet Archive metadata request failed: {exc}") from exc
    if len(raw) > 20 * 1024 * 1024:
        raise AcquisitionError("Internet Archive metadata response exceeded 20 MiB")
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AcquisitionError(f"Invalid Internet Archive JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise AcquisitionError("Internet Archive response must be a JSON object")
    return value


def discover_items(query: str, *, rows: int = 100, page: int = 1, timeout: float = 30.0) -> list[dict[str, Any]]:
    """Search IA's public metadata index; returned rights remain unknown."""
    if not query.strip() or rows < 1 or rows > 500 or page < 1:
        raise ValueError("query is required; rows must be 1..500 and page >= 1")
    params = urllib.parse.urlencode([
        ("q", query), ("fl[]", "identifier"), ("fl[]", "title"),
        ("fl[]", "date"), ("fl[]", "mediatype"), ("rows", str(rows)),
        ("page", str(page)), ("output", "json"),
    ])
    payload = _get_json(f"{ADVANCED_SEARCH}?{params}", timeout)
    docs = payload.get("response", {}).get("docs", [])
    if not isinstance(docs, list):
        raise AcquisitionError("Internet Archive search response has no document list")
    records = []
    observed = utc_now()
    for doc in docs:
        identifier = doc.get("identifier")
        if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", identifier):
            continue
        title = doc.get("title") if isinstance(doc.get("title"), str) else identifier
        item_url = f"https://archive.org/details/{identifier}"
        records.append({
            "id": f"ia-{identifier}",
            "domain": "archive.org",
            "url": item_url,
            "canonical_url": item_url,
            "source_repository": "internet-archive",
            "platform": "other",
            "content_type": str(doc.get("mediatype") or "archive-item"),
            "mime_type": None,
            "language": None,
            "title": title,
            "description": "Internet Archive item metadata record; files require separate rights review.",
            "file_size_bytes": None,
            "content_hash": None,
            "hash_algorithm": "sha256",
            "artifact_path": None,
            "acquired_at": None,
            "first_seen": observed,
            "last_seen": observed,
            "published_at": _date_to_iso(doc.get("date")),
            "crawl_date": observed,
            "download_status": "pending",
            "ocr_status": "not_processed",
            "rights_status": "unknown",
            "is_duplicate": False,
            "duplicate_of": None,
            "social_metadata": None,
            "provenance": {
                "source_url": ADVANCED_SEARCH,
                "captured_by": "preinternet-internet-archive-adapter",
                "license": None,
                "notes": "Search result only. Review item-level and file-level rights before acquisition."
            },
            "extra": {"archive_identifier": identifier, "item_metadata_url": f"{METADATA_BASE}{identifier}", "mediatype": doc.get("mediatype"), "search_query": query, "published_date_original": doc.get("date")}
        })
    return records


def _date_to_iso(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    candidate = value.strip()
    if re.fullmatch(r"\d{4}", candidate):
        return f"{candidate}-01-01T00:00:00+00:00"
    if re.fullmatch(r"\d{4}-\d{2}", candidate):
        return f"{candidate}-01T00:00:00+00:00"
    try:
        parsed = datetime.fromisoformat(candidate.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.isoformat()
    except ValueError:
        return None


def discover_scanned_files(identifier: str, *, timeout: float = 30.0) -> list[dict[str, Any]]:
    """List scan/PDF derivatives for an IA item without downloading them."""
    if not re.fullmatch(r"[A-Za-z0-9._-]+", identifier):
        raise ValueError("invalid Internet Archive identifier")
    payload = _get_json(f"{METADATA_BASE}{urllib.parse.quote(identifier, safe='')}", timeout)
    metadata = payload.get("metadata", {}) if isinstance(payload.get("metadata"), dict) else {}
    files = payload.get("files", [])
    if not isinstance(files, list):
        raise AcquisitionError("Internet Archive metadata has no file list")
    observed = utc_now()
    records = []
    for item in files:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not isinstance(name, str) or name.startswith("/") or ".." in name.split("/"):
            continue
        suffix = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if suffix not in SCANNED_EXTENSIONS:
            continue
        encoded_name = urllib.parse.quote(name, safe="/")
        file_url = f"https://archive.org/download/{identifier}/{encoded_name}"
        records.append({
            "id": f"iafile-{identifier}-{name}",
            "domain": "archive.org",
            "url": file_url,
            "canonical_url": file_url,
            "source_repository": "internet-archive",
            "platform": "arpanet-document" if "arpanet" in identifier.lower() else "other",
            "content_type": "scanned-document",
            "mime_type": item.get("format"),
            "language": None,
            "title": str(metadata.get("title") or identifier) + " — " + name,
            "description": "Scanned file discovered from Internet Archive item metadata; not downloaded.",
            "file_size_bytes": int(item["size"]) if str(item.get("size", "")).isdigit() else None,
            "content_hash": None,
            "hash_algorithm": "sha256",
            "artifact_path": None,
            "acquired_at": None,
            "first_seen": observed,
            "last_seen": observed,
            "published_at": _date_to_iso(metadata.get("date")),
            "crawl_date": observed,
            "download_status": "pending",
            "ocr_status": "not_processed",
            "rights_status": "unknown",
            "is_duplicate": False,
            "duplicate_of": None,
            "social_metadata": None,
            "provenance": {
                "source_url": f"{METADATA_BASE}{identifier}",
                "captured_by": "preinternet-internet-archive-adapter",
                "license": metadata.get("licenseurl"),
                "notes": "File-level rights and terms require review; license metadata is retained as a claim, not approval."
            },
            "extra": {"archive_identifier": identifier, "archive_filename": name, "archive_format": item.get("format"), "source_file_md5": item.get("md5"), "ocr_candidate": True, "published_date_original": metadata.get("date")}
        })
    return records
