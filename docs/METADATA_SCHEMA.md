# Normalized metadata schema

The legacy source-record JSONL envelope remains accepted: id, source_repository, url and provenance.source_url. The original JSON object is retained in payload_json.

Migration 2 adds precision-aware date rows keyed by source ID, source record ID and date kind. Supported precision values include timestamp, day, month, year, approximate and unknown. The source's original date string is retained separately; year-only and month-only values are not promoted to exact timestamps.

Source records remain independent from canonical entities. Entity links are candidate relationships and never merge source records. Document, website, capture, media, software, person and institution typing can be represented as canonical entity types; dedicated domain-specific tables remain future work.

Rights values are unknown, metadata_only, review_required, approved, restricted, prohibited, public_domain_verified and license_verified. Legacy source payloads are preserved even when they contain older values; those values do not authorize acquisition.


## Migration 3

Migration 3 adds `entities`, `entity_identifiers`, `entity_relationships`, `website_captures`, `downloadable_resources`, `dedup_candidates`, `ingestion_jobs` and `quarantined_records`. Source records remain source-specific. Common Crawl captures and Wikidata canonical entities are linked without merging unrelated archive records. Resource rights default to unknown.
