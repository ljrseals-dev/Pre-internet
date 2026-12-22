# Schema migrations

Migration 2 is additive. It preserves the existing source_records and source_checkpoints tables and creates schema version history, canonical-entity placeholders, source/entity candidate relationships, precision-preserving dates, rights decision history, discovery jobs, active checkpoints and checkpoint history.

The migration is idempotent and recorded in schema_migrations. It does not drop legacy tables. A database backup is recommended before upgrading. Automated down-migration is intentionally omitted because deleting audit history is destructive; recovery is restore-from-backup.
