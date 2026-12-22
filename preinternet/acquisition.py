"""Safe, reproducible acquisition primitives.

The downloader is deliberately conservative: HTTPS only, explicit host allowlists,
per-record rights checks, bounded responses, content-addressed storage and JSONL
provenance manifests. It does not crawl links or unpack archives.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import socket
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

USER_AGENT = "PreInternet-Historical-Corpus/0.1 (+https://github.com/ljrseals-dev/Pre-internet)"
ALLOWED_RIGHTS = {"approved", "public_domain_verified", "license_verified"}


class AcquisitionError(Exception):
    """A source could not be safely or successfully acquired."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def validate_url(url: str, allowed_hosts: set[str]) -> urllib.parse.SplitResult:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https":
        raise AcquisitionError("Only HTTPS source URLs are allowed")
    if not parsed.hostname or parsed.username or parsed.password:
        raise AcquisitionError("URL must have a hostname and no embedded credentials")
    host = parsed.hostname.lower().rstrip(".")
    allowed = {item.lower().rstrip(".") for item in allowed_hosts}
    if host not in allowed:
        raise AcquisitionError(f"Host {host!r} is not in the explicit allowlist")
    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise AcquisitionError(f"Cannot resolve source host: {exc}") from exc
    for item in addresses:
        address = ipaddress.ip_address(item[4][0])
        if not address.is_global:
            raise AcquisitionError("Source host resolves to a non-public IP address")
    return parsed


def _safe_request(url: str, allowed_hosts: set[str], timeout: float):
    validate_url(url, allowed_hosts)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    opener = urllib.request.build_opener(_AllowlistedRedirectHandler(allowed_hosts))
    try:
        response = opener.open(request, timeout=timeout)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise AcquisitionError(f"Download failed: {exc}") from exc
    validate_url(response.geturl(), allowed_hosts)
    return response


class _AllowlistedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_hosts: set[str]):
        self.allowed_hosts = allowed_hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl, self.allowed_hosts)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def acquire_record(
    record: dict[str, Any],
    output_dir: Path,
    allowed_hosts: set[str],
    *,
    max_bytes: int = 20 * 1024 * 1024,
    timeout: float = 30.0,
    delay: float = 1.0,
    allow_unknown_rights: bool = False,
) -> dict[str, Any]:
    """Download one approved record and return an updated record.

    Unknown rights require an explicit opt-in; restricted/blocked records never
    download. Existing objects are verified before reuse.
    """
    rights = record.get("rights_status", "unknown")
    if allow_unknown_rights:
        raise AcquisitionError("The legacy unknown-rights acquisition override is disabled")
    if rights not in ALLOWED_RIGHTS:
        raise AcquisitionError(f"Rights status {rights!r} is not approved for download")
    decision = record.get("rights_decision")
    if not isinstance(decision, dict) or decision.get("status") != rights or not decision.get("reviewer") or not decision.get("evidence"):
        raise AcquisitionError("A matching, evidence-backed rights decision is required for acquisition")
    url = record.get("url", "")
    validate_url(url, allowed_hosts)
    started = utc_now()
    with _safe_request(url, allowed_hosts, timeout) as response:
        status = getattr(response, "status", 200)
        if status != 200:
            raise AcquisitionError(f"Unexpected HTTP status: {status}")
        length = response.headers.get("Content-Length")
        if length and int(length) > max_bytes:
            raise AcquisitionError(f"Source exceeds max-bytes limit ({max_bytes})")
        digest = hashlib.sha256()
        total = 0
        output_dir.mkdir(parents=True, exist_ok=True)
        fd, temporary_name = tempfile.mkstemp(prefix=".partial-", dir=str(output_dir))
        try:
            with os.fdopen(fd, "wb") as target:
                while True:
                    chunk = response.read(min(1024 * 1024, max_bytes + 1 - total))
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise AcquisitionError(f"Source exceeds max-bytes limit ({max_bytes})")
                    digest.update(chunk)
                    target.write(chunk)
                target.flush()
                os.fsync(target.fileno())
            hexdigest = digest.hexdigest()
            object_path = output_dir / hexdigest[:2] / hexdigest[2:4] / hexdigest
            object_path.parent.mkdir(parents=True, exist_ok=True)
            if object_path.exists():
                existing = hashlib.sha256(object_path.read_bytes()).hexdigest()
                if existing != hexdigest:
                    raise AcquisitionError("Existing content-addressed object failed checksum verification")
                os.unlink(temporary_name)
            else:
                os.replace(temporary_name, object_path)
        except Exception:
            if os.path.exists(temporary_name):
                os.unlink(temporary_name)
            raise
    result = dict(record)
    result.update({
        "file_size_bytes": total,
        "content_hash": hexdigest,
        "hash_algorithm": "sha256",
        "download_status": "downloaded",
        "acquired_at": utc_now(),
        "artifact_path": str(object_path),
        "crawl_date": started,
    })
    result.setdefault("provenance", {})
    result["provenance"] = dict(result["provenance"])
    result["provenance"].update({
        "source_url": url,
        "acquisition_method": "https-get",
        "acquisition_tool": "preinternet/0.1.0",
        "http_status": status,
        "content_type_header": response.headers.get("Content-Type"),
    })
    if delay > 0:
        time.sleep(delay)
    return result


def append_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def verify_manifest(manifest: Path, root: Path) -> tuple[int, list[str]]:
    checked = 0
    errors: list[str] = []
    if not manifest.exists():
        return checked, [f"Manifest not found: {manifest}"]
    for line_number, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
            digest = record.get("content_hash")
            if record.get("download_status") != "downloaded":
                continue
            if record.get("hash_algorithm") != "sha256" or not isinstance(digest, str) or len(digest) != 64:
                raise ValueError("missing or invalid SHA-256 metadata")
            path = Path(record.get("artifact_path", ""))
            if not path.is_absolute():
                path = root / path
            if not path.is_file():
                raise ValueError(f"artifact missing: {path}")
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual != digest:
                raise ValueError(f"checksum mismatch: expected {digest}, got {actual}")
            if path.stat().st_size != record.get("file_size_bytes"):
                raise ValueError("file size does not match manifest")
            checked += 1
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            errors.append(f"line {line_number}: {exc}")
    return checked, errors
