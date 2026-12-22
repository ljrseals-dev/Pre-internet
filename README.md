# Early Internet & Pre-Web Historical Layer

**WORLD-WIDE WEB & SOCIAL KNOWLEDGE CATALOG — Historical Extension**

This package documents the sources, metadata, and archive links for material that predates (or sits at the very beginning of) the public World Wide Web. It is a companion historical layer to catalogs covering Common Crawl, Internet Archive captures and modern social corpora.

> There is no complete public dump of “the internet before it became public.” What survives is a patchwork of technical documents, early discussion archives, reconstructed first websites, and partial Gopher/Usenet captures.

## Scope

| Era | Approximate years | Coverage |
|-----|-------------------|----------|
| ARPANET / early packet networking | 1960–1979 | Packet switching, ARPA/NPL research, IMPs, RFCs and early directories |
| ARPANET expansion | 1970–1979 | NCP, email, FTP, early network communities and distributed computing |
| Network communities | 1980–1989 | TCP/IP, Usenet, BITNET, UUCP, DNS, mailing lists and BBS systems |
| Birth and public emergence of the Web | 1989–1996 | CERN, SLAC/SPIRES, Gopher, Mosaic, HTTP, HTML and early public servers |

The surviving record is incomplete. Dates, captures, and rights claims must retain their evidence and precision.

## Priority Sources

| Source | Discovery purpose |
|---|---|
| RFC Editor | RFC metadata and original technical documents |
| Internet Archive | Historical web captures, books, software and media |
| Common Crawl | Large-scale web crawl indexes and metadata |
| Wikidata | Historical entity and relationship metadata |
| HathiTrust / Library of Congress / Europeana | Bibliographic and cultural heritage discovery |
| CERN / SLAC / university archives | Early Web and research network materials |
| Usenet / Gopher / FTP archives | Pre-Web communication and distributed information |
| HTTP Archive / GDELT / Hugging Face | Contextual datasets and metadata where permitted |

A source appearing in this inventory does not prove API access, completeness, or reuse rights.

## Quick Start

Install locally with Python 3.10+:

    python -m pip install -e .
    python -m preinternet.cli --help

Discover RFC metadata and Internet Archive records:

    python -m preinternet.cli discover-rfcs --cutoff-year 1996 --output data/manifests/rfcs.jsonl
    python -m preinternet.cli discover-ia --query 'identifier:utzoo*' --rows 100

Import and search metadata locally:

    python -m preinternet.cli catalog import data/manifests/rfcs.jsonl
    python -m preinternet.cli catalog search 'Host Software' --source rfc-editor
    python -m preinternet.cli catalog export data/manifests/catalog-export.jsonl

Acquisition remains a separate, explicitly confirmed operation. Unknown rights are not automatically approved; review the acquisition documentation and source terms before any download.

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/ACQUISITION.md](docs/ACQUISITION.md), and [docs/HISTORICAL_ADAPTERS.md](docs/HISTORICAL_ADAPTERS.md).

Implemented today: RFC metadata discovery, Internet Archive metadata and scan-file discovery, local mbox and Gopher menu parsing, rights-aware HTTPS acquisition, SHA-256 object storage, and a local SQLite source-record catalog with optional FTS5 metadata search.

Partially implemented or planned: common source-adapter contract, resumable API synchronization, verified rights evidence ledger, WARC capture ingestion, FTP indexes, global entity resolution, comprehensive quotas, OCR job orchestration, and large-scale performance validation. The SQLite catalog has not been benchmarked at billion-record scale.

The catalog stores source records independently. It does not claim that metadata means a source file has been downloaded or that two records from different archives are the same edition.

## OCR and downstream corpora

The separate [OCR repository](https://github.com/ljrseals-dev/OCR) exposes a command-line pipeline that writes document Markdown, structured JSON, and a quality report. This repository does not vendor or modify OCR. A verified, versioned invocation and output-validation contract is still required before OCR jobs are marked implemented.

Exports can later feed 5-Senses-Training and other research collections. The classical five senses used to organize historical books are distinct from the separate 5-Senses intelligence framework.

## License

The repository's own code and documentation are MIT licensed. Individual third-party documents, scans, photographs, websites, software, and datasets retain their own rights and terms.


## Unified source discovery (PRE-INTERNET-REBUILD-02)

A shared adapter contract and resumable discovery runner are now available for RFC Editor and Internet Archive metadata. The machine-readable registry is packaged at `preinternet/source_registry.json`; registry entries distinguish implemented/partial/planned/blocked states.

```sh
python -m preinternet.cli sources list
python -m preinternet.cli catalog migrate
python -m preinternet.cli discover run rfc-editor --limit 500
python -m preinternet.cli discover run rfc-editor --limit 500 --execute
python -m preinternet.cli discover run internet-archive --query 'identifier:utzoo*' --limit 100 --execute
```

Discovery is dry-run by default. Network access requires the explicit `--execute` flag. The runner persists each page and its checkpoint in one transaction, retains source provenance, and resumes from the last committed checkpoint. Discovery never downloads archive files.

See [the adapter contract](docs/ADAPTER_CONTRACT.md), [discovery operations](docs/DISCOVERY_ENGINE.md), [metadata schema](docs/METADATA_SCHEMA.md), [rights policy](docs/RIGHTS_AND_LICENSING.md), and [operations](docs/OPERATIONS.md).

Common Crawl and Wikidata are registered as planned feasibility targets, not implemented adapters. This increment does not claim billion-record scalability or full cursor/ETag/time-window synchronization.


## PRE-INTERNET-REBUILD-03: global catalog and source expansion

The global registry now includes 50 source targets. Common Crawl CDXJ discovery is available through the common adapter runner; Wikidata has bounded entity search plus a local streaming JSON/gzip/bzip2 dump reader. Both remain partial pending live source contract and integration acceptance.

Migration 3 adds canonical entities and identifiers, website capture records, downloadable resources, deduplication candidates, streaming import job history and rejected-record quarantine.

Examples:

```sh
# List current Common Crawl collection IDs (network requires explicit authorization).\npreinternet sources collections --execute\n\n# Common Crawl capture metadata only; use a real crawl ID and URL pattern.
preinternet discover run common-crawl --crawl-id CC-MAIN-2025-43 --url-pattern 'example.org/*' --limit 100 --execute

# Bounded Wikidata entity search.
preinternet discover run wikidata --query 'ARPANET' --limit 100 --execute

# Streaming JSONL / CSV metadata import.
preinternet import jsonl records.jsonl
preinternet import csv records.csv

# Local Wikidata entity dump (dry-run unless --execute).
preinternet import wikidata-dump entities.json.bz2 --limit 10000 --execute

# Resource catalog and exports.
preinternet resources index resource-manifest.jsonl
preinternet resources list --format pdf
preinternet export csv catalog.csv
preinternet report coverage
```

All remote discovery remains dry-run unless explicitly authorized with `--execute`. Common Crawl discovery catalogs WARC locators only; it never fetches WARC payloads. See the PRE-INTERNET-REBUILD-03 docs for implementation limits.
