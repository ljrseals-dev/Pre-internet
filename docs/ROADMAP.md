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
