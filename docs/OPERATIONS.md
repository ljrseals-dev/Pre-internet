# Operations

Install in an isolated environment with Python 3.10 or later and run the test suite with python -m unittest discover -s tests -v.

List sources: python -m preinternet.cli sources list
Inspect a source: python -m preinternet.cli sources inspect rfc-editor
Apply additive migrations: python -m preinternet.cli catalog migrate
Validate catalog: python -m preinternet.cli catalog validate
Source report: python -m preinternet.cli report sources
Discovery report: python -m preinternet.cli report discovery
Dry-run discovery: python -m preinternet.cli discover run rfc-editor --limit 500
Authorized discovery: python -m preinternet.cli discover run rfc-editor --limit 500 --execute
Internet Archive requires an explicit query, for example --query 'identifier:utzoo*'.

Discovery is dry-run by default. --execute explicitly authorizes network access. Jobs are bounded by record limit and runtime. A database backup is recommended before migrations. Do not run multiple writers against the same SQLite catalog without coordinating write access.


## Global catalog operations

```sh
preinternet sources collections --execute\npreinternet discover run common-crawl --crawl-id CC-MAIN-2025-43 --url-pattern 'example.org/*' --limit 100 --execute
preinternet discover run wikidata --query 'ARPANET' --limit 100 --execute
preinternet import jsonl records.jsonl
preinternet import csv records.csv
preinternet import wikidata-dump entities.json.bz2 --limit 10000 --execute
preinternet resources index resource-manifest.jsonl
preinternet resources list --format pdf
preinternet export csv catalog.csv
preinternet report resources
preinternet report coverage
preinternet report ingestion
```

Local dump processing is dry-run by default and requires `--execute`. A dump resume uses the returned job ID and the same immutable file snapshot. bzip2 seek may decompress from the beginning.
