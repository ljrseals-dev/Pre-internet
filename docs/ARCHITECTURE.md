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
