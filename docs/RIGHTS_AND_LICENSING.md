# Rights and licensing

Discovery is metadata-only. Unknown rights are blocked from acquisition. The legacy --allow-unknown-rights override is disabled, including direct API use of the old function argument. Acquisition accepts only approved, public_domain_verified or license_verified records. Restricted and prohibited states are never accepted.

A rights decision is an append-only event with source identity, status, evidence object, reviewer, timestamp and optional superseded-decision reference. Source license URLs and repository-level licenses are claims/evidence, not automatic approvals. A source's terms may change; historical decisions remain recorded.

The decision ledger is auditable through the DiscoveryStore API and read-only CLI inspection. The current stage does not provide an interactive rights-review UI or automatic legal determination.
