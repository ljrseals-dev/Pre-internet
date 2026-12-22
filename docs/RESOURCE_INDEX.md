# Downloadable resource index

Migration 3 creates `downloadable_resources`. It records source identity, parent entity, URL, format, MIME type, size, compression, checksum and algorithm, language, availability, acquisition state, rights state/evidence, discovery time and provenance. The index is metadata-only; resource URLs do not grant download or redistribution permission.

Use `preinternet resources index manifest.jsonl` to import a resource manifest. Each line must contain `source_id`, `source_record_id`, `original_url` and object-valued `provenance`. Use `preinternet resources list --format pdf` and `preinternet resources inspect RESOURCE_ID` to inspect it. Unknown rights remain blocked by acquisition policy.