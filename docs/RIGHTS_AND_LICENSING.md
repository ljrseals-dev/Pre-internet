# Rights and licensing

Discovery is metadata-only. Unknown rights are blocked from acquisition. The legacy --allow-unknown-rights override is disabled, including direct API use of the old function argument. Acquisition accepts only approved, public_domain_verified or license_verified records. Restricted and prohibited states are never accepted.

A rights decision is an append-only event with source identity, status, evidence object, reviewer, timestamp and optional superseded-decision reference. Source license URLs and repository-level licenses are claims/evidence, not automatic approvals. A source's terms may change; historical decisions remain recorded.

The decision ledger is auditable through the DiscoveryStore API and read-only CLI inspection. The current stage does not provide an interactive rights-review UI or automatic legal determination.


Resource discovery records availability and source statements separately from acquisition permission. Common Crawl captures default to unknown rights. Wikidata search and dump metadata use `metadata_only`; this is not a grant to acquire linked media. Namespace-specific Wikidata text licensing and individual media licenses require separate review. All resource manifest entries default to unknown rights unless supported by a reviewed evidence-backed decision.
