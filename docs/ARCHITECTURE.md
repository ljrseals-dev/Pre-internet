# Pre-internet architecture

## Implemented foundation (rebuild milestone)

The pipeline keeps source records distinct from canonical historical entities. Two
archives may describe the same document; each source record retains its own source
identifier, original URL, rights claims, and provenance. Entity resolution is a
separate future relationship layer and must never erase source histories.

### Current data flow

1. Existing RFC Editor, Internet Archive, local Usenet mbox, and local Gopher
   functions discover or parse metadata.
2. Source records are exchanged as JSONL. Discovery does not imply acquisition.
3. The SQLite catalog validates a minimum identity/provenance envelope and
   streams records into indexed source-record storage.
4. FTS5 indexes title and description when supported. A LIKE fallback is used
   on SQLite builds without FTS5.
5. JSONL export streams rows and preserves original record payloads.
6. Per-source checkpoint storage is available as a primitive; current adapters
   do not yet use a shared resumable synchronization contract.

## Storage boundaries

- SQLite stores metadata, not archival payloads.
- JSONL is the streaming interchange format.
- Downloaded files remain separate content-addressed objects.
- FTS5 covers metadata title/description, not OCR full text.
- PostgreSQL, distributed sharding, canonical entities, WARC capture tables,
  rights evidence events, and OCR job tables are not implemented.

## Scale and integrity

Imports and exports stream line-by-line and cursor-by-cursor. Indexes support
source, platform, publication-date, and rights filters. This implementation has
not been benchmarked at billion-record scale. Each source_id/source_record_id
is retained independently; re-import updates that source record without erasing
another archive's version.

## Adapter and rights boundaries

The current adapters remain function-based and do not yet implement a common
pagination/checkpoint/retry contract. Checkpoint storage alone does not prove
adapter resume behavior. Rights remain unknown unless reviewed. The legacy
acquisition module's public_domain and permissive values are compatibility
states and require migration to verified rights states before broad acquisition.

## Status

- Implemented: SQLite source-record catalog, optional FTS5, faceted filters,
  JSONL import/export, source checkpoint storage.
- Partial: minimum record validation, FTS5 fallback, compatibility with the
  current source-record shape.
- Planned: formal v2 JSON Schema, shared adapter protocol, pagination/retry
  orchestration, rights evidence ledger, WARC, entity resolution, OCR jobs.
- Not tested: billion-record scale, concurrent multi-writer ingestion, distributed
  database behavior.


## PRE-INTERNET-REBUILD-02: shared discovery layer

The adapter contract is implemented in `preinternet/adapters.py`; the bounded runner and additive SQLite migration are in `preinternet/discovery.py`. RFC Editor and Internet Archive use the shared contract. Their source records remain distinct. A page's rows, active checkpoint and checkpoint-history event commit atomically. A failed page cannot advance the checkpoint.

The registry is machine-readable. RFC Editor and Internet Archive are partial; Common Crawl and Wikidata remain planned. The RFC adapter currently refetches the full XML index before slicing offset pages. Internet Archive pagination uses page numbers and short-page termination; exact total-count/snapshot consistency is not yet tracked.

The rights decision ledger is append-only and evidence-backed. Unknown rights acquisition bypasses are disabled. The downloader requires a matching decision object with reviewer and evidence; restricted/prohibited decisions cannot be superseded by an approval. The new migration is additive; legacy source records and their original payloads are retained.


## PRE-INTERNET-REBUILD-03: global metadata layer

The common adapter registry now includes Common Crawl CDXJ and Wikidata entity search. Common Crawl captures persist to the separate `website_captures` table, retaining crawl ID, URL, timestamp, digest and WARC locator. Wikidata records persist as canonical `wikidata_item` entities with QID identifier mappings. A local JSONL/bzip2 dump reader supports bounded streaming with uncompressed-offset checkpoints.

Schema migration 3 adds canonical entities, external identifiers, entity relationships, website captures, downloadable resources, deduplication candidates, ingestion jobs and rejected-record quarantine. JSONL and CSV imports are line-streamed. Search adds source, rights, platform, date and resource-format predicates. Search ranking/FTS unification and a distributed backend are not included.

Common Crawl and Wikidata remain partial acceptance states until live pagination, source restrictions, dump snapshot checksums and source-specific rights mapping are validated. No remote dump downloader, archive payload downloader, OCR executor or billion-record scalability claim is introduced.
