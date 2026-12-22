# Identity resolution

Migration 3 adds canonical entities, external identifiers, entity relationships and deduplication candidates. Candidate generation is evidence-backed and does not automatically merge entities. The helper rejects self-pairs and confidence values outside [0,1]. A reviewer workflow and source-specific candidate generation policies are future work.