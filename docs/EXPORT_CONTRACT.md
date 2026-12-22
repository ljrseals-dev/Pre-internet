# Export contract

JSONL exports preserve each source-specific payload. CSV export emits stable columns: `id`, `source_repository`, `title`, `description`, `url`, `platform`, `published_at`, `rights_status` and `provenance`. Object-valued provenance is JSON-encoded in its CSV cell.

Resource manifests are JSONL objects accepted by `preinternet resources index`. OCR and other downstream consumers must use resource identifiers and provenance and must not infer acquisition permission from discovery or availability.