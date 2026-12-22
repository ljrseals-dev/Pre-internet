"""Command line interface for historical internet discovery and cataloging."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from typing import Any
from .acquisition import AcquisitionError,acquire_record,verify_manifest
from .catalog import Catalog
from .discovery import DiscoveryStore, DiscoveryRunner
from .gopher import parse_gopher_menu
from .internet_archive import discover_items,discover_scanned_files
from .rfc import discover_rfcs
from .usenet import parse_mbox
from .global_catalog import (add_downloadable_resource, export_csv, global_search, import_wikidata_dump, iter_jsonl, streaming_import)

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
    acquire.add_argument("--yes",action="store_true",help="Confirm network acquisition")
    verify=commands.add_parser("verify",help="Verify downloaded artifacts against SHA-256 manifest entries")
    verify.add_argument("manifest",type=Path); verify.add_argument("--root",type=Path,default=Path("."))

    catalog=commands.add_parser("catalog",help="Import, search and export the local SQLite metadata catalog")
    sub=catalog.add_subparsers(dest="catalog_command",required=True)
    imp=sub.add_parser("import",help="Stream source records from JSONL into SQLite")
    imp.add_argument("file",type=Path); imp.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    search=sub.add_parser("search",help="Search catalog metadata")
    search.add_argument("query",nargs="?",default=""); search.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    search.add_argument("--source"); search.add_argument("--rights"); search.add_argument("--platform"); search.add_argument("--format"); search.add_argument("--date-from"); search.add_argument("--date-to"); search.add_argument("--limit",type=int,default=50)
    migrate=sub.add_parser("migrate",help="Apply additive catalog schema migrations")
    migrate.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    validate=sub.add_parser("validate",help="Check catalog integrity and rights vocabulary")
    validate.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    export=sub.add_parser("export",help="Export source records as JSONL")
    export.add_argument("output",type=Path); export.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))

    sources=commands.add_parser("sources",help="Inspect registered historical metadata sources")
    source_sub=sources.add_subparsers(dest="sources_command",required=True)
    source_sub.add_parser("list",help="List source registry entries")
    collections=source_sub.add_parser("collections",help="Discover official Common Crawl collection IDs")
    collections.add_argument("--execute",action="store_true",help="Authorize the network request; default is dry-run")
    inspect=source_sub.add_parser("inspect",help="Inspect one source")
    inspect.add_argument("source_id")
    discovery=commands.add_parser("discover",help="Run and inspect resumable metadata discovery jobs")
    discovery_sub=discovery.add_subparsers(dest="discover_command",required=True)
    run=discovery_sub.add_parser("run")
    run.add_argument("source_id"); run.add_argument("--limit",type=int,default=500)
    run.add_argument("--runtime",type=float,default=60); run.add_argument("--page-size",type=int,default=20)
    run.add_argument("--delay",type=float); run.add_argument("--retry-limit",type=int,default=3)
    run.add_argument("--query"); run.add_argument("--cutoff-year",type=int,default=1996)
    run.add_argument("--crawl-id"); run.add_argument("--url-pattern"); run.add_argument("--language",default="en")
    run.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    run.add_argument("--dry-run",action="store_true",default=True,help="Validate only; this is the default")
    run.add_argument("--execute",action="store_true",help="Authorize network discovery")
    resume=discovery_sub.add_parser("resume")
    resume.add_argument("job_id"); resume.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    resume.add_argument("--limit",type=int,default=500); resume.add_argument("--dry-run",action="store_true",default=True); resume.add_argument("--execute",action="store_true")
    for action in ("status","history"):
        item=discovery_sub.add_parser(action); item.add_argument("job_id" if action=="status" else "source_id")
        item.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    rights=commands.add_parser("rights",help="Inspect append-only rights decisions")
    rights_sub=rights.add_subparsers(dest="rights_command",required=True)
    for action in ("inspect","history"):
        item=rights_sub.add_parser(action); item.add_argument("record_id"); item.add_argument("--source",required=True)
        item.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    reports=commands.add_parser("report",help="Catalog and discovery reports")
    reports_sub=reports.add_subparsers(dest="report_command",required=True)
    reports_sub.add_parser("sources")
    report_discovery=reports_sub.add_parser("discovery"); report_discovery.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    report_manifest=reports_sub.add_parser("manifest"); report_manifest.add_argument("manifest",type=Path)
    for report_name in ("resources","coverage","ingestion"):
        item=reports_sub.add_parser(report_name); item.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))


    imports=commands.add_parser("import",help="Stream external metadata into the catalog")
    import_sub=imports.add_subparsers(dest="import_command",required=True)
    for fmt in ("jsonl","csv"):
        item=import_sub.add_parser(fmt); item.add_argument("file",type=Path)
        item.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    dump=import_sub.add_parser("wikidata-dump",help="Stream a local official Wikidata JSONL or .bz2 entity dump")
    dump.add_argument("file",type=Path); dump.add_argument("--limit",type=int,default=10000)
    dump.add_argument("--batch-size",type=int,default=100); dump.add_argument("--job-id")
    dump.add_argument("--execute",action="store_true",help="Authorize local dump processing; default is dry-run")
    dump.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    exports=commands.add_parser("export",help="Export catalog metadata")
    export_sub=exports.add_subparsers(dest="export_command",required=True)
    for fmt in ("jsonl","csv"):
        item=export_sub.add_parser(fmt); item.add_argument("output",type=Path)
        item.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    resources=commands.add_parser("resources",help="Inspect the downloadable-resource metadata index")
    resource_sub=resources.add_subparsers(dest="resources_command",required=True)
    rindex=resource_sub.add_parser("index"); rindex.add_argument("manifest",type=Path); rindex.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    rlist=resource_sub.add_parser("list"); rlist.add_argument("--format"); rlist.add_argument("--rights")
    rlist.add_argument("--limit",type=int,default=100); rlist.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
    rinspect=resource_sub.add_parser("inspect"); rinspect.add_argument("resource_id")
    rinspect.add_argument("--db",type=Path,default=Path("data/catalog/preinternet.sqlite"))
\n    return root

def main(argv:list[str]|None=None)->int:
    args=parser().parse_args(argv)
    try:

        if args.command=="import":
            with DiscoveryStore(args.db) as store:
                if args.import_command in {"jsonl","csv"}:
                    result=streaming_import(store,args.file,args.import_command)
                else:
                    if not args.file.is_file(): raise ValueError("Wikidata dump file does not exist")
                    if not args.execute:
                        result={"status":"dry_run","file":str(args.file),"size_bytes":args.file.stat().st_size,"limit":args.limit,"network_requested":False}
                    else:
                        result=import_wikidata_dump(store,args.file,limit=args.limit,batch_size=args.batch_size,resume_job_id=args.job_id)
            print(json.dumps(result,indent=2,sort_keys=True)); return 0
        if args.command=="export":
            with DiscoveryStore(args.db) as store:
                if args.export_command=="csv": count=export_csv(store.db,args.output)
                else:
                    with Catalog(args.db) as catalog: count=catalog.export_jsonl(args.output)
            print(json.dumps({"exported":count,"path":str(args.output),"format":args.export_command})); return 0
        if args.command=="resources":
            with DiscoveryStore(args.db) as store:
                if args.resources_command=="index":
                    count=0
                    for number,raw,resource in iter_jsonl(args.manifest):
                        if isinstance(resource,Exception): raise ValueError(f"{args.manifest}:{number}: invalid JSON: {resource}")
                        add_downloadable_resource(store.db,resource); count+=1
                    result={"indexed":count}
                elif args.resources_command=="list":
                    if not 1<=args.limit<=10000: raise ValueError("resource list limit must be 1..10000")
                    clauses=[]; params=[]
                    if args.format: clauses.append("LOWER(format)=LOWER(?)"); params.append(args.format.lstrip("."))
                    if args.rights: clauses.append("rights_status=?"); params.append(args.rights)
                    where=" WHERE "+" AND ".join(clauses) if clauses else ""
                    rows=store.db.execute("SELECT * FROM downloadable_resources"+where+" ORDER BY discovered_at DESC LIMIT ?",(*params,args.limit)).fetchall()
                    result=[dict(row) for row in rows]
                else:
                    row=store.db.execute("SELECT * FROM downloadable_resources WHERE resource_id=?",(args.resource_id,)).fetchone()
                    if row is None: raise ValueError("resource not found")
                    result=dict(row)
            print(json.dumps(result,indent=2,sort_keys=True)); return 0
        if args.command=="sources":
            registry=json.loads((Path(__file__).parent/"source_registry.json").read_text(encoding="utf-8"))
            entries=registry["sources"]
            if args.sources_command=="list":
                print(json.dumps(entries,indent=2,sort_keys=True))
            elif args.sources_command=="collections":
                if not args.execute:
                    print(json.dumps({"status":"dry_run","source_id":"common-crawl","network_requested":False}))
                else:
                    from .adapters import CommonCrawlAdapter
                    print(json.dumps(CommonCrawlAdapter().list_collections(),indent=2,sort_keys=True))
            else:
                found=next((item for item in entries if item["source_id"]==args.source_id),None)
                if found is None: raise ValueError(f"unknown source: {args.source_id}")
                print(json.dumps(found,indent=2,sort_keys=True))
            return 0
        if args.command=="discover":
            with DiscoveryStore(args.db) as store:
                runner=DiscoveryRunner(store)
                if args.discover_command=="run":
                    query={"page_size":args.page_size}
                    if args.source_id=="rfc-editor": query["cutoff_year"]=args.cutoff_year
                    elif args.source_id=="internet-archive":
                        if not args.query: raise ValueError("--query is required for Internet Archive")
                        query["query"]=args.query
                    elif args.source_id=="common-crawl":
                        if not args.crawl_id or not args.url_pattern: raise ValueError("--crawl-id and --url-pattern are required for Common Crawl")
                        query.update({"crawl_id":args.crawl_id,"url":args.url_pattern,"page_size":min(args.page_size,20)})
                    elif args.source_id=="wikidata":
                        if not args.query: raise ValueError("--query is required for Wikidata search")
                        query.update({"search":args.query,"language":args.language,"page_size":min(args.page_size,50)})
                    result=runner.run(args.source_id,query,limit=args.limit,max_runtime=args.runtime,
                                      dry_run=not args.execute,network_authorized=args.execute,
                                      request_delay=args.delay,retry_limit=args.retry_limit)
                    print(json.dumps(result,indent=2,sort_keys=True)); return 0
                if args.discover_command=="resume":
                    prior=store.job(args.job_id)
                    if prior is None: raise ValueError("unknown discovery job")
                    query=json.loads(prior["query_json"])
                    result=runner.run(prior["source_id"],query,limit=args.limit,dry_run=not args.execute,
                                      network_authorized=args.execute,resume_job_id=args.job_id)
                    print(json.dumps(result,indent=2,sort_keys=True)); return 0
                if args.discover_command=="status":
                    result=store.job(args.job_id)
                    if result is None: raise ValueError("unknown discovery job")
                    print(json.dumps(result,indent=2,sort_keys=True)); return 0
                rows=store.db.execute("SELECT * FROM checkpoint_history WHERE source_id=? ORDER BY history_id",(args.source_id,)).fetchall()
                print(json.dumps([dict(row) for row in rows],indent=2,sort_keys=True)); return 0
        if args.command=="rights":
            with DiscoveryStore(args.db) as store:
                rows=store.db.execute("SELECT * FROM rights_decisions WHERE source_id=? AND source_record_id=? ORDER BY decided_at",(args.source,args.record_id)).fetchall()
                print(json.dumps([dict(row) for row in rows],indent=2,sort_keys=True)); return 0
        if args.command=="report" and args.report_command=="manifest":
            records=load_jsonl(args.manifest); counts={}
            for record in records:
                status=str(record.get("download_status","unknown")); counts[status]=counts.get(status,0)+1
            print(json.dumps({"records":len(records),"download_status":counts},indent=2,sort_keys=True)); return 0
        if args.command=="report" and args.report_command=="sources":
            registry=json.loads((Path(__file__).parent/"source_registry.json").read_text(encoding="utf-8"))
            counts={}
            for item in registry["sources"]: counts[item["status"]]=counts.get(item["status"],0)+1
            print(json.dumps({"sources":len(registry["sources"]),"by_status":counts},indent=2,sort_keys=True)); return 0
        if args.command=="report" and args.report_command=="discovery":
            with DiscoveryStore(args.db) as store:
                rows=store.db.execute("SELECT source_id,status,COUNT(*) AS jobs,SUM(records_seen) AS records FROM discovery_jobs GROUP BY source_id,status ORDER BY source_id,status").fetchall()
                print(json.dumps([dict(row) for row in rows],indent=2,sort_keys=True)); return 0

        if args.command=="report" and args.report_command in {"resources","coverage","ingestion"}:
            with DiscoveryStore(args.db) as store:
                if args.report_command=="resources":
                    result={"resources":store.db.execute("SELECT COUNT(*) FROM downloadable_resources").fetchone()[0],
                            "by_format":[dict(x) for x in store.db.execute("SELECT format,COUNT(*) AS count FROM downloadable_resources GROUP BY format ORDER BY count DESC")],
                            "by_rights":[dict(x) for x in store.db.execute("SELECT rights_status,COUNT(*) AS count FROM downloadable_resources GROUP BY rights_status")]}
                elif args.report_command=="coverage":
                    result={"source_records":store.db.execute("SELECT COUNT(*) FROM source_records").fetchone()[0],
                            "entities":store.db.execute("SELECT COUNT(*) FROM entities").fetchone()[0],
                            "website_captures":store.db.execute("SELECT COUNT(*) FROM website_captures").fetchone()[0],
                            "resources":store.db.execute("SELECT COUNT(*) FROM downloadable_resources").fetchone()[0],
                            "sources":[dict(x) for x in store.db.execute("SELECT source_id,COUNT(*) AS records FROM source_records GROUP BY source_id ORDER BY records DESC")]}
                else:
                    result={"jobs":[dict(x) for x in store.db.execute("SELECT input_format,status,COUNT(*) AS jobs,SUM(records_seen) AS seen,SUM(records_imported) AS imported,SUM(records_rejected) AS rejected FROM ingestion_jobs GROUP BY input_format,status")]}
            print(json.dumps(result,indent=2,sort_keys=True)); return 0
        if args.command=="catalog" and args.catalog_command=="validate":
            with DiscoveryStore(args.db) as store:
                integrity=store.db.execute("PRAGMA integrity_check").fetchone()[0]
                invalid=store.db.execute("SELECT COUNT(*) FROM source_records WHERE rights_status NOT IN ('unknown','metadata_only','review_required','approved','restricted','prohibited','public_domain_verified','license_verified')").fetchone()[0]
                malformed=0
                for row in store.db.execute("SELECT payload_json FROM source_records"):
                    try:
                        if not isinstance(json.loads(row["payload_json"]),dict): malformed+=1
                    except (ValueError,TypeError): malformed+=1
                report={"integrity_check":integrity,"invalid_rights_statuses":invalid,"malformed_payloads":malformed,"source_records":store.db.execute("SELECT COUNT(*) FROM source_records").fetchone()[0]}
                print(json.dumps(report,indent=2,sort_keys=True))
                return 0 if integrity=="ok" and invalid==0 and malformed==0 else 1
        if args.command=="catalog" and args.catalog_command=="migrate":
            with DiscoveryStore(args.db) as store: print(f"Schema migrated; version {store.db.execute('SELECT MAX(version) FROM schema_migrations').fetchone()[0]}")
            return 0
        if args.command=="catalog":
            with Catalog(args.db) as catalog:
                if args.catalog_command=="import":
                    count=catalog.import_jsonl(args.file); print(f"Imported {count} source record(s); catalog total: {catalog.count()}")
                elif args.catalog_command=="search":
                    for record in global_search(catalog.db,args.query,source_id=args.source,rights_status=args.rights,
                                                platform=args.platform,resource_format=args.format,
                                                date_from=args.date_from,date_to=args.date_to,limit=args.limit):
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
                try: completed.append(acquire_record(record,args.objects,hosts,max_bytes=args.max_bytes,timeout=args.timeout,delay=args.delay))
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
