# Acquisition pipeline

The pipeline separates source discovery, rights review, acquisition and downstream
processing. It does not assume that the repository's MIT license applies to
third-party historical material.

## Commands

Run from the repository root:

```sh
# Discover RFC metadata from the official RFC Editor XML index (no document download).
python -m preinternet.cli discover-rfcs --cutoff-year 1996 --output data/manifests/rfcs.jsonl

# Inspect the generated manifest and confirm each record's rights before acquisition.
# RFC records are intentionally created with rights_status=unknown.
# After verifying the current rights policy, update only approved records to
# public_domain or permissive in a reviewed copy of the manifest.

# Network acquisition requires both an explicit host allowlist and --yes.
python -m preinternet.cli acquire approved-rfcs.jsonl \
  --host www.rfc-editor.org --yes --output data/manifests/acquired.jsonl

# Verify every downloaded artifact's size and SHA-256 digest.
python -m preinternet.cli verify data/manifests/acquired.jsonl

# Summarize a manifest.
python -m preinternet.cli report data/manifests/acquired.jsonl
```

## Safety and integrity

- HTTPS only; source hosts must be explicitly allowlisted.
- DNS results are checked to reject non-public IP addresses; redirects are
  revalidated against the same allowlist.
- Network downloads require `--yes`; unknown rights require a separate
  `--allow-unknown-rights` opt-in. Restricted and blocked material is never
  acquired by this downloader.
- Each response is bounded by `--max-bytes` (20 MiB default), streamed to a
  temporary file, SHA-256 hashed, then atomically moved into a content-addressed
  object store.
- The JSONL acquisition manifest records the original URL, UTC acquisition
  time, byte count, checksum, tool identity and response content type.
- The verifier re-hashes stored artifacts and checks the recorded byte count.
- The tool does not spider websites, bypass authentication, evade rate limits,
  unpack archives, or invoke OCR.

## RFC source adapter

`discover-rfcs` reads the RFC Editor XML index and emits one metadata record
per RFC through the selected cutoff year. It is metadata discovery only; it
does not imply a license determination or trigger document downloads. The
current RFC Editor rights statement must be reviewed before changing an RFC
record from `unknown` to an approved rights status.

## Other historical collections

Usenet, Gopher, CERN/SLAC, and ARPANET entries remain catalogued in
`sources/*.yaml`. They are not automatically bulk-downloaded: archive formats,
collection-level rights, access terms and provenance differ. Add a dedicated
adapter only after its source endpoint, terms and stable identifiers have been
verified. OCR should remain an optional external stage, with its tool/version,
input checksum and output checksum recorded separately.
