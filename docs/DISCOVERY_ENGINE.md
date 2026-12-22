# Discovery engine

Network execution is opt-in: callers must set dry_run=False and network_authorized=True. Jobs are bounded by record limit and runtime. Adapter exceptions are retried with capped exponential delay and isolated to that job.

A page's normalized records, checkpoint and checkpoint-history event commit in one SQLite transaction. Validation or persistence failure rolls back the transaction and leaves the prior checkpoint authoritative. Replaying a page is safe because source identity is unique on (source_id, source_record_id).

The current implementation supports page checkpoints and RFC offset replay. Cursor, time-window, ETag and Last-Modified strategies remain planned. Comprehensive per-source quota discovery is not yet implemented.
