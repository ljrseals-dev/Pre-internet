# Common Crawl and Wikidata adapter feasibility

## Common Crawl — feasible, not yet implemented

The official CDXJ index documents a queryable index at index.commoncrawl.org and a monthly collection index. The CDXJ rows expose capture URL, timestamp, MIME/status, digest, WARC filename, offset and length. The official documentation describes the index format and access to WARC ranges. The index service warns users not to overload it; its FAQ says 503 responses indicate excess request rate and recommends sleeping between calls and avoiding concurrent threads from one IP.

Implementation design:
- Registry discovery from the official collection list.
- A crawl identifier plus CDXJ query as stable query identity.
- Page count and page number as checkpoint fields, only if the current API contract is validated against the selected collection.
- Persist raw CDXJ JSON and WARC locator metadata; do not fetch WARC payloads in discovery.
- Apply strict per-host request delay and 503 backoff.
- Rights review remains per captured target URL; Common Crawl service terms do not grant copyright in crawled third-party content.

The official CDXJ overview and current index server are linked below. Pagination parameter semantics need a live contract test before the adapter is marked implemented.

## Wikidata — feasible with a different bulk strategy

Wikidata provides a public SPARQL query service and a Wikibase REST API. Official data-access guidance says the query service is best for narrowly scoped queries and is not suitable for retrieving a substantial percentage of the full dataset; database dumps are the appropriate bulk path. The query-service backend migration is underway: v1 and v2 endpoints are available during the transition through June 2027, with possible v1 degradation beginning February 2027.

Structured data in the main, Property, Lexeme and EntitySchema namespaces is released under CC0. Text in other namespaces is CC BY-SA 4.0, and media items have their own licenses. Therefore rights normalization must be namespace- and media-aware rather than applying CC0 to every Wikidata-associated resource.

Implementation design:
- Prefer official dump manifests and resumable compressed-dump ingestion for bulk metadata.
- Reserve WDQS for bounded, narrowly scoped query jobs with explicit timeout and polite request pacing.
- Keep dump snapshot identity, revision/modified metadata and entity QIDs in provenance.
- Record the data namespace and license basis separately from linked media.
- Avoid designing around the legacy WDQS v1 endpoint while the v2 migration is active.

## Official references

- Common Crawl CDXJ index: https://www.commoncrawl.org/cdxj-index
- Common Crawl index server: https://index.commoncrawl.org/
- Common Crawl FAQ and rate-limit guidance: https://www.commoncrawl.org/faq
- Common Crawl terms: https://www.commoncrawl.org/terms-of-use
- Wikidata data access: https://www.wikidata.org/wiki/Wikidata:Data_access
- Wikidata licensing: https://www.wikidata.org/wiki/Wikidata:Licensing
- Wikidata Query Service migration: https://www.wikidata.org/wiki/Wikidata:SPARQL_query_service/WDQS_backend_update/Migrate

No Common Crawl or Wikidata adapter is claimed by this increment.
