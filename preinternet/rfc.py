"""RFC Editor XML index adapter."""
from __future__ import annotations

import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any

from .acquisition import AcquisitionError, USER_AGENT, utc_now

INDEX_URL = "https://www.rfc-editor.org/rfc-index.xml"


def _child(node: ET.Element, name: str) -> ET.Element | None:
    return next((item for item in node if item.tag.rsplit("}", 1)[-1] == name), None)


def _text(node: ET.Element, name: str) -> str | None:
    found = _child(node, name)
    return "".join(found.itertext()).strip() if found is not None else None


def discover_rfcs(*, cutoff_year: int = 1996, limit: int | None = None, timeout: float = 30.0) -> list[dict[str, Any]]:
    if cutoff_year < 1969 or cutoff_year > datetime.now(timezone.utc).year + 1:
        raise ValueError("cutoff-year must be between 1969 and the near future")
    if limit is not None and limit <= 0:
        raise ValueError("limit must be positive")
    request = urllib.request.Request(INDEX_URL, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read(50 * 1024 * 1024 + 1)
    except Exception as exc:
        raise AcquisitionError(f"Could not retrieve RFC index: {exc}") from exc
    if len(payload) > 50 * 1024 * 1024:
        raise AcquisitionError("RFC index exceeded 50 MiB safety limit")
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise AcquisitionError(f"RFC index XML is invalid: {exc}") from exc
    records = []
    for entry in root.iter():
        if entry.tag.rsplit("}", 1)[-1] != "rfc-entry":
            continue
        doc_id = _text(entry, "doc-id") or ""
        match = re.fullmatch(r"RFC(\d+)", doc_id, re.IGNORECASE)
        if not match:
            continue
        number = int(match.group(1))
        title = _text(entry, "title") or f"RFC {number}"
        date_node = _child(entry, "date")
        year_text = _text(date_node, "year") if date_node is not None else None
        month_text = _text(date_node, "month") if date_node is not None else None
        if not year_text or not year_text.isdigit() or int(year_text) > cutoff_year:
            continue
        published = f"{int(year_text):04d}-01-01T00:00:00+00:00"
        if month_text:
            month_names = {name.lower(): index for index, name in enumerate(
                ["January", "February", "March", "April", "May", "June",
                 "July", "August", "September", "October", "November", "December"], 1)}
            month = month_names.get(month_text.lower())
            if month:
                published = f"{int(year_text):04d}-{month:02d}-01T00:00:00+00:00"
        url = f"https://www.rfc-editor.org/rfc/rfc{number}.txt"
        observed_at = utc_now()
        records.append({
            "id": f"rfc-{number:04d}", "domain": "www.rfc-editor.org",
            "url": url, "canonical_url": url, "source_repository": "rfc-editor",
            "platform": "rfc", "content_type": "text", "mime_type": "text/plain",
            "language": "en", "title": title, "description": f"RFC {number}",
            "file_size_bytes": None, "content_hash": None, "hash_algorithm": "sha256",
            "artifact_path": None, "acquired_at": None,
            "first_seen": observed_at, "last_seen": observed_at, "published_at": published,
            "crawl_date": None, "download_status": "pending", "ocr_status": "not_applicable",
            "rights_status": "unknown", "is_duplicate": False, "duplicate_of": None,
            "social_metadata": None,
            "provenance": {
                "source_url": INDEX_URL, "captured_by": "preinternet-rfc-adapter",
                "license": None,
                "notes": "Rights must be reviewed against the RFC Editor's current policy before acquisition."
            },
            "extra": {"rfc_number": number, "index_url": INDEX_URL, "published_date_original": (f"{int(year_text):04d}-{month:02d}" if month_text and month else f"{int(year_text):04d}")}
        })
    records.sort(key=lambda item: item["extra"]["rfc_number"])
    return records[:limit] if limit else records
