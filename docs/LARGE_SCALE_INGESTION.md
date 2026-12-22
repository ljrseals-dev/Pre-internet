# Large-scale ingestion

Migration 3 adds ingestion job manifests and rejected-record quarantine. `preinternet import jsonl FILE` and `preinternet import csv FILE` stream input one record at a time, calculate an input SHA-256, persist accepted rows and quarantine invalid rows. CSV expects columns compatible with source records; a JSON-encoded `provenance` column is required.

`preinternet import wikidata-dump FILE --execute` streams local Wikidata JSON-array JSON, gzip or bzip2 dumps in bounded batches. The command is dry-run unless `--execute` is supplied. A job ID can be supplied to resume the same immutable local dump snapshot. The gzip/bzip2 resume offset is an uncompressed stream offset and can be expensive to seek.

No 100k/1m benchmark is claimed by this increment. Billion-record scalability is not established.