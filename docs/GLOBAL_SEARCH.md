# Global metadata search

The CLI catalog search supports source, rights, platform, resource format and publication-date bounds. It uses SQLite FTS5 when the virtual table is available, with parameterized LIKE fallback for unavailable or unsupported FTS queries. Exact identifiers remain searchable through source-record IDs. Search is paginated and bounded to 10,000 results per request.

A unified ranked cross-entity search, external search backend and distributed indexing are not implemented.