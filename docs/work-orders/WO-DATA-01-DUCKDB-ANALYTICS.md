# WO-DATA-01 — DuckDB Optional Offline Analytics

**Target:** Pre-internet  
**Upstream:** https://github.com/duckdb/duckdb  
**Disposition:** optional analytical query engine; not the metadata system of record.

## Audit findings

- Pre-internet is a metadata-first historical source catalog with JSON/YAML inventories and schema examples. Individual source records retain their own rights and provenance; the repository's MIT license does not grant rights to source materials.
- The project README describes SQLite-compatible registry concepts but does not establish that DuckDB is already a runtime dependency.
- DuckDB states the core project and its components are MIT-licensed. Extensions and external datasets must still be checked separately.

## Work

- Pin DuckDB release/commit and binary/source SHA-256.
- Prototype read-only analytics over exported Parquet/CSV/JSONL snapshots; retain SQLite/JSONL or current catalog source as canonical record store.
- Define schema mapping for source IDs, first_seen/crawl dates, provenance, rights states and content availability.
- Do not auto-ingest source content or change acquisition policy.
- Test reproducible queries, null/unknown rights states, duplicate records, malformed rows, large files and memory limits.
- Verify core DuckDB offline use without MotherDuck or remote extension loading; disable autoload/autoinstall and network extension fetches.
- Pin/allowlist any extension separately and review its license and network behavior.
- Benchmark query time, memory and storage against existing pipeline.

## Acceptance

- [ ] MIT license verified at pinned commit; extensions reviewed separately.
- [ ] Offline-only query test passes with network disabled.
- [ ] Rights and provenance fields preserved without normalization loss.
- [ ] Canonical source records remain unchanged.
- [ ] Query outputs reproducible; memory limits measured.
- [ ] No new acquisition or content download path.
- [ ] SBOM, hashes, test output and benchmark artifacts retained.

## Sources

- DuckDB licensing FAQ: https://duckdb.org/faq
- DuckDB governance/licensing update (2026-08-26): https://duckdb.org/2026/08/26/ducklabs-to-join-aws
- Pre-internet README and LICENSE inspected in current main.

**Not run:** no DuckDB binary, extension or corpus benchmark was executed in the audit.
