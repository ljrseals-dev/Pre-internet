"""Parser for operator-supplied Gopher menu (type 1) text files."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def parse_gopher_menu(path: Path, *, collection_id: str, host: str, port: int = 70, selector_prefix: str = "") -> list[dict[str, Any]]:
    """Normalize a Gopher menu dump. Does not connect to Gopher servers."""
    if not path.is_file() or not collection_id.strip() or not host.strip():
        raise ValueError("menu file, collection_id and host are required")
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535")
    observed = datetime.now(timezone.utc).isoformat()
    records = []
    for index, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines()):
        if line == ".":
            break
        if not line:
            continue
        fields = line.split("\t")
        if len(fields) < 4:
            continue
        display, selector, item_host, item_port = fields[:4]
        if not display or not item_host:
            continue
        try:
            parsed_port = int(item_port)
            if not 1 <= parsed_port <= 65535:
                continue
        except ValueError:
            continue
        item_type = display[0]
        label = display[1:] if len(display) > 1 else display
        selector = selector_prefix + selector
        gopher_url = f"gopher://{item_host}:{parsed_port}/{item_type}{selector}"
        records.append({
            "id": f"gopher-{collection_id}-{index}",
            "domain": item_host,
            "url": gopher_url,
            "canonical_url": gopher_url,
            "source_repository": collection_id,
            "platform": "gopher",
            "content_type": "gopher-menu" if item_type == "1" else ("text" if item_type in {"0", "h"} else "binary"),
            "mime_type": None,
            "language": None,
            "title": label,
            "description": "Normalized from a supplied Gopher menu dump; no network request was made.",
            "file_size_bytes": None,
            "content_hash": None,
            "hash_algorithm": "sha256",
            "artifact_path": None,
            "acquired_at": None,
            "first_seen": observed,
            "last_seen": observed,
            "published_at": None,
            "crawl_date": observed,
            "download_status": "pending",
            "ocr_status": "not_processed",
            "rights_status": "unknown",
            "is_duplicate": False,
            "duplicate_of": None,
            "social_metadata": None,
            "provenance": {
                "source_url": f"urn:preinternet:gopher-menu:{collection_id}",
                "captured_by": "preinternet-gopher-menu-parser",
                "license": None,
                "notes": "Selector metadata only. Gopher content access and rights require separate review."
            },
            "extra": {"collection_id": collection_id, "item_type": item_type, "selector": selector, "host": item_host, "port": parsed_port, "menu_line": index + 1}
        })
    return records
