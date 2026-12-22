# Provenance model

Each source record remains keyed by source ID and source record ID. Discovery adds job ID, observation timestamp, source API version, normalization version and the checkpoint used to request the page to its provenance object. Original source fields are retained.

Cross-source title similarity is not identity. Candidate relationship tables do not automatically merge entities. Rights decision records retain evidence JSON, reviewer, timestamp and optional superseded-decision pointer. No automated approval is inferred from source license claims.
