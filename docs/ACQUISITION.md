# Acquisition pipeline

Discovery and acquisition are separate operations. Source availability, repository license and historical age do not establish permission to acquire or redistribute individual materials.

## Commands

```sh
# Metadata discovery only.
python -m preinternet.cli discover-rfcs --cutoff-year 1996 --output data/manifests/rfcs.jsonl

# Review each record and attach an evidence-backed rights_decision object before acquisition.
# Network acquisition also requires an explicit host allowlist and --yes.
python -m preinternet.cli acquire reviewed-records.jsonl --host www.rfc-editor.org --yes

# Verify the stored artifact.
python -m preinternet.cli verify data/manifests/acquired.jsonl
```

## Safety and integrity

- HTTPS only; source hosts must be explicitly allowlisted.
- DNS results are checked for public IP addresses and redirects are revalidated against the allowlist.
- Network downloads require --yes.
- Acquisition requires rights_status to be approved, public_domain_verified or license_verified, plus a matching rights_decision object containing evidence and reviewer.
- The legacy --allow-unknown-rights override is disabled, including direct calls to the old function argument.
- Restricted and prohibited records cannot be acquired. A prohibited/restricted decision cannot be superseded by an approval.
- Responses are bounded by max-bytes, streamed to a temporary file, SHA-256 hashed and atomically moved into content-addressed storage.
- The tool does not bypass authentication, paywalls or access controls, unpack archives, execute downloaded software or invoke OCR.

## Rights evidence

The source-specific terms and the rights applicable to the exact item/file must be reviewed. A license URL is a source claim, not approval. Decisions are append-only and preserve reviewer, evidence and decision time. See RIGHTS_AND_LICENSING.md.

## Source adapters

RFC Editor and Internet Archive discovery are metadata-only and do not download RFC text or archived files. Usenet and Gopher parsers operate on operator-supplied local files. Common Crawl, Wikidata, CERN and SLAC remain planned inventory targets until their exact interfaces and access conditions are verified.
