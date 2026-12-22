# Security model

Remote Common Crawl and Wikidata calls use the existing HTTPS allowlisted request helper, including public-IP checks and redirect validation. Responses are bounded (8 MiB CDXJ page, 4 MiB Wikidata search response). Common Crawl page size is capped and paced. Wikidata search page size is capped at 50. Local imports stream rather than load entire input files; malformed rows are quarantined. Discovered software is never executed and archives are not extracted.

Remaining work includes broader hostile-input tests, compression-bomb testing, database resource quotas, and live service contract tests. The local dump reader only parses JSONL entity rows; it does not extract archive members.