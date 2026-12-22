"""Command line interface for historical internet discovery and cataloging."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from typing import Any
from .acquisition import AcquisitionError,acquire_record,verify_manifest
from .catalog import Catalog
from .gopher import parse_gopher_menu
from .internet_archive import discover_items,discover_scanned_files
from .rfc import discover_rfcs
from .usenet import parse_mbox

def load_jsonl(path:Path)->list[dict[str,Any]]:
    records=[]
    for number,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        try:
            value=json.loads(line)
            if not isinstance(value,dict): raise ValueError("record must be a JSON object")
            records.append(value)
        except (json.JSONDecodeError,ValueError) as exc: raise ValueError(f"{path}:{number}: {exc}") from exc
    return records

def write_jsonl(path:Path,records:list[dict[str,Any]])->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",encoding="utf-8") as stream:
        for item in records: stream.write(json.dumps(item,ensure_ascii=False,sort_keys=True)+"\n")

def parser()->argparse.ArgumentParser:
    root=argparse.ArgumentParser(prog="preinternet",description="Historical internet discovery, cataloging and rights-aware acquisition")
    commands=root.add_subparsers(dest="command",required=True)
    discover=commands.add_parser("discover-rfcs",help="Create metadata records from the official RFC Editor index")
    discover.add_argument("--cutoff-year",type=int,default=1996); discover.add_argument("--limit",type=int)
    discover.add_argument("--output",type=Path,default=Path("data/manifests/rfcs.jsonl"))
    ia=commands.add_parser("discover-ia",help="Search Internet Archive metadata; does not download files")
    ia.add_argument("--query",required=True); ia.add_argument("--rows",type=int,default=100); ia.add_argument("--page",type=int,default=1)
    ia.add_argument("--output",type=Path,default=Path("data/manifests/internet-archive.jsonl"))
    scans=commands.add_parser("discover-ia-scans",help="List scanned files for an Internet Archive item; metadata only")
    scans.add_argument("identifier"); scans.add_argument("--output",type=Path,default=Path("data/manifests/ia-scans.jsonl"))
    mbox=commands.add_parser("parse-mbox",help="Normalize an operator-supplied local Usenet mbox file")
    mbox.add_argument("path",type=Path); mbox.add_argument("--collection-id",required=True); mbox.add_argument("--source-url")
    mbox.add_argument("--output",type=Path,default=Path("data/manifests/usenet.jsonl"))
    gopher=commands.add_parser("parse-gopher-menu",help="Normalize an operator-supplied local Gopher menu dump")
    gopher.add_argument("path",type=Path); gopher.add_argument("--collection-id",required=True); gopher.add_argument("--host",required=True)
    gopher.add_argument("--port",type=int,default=70); gopher.add_argument("--selector-prefix",default="")
    gopher.add_argument("--output",type=Path,default=Path("data/manifests/gopher.jsonl"))
    acquire=commands.add_parser("acquire",help="Acquire records from a reviewed JSONL manifest")
    acquire.add_argument("manifest",type=Path); acquire.add_argument("--host",action="append",required=True,dest="hosts")
    acquire.add_argument("--output",type=Path,default=Path("data/manifests/acquired.jsonl"))
    acquire.add_argument("--objects",type=Path,default=Path("data/objects/sha256")); acquire.add_argument("--max-bytes",type=int,default=20*1024*1024)
    acquire.add_argument("--timeout",type=float,default=30.0); acquire.add_argument("--delay",type=float,default=1.0)
    acquire.add_argument("--allow-unknown-rights",action="store_true",help="Legacy escape hatch; do not use for unattended jobs")
    acquire.add_argument("--yes",action="store_true",help="Confirm network acquisition")
    verify=commands.add_parser("verify",help="Verify downloaded artifacts against SHA-256 manifest entries")
    verify.add_argument("manifest",type=Path); verify.add_argument("--root",type=Path,default=Path("."))
    report=commands.add_parser("report",help="Summarize manifest acquisition states"); report.add_argument("manifest",type=Path)

    catalog=commands.add_parser("catalog",help="Import, search and export the local SQLite metadata catalog")
    sub=catalog.add_subparsers(dest="catalog_command",required=True)
    imp=sub.add_parser("import",help="Stream source records from JSONL into SQLite")
    imp.add_argument("file",type=Path); imp.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    search=sub.add_parser("search",help="Search catalog metadata")
    search.add_argument("query",nargs="?",default=""); search.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    search.add_argument("--source"); search.add_argument("--rights"); search.add_argument("--platform"); search.add_argument("--limit",type=int,default=50)
    export=sub.add_parser("export",help="Export source records as JSONL")
    export.add_argument("output",type=Path); export.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    return root

def main(argv:list[str]|None=None)->int:
    args=parser().parse_args(argv)
    try:
        if args.command=="catalog":
            with Catalog(args.db) as catalog:
                if args.catalog_command=="import":
                    count=catalog.import_jsonl(args.file); print(f"Imported {count} source record(s); catalog total: {catalog.count()}")
                elif args.catalog_command=="search":
                    for record in catalog.search(args.query,source_id=args.source,rights_status=args.rights,platform=args.platform,limit=args.limit):
                        print(json.dumps(record,ensure_ascii=False,sort_keys=True))
                elif args.catalog_command=="export":
                    count=catalog.export_jsonl(args.output); print(f"Exported {count} source record(s) -> {args.output}")
            return 0
        if args.command=="discover-rfcs":
            if args.limit is not None and args.limit<=0: raise ValueError("limit must be positive")
            records=discover_rfcs(cutoff_year=args.cutoff_year,limit=args.limit)
        elif args.command=="discover-ia": records=discover_items(args.query,rows=args.rows,page=args.page)
        elif args.command=="discover-ia-scans": records=discover_scanned_files(args.identifier)
        elif args.command=="parse-mbox": records=parse_mbox(args.path,collection_id=args.collection_id,source_url=args.source_url)
        elif args.command=="parse-gopher-menu":
            records=parse_gopher_menu(args.path,collection_id=args.collection_id,host=args.host,port=args.port,selector_prefix=args.selector_prefix)
        elif args.command=="acquire":
            if not args.yes:
                print("Refusing network access without --yes. Review the manifest and rights first.",file=sys.stderr); return 2
            if args.max_bytes<=0 or args.timeout<=0 or args.delay<0: raise ValueError("max-bytes and timeout must be positive; delay cannot be negative")
            records=load_jsonl(args.manifest); completed=[]; failures=[]; hosts={h.lower().strip() for h in args.hosts}
            for record in records:
                try: completed.append(acquire_record(record,args.objects,hosts,max_bytes=args.max_bytes,timeout=args.timeout,delay=args.delay,allow_unknown_rights=args.allow_unknown_rights))
                except AcquisitionError as exc:
                    failed=dict(record); failed["download_status"]="blocked" if "Rights status" in str(exc) else "unavailable"
                    failed["provenance"]=dict(failed.get("provenance") or {}); failed["provenance"]["acquisition_error"]=str(exc)
                    failures.append(failed); print(f"SKIP {record.get('id','<no-id>')}: {exc}",file=sys.stderr)
            write_jsonl(args.output,completed+failures)
            print(f"Acquired {len(completed)}; skipped/failed {len(failures)} -> {args.output}")
            return 1 if failures else 0
        elif args.command=="verify":
            checked,errors=verify_manifest(args.manifest,args.root); print(f"Verified {checked} artifact(s); errors: {len(errors)}")
            for error in errors: print(error,file=sys.stderr)
            return 1 if errors else 0
        elif args.command=="report":
            records=load_jsonl(args.manifest); counts={}
            for record in records:
                status=str(record.get("download_status","unknown")); counts[status]=counts.get(status,0)+1
            print(json.dumps({"records":len(records),"download_status":counts},indent=2,sort_keys=True)); return 0
        else: return 2
        write_jsonl(args.output,records); print(f"Wrote {len(records)} metadata record(s) -> {args.output}"); return 0
    except (AcquisitionError,OSError,ValueError) as exc:
        print(f"error: {exc}",file=sys.stderr); return 2

if __name__=="__main__": raise SystemExit(main())
