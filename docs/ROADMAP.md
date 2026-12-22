# Roadmap

## Implemented in this increment
- Shared adapter contract and RFC Editor / Internet Archive adapters.
- Machine-readable source registry with conservative status classification.
- Additive SQLite migration, job history, checkpoint history and precision-aware dates.
- Bounded, dry-run-default discovery runner with explicit network authorization.
- Transactional record and checkpoint persistence; idempotent source-record keys.
- Append-only rights evidence decisions and disabled unknown-rights acquisition override.

## Partial
- RFC pagination slices a fetched XML index; it is resumable but repeats the index fetch.
- Internet Archive uses page pagination; total-count and snapshot consistency handling need improvement.
- Rights evidence storage exists, but reviewer workflows and CLI decision creation are not complete.
- Security checks validate HTTPS, DNS public addresses and redirect hosts for current adapters; DNS pinning/rebinding resistance and exhaustive adversarial tests remain incomplete.

## Planned
- Common Crawl and Wikidata after official endpoint, pagination, quota and terms verification.
- Cursor/time-based incremental sync, ETag and Last-Modified support.
- Full canonical entity/document/website/capture/media/software/person/institution schema.
- Complete date-range and approximate-date extraction from source-specific records.
- CSV exports, 100k benchmarks, memory profiling, concurrent-writer validation and distributed storage evaluation.
- Adapter health and source-specific rate-limit policies.


## PRE-INTERNET-REBUILD-03 status

- **Implemented:** Common Crawl CDXJ bounded metadata adapter; website capture persistence; downloadable-resource schema; canonical entity and identifier tables; deduplication candidate storage; JSONL/CSV streaming imports with quarantine; CSV export; filtered catalog search; local Wikidata dump streaming reader.
- **Partial:** Wikidata bounded entity search and dump import; Common Crawl live pagination/rate behavior; resource manifest population; canonical entity resolution.
- **Planned:** automated dump manifest/checksum verification, remote dump acquisition, robust resume indexing for bzip2, broader source adapters, full FTS ranking, PostgreSQL/OpenSearch backend, benchmark suite, OCR connector, reviewer workflow and high-volume ingestion.
- **Not claimed:** billion-record scalability, automatic entity merging, content acquisition from discovery, or complete source coverage.
