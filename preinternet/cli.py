"""Command line interface for the Pre-internet acquisition pipeline."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .acquisition import AcquisitionError, acquire_record, append_jsonl, verify_manifest
from .rfc import discover_rfcs


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    records = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError("record must be a JSON object")
            records.append(value)
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError(f"{path}:{line_number}: {exc}") from exc
    return records


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in records), encoding="utf-8")


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="preinternet", description="Historical internet source discovery and rights-aware acquisition")
    commands = root.add_subparsers(dest="command", required=True)
    discover = commands.add_parser("discover-rfcs", help="Create metadata records from the official RFC Editor index")
    discover.add_argument("--cutoff-year", type=int, default=1996)
    discover.add_argument("--limit", type=int)
    discover.add_argument("--output", type=Path, default=Path("data/manifests/rfcs.jsonl"))
    acquire = commands.add_parser("acquire", help="Acquire records from a JSONL manifest")
    acquire.add_argument("manifest", type=Path)
    acquire.add_argument("--host", action="append", required=True, dest="hosts", help="Explicit HTTPS hostname allowlist; repeat as needed")
    acquire.add_argument("--output", type=Path, default=Path("data/manifests/acquired.jsonl"))
    acquire.add_argument("--objects", type=Path, default=Path("data/objects/sha256"))
    acquire.add_argument("--max-bytes", type=int, default=20 * 1024 * 1024)
    acquire.add_argument("--timeout", type=float, default=30.0)
    acquire.add_argument("--delay", type=float, default=1.0)
    acquire.add_argument("--allow-unknown-rights", action="store_true", help="Explicitly permit records whose rights status is unknown")
    acquire.add_argument("--yes", action="store_true", help="Confirm network acquisition")
    verify = commands.add_parser("verify", help="Verify downloaded artifacts against SHA-256 manifest entries")
    verify.add_argument("manifest", type=Path)
    verify.add_argument("--root", type=Path, default=Path("."))
    report = commands.add_parser("report", help="Summarize manifest acquisition states")
    report.add_argument("manifest", type=Path)
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "discover-rfcs":
            if args.limit is not None and args.limit <= 0:
                raise ValueError("limit must be positive")
            records = discover_rfcs(cutoff_year=args.cutoff_year, limit=args.limit)
            write_jsonl(args.output, records)
            print(f"Discovered {len(records)} RFC metadata records -> {args.output}")
            return 0
        if args.command == "acquire":
            if not args.yes:
                print("Refusing network access without --yes. Review the manifest and rights first.", file=sys.stderr)
                return 2
            if args.max_bytes <= 0 or args.timeout <= 0 or args.delay < 0:
                raise ValueError("max-bytes and timeout must be positive; delay cannot be negative")
            records = load_jsonl(args.manifest)
            completed = []
            failures = []
            hosts = {host.lower().strip() for host in args.hosts}
            for record in records:
                try:
                    completed.append(acquire_record(
                        record, args.objects, hosts, max_bytes=args.max_bytes,
                        timeout=args.timeout, delay=args.delay,
                        allow_unknown_rights=args.allow_unknown_rights,
                    ))
                except AcquisitionError as exc:
                    failed = dict(record)
                    failed["download_status"] = "blocked" if "Rights status" in str(exc) else "unavailable"
                    failed.setdefault("provenance", {})
                    failed["provenance"] = dict(failed["provenance"])
                    failed["provenance"]["acquisition_error"] = str(exc)
                    failures.append(failed)
                    print(f"SKIP {record.get('id', '<no-id>')}: {exc}", file=sys.stderr)
            write_jsonl(args.output, completed + failures)
            print(f"Acquired {len(completed)}; skipped/failed {len(failures)} -> {args.output}")
            return 1 if failures else 0
        if args.command == "verify":
            checked, errors = verify_manifest(args.manifest, args.root)
            print(f"Verified {checked} artifact(s); errors: {len(errors)}")
            for error in errors:
                print(error, file=sys.stderr)
            return 1 if errors else 0
        if args.command == "report":
            records = load_jsonl(args.manifest)
            counts: dict[str, int] = {}
            for record in records:
                status = str(record.get("download_status", "unknown"))
                counts[status] = counts.get(status, 0) + 1
            print(json.dumps({"records": len(records), "download_status": counts}, indent=2, sort_keys=True))
            return 0
    except (AcquisitionError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
