# Early Internet & Pre-Web Historical Layer

**WORLD-WIDE WEB & SOCIAL KNOWLEDGE CATALOG — Historical Extension**

This package documents the sources, metadata, and archive links for material that predates (or sits at the very beginning of) the public World Wide Web. It is a companion historical layer to catalogs covering Common Crawl, Internet Archive captures and modern social corpora.

> There is no complete public dump of “the internet before it became public.” What survives is a patchwork of technical documents, early discussion archives, reconstructed first websites, and partial Gopher/Usenet captures.

## Scope

| Era | Approximate years | Coverage |
|-----|-------------------|----------|
| ARPANET / early packet networking | 1969 – early 1980s | RFCs, directories, technical notes, maps |
| Pre-Web discussion & information systems | 1980 – 1993 | Usenet, Gopher, early FTP archives |
| Birth of the World Wide Web | 1989 – 1994 | CERN first site, SLAC first US server, early announcements |
| Transition to public Web | 1993 – 1996 | Public Web transition and early public servers |

Modern web-scale crawls (Common Crawl, Wayback from ~1996) are out of scope here; they belong in the primary catalog.

## Priority Sources

| Priority | Source | Why it matters |
|----------|--------|----------------|
| 1 | RFC Series (1969–) | Continuous technical design record of the Internet |
| 2 | Early Usenet archives (esp. UTZOO 1981–1991) | Pre-Web conversational corpus |
| 3 | CERN first website reconstructions | Origin of the World Wide Web |
| 4 | SLAC / SPIRES early Web (1991–) | First Web server outside Europe |
| 5 | ARPANET directories & technical documents | Host lists, topology, operational context |
| 6 | Gopher archives | Pre-Web distributed information system |
| 7 | Early Web announcements & mailing lists | www-talk, alt.hypertext, etc. |

## Quick Start

- Read [docs/source-inventory.md](docs/source-inventory.md) for annotated sources.
- Use [schemas/early_internet_metadata.json](schemas/early_internet_metadata.json) for record structure.
- See [examples/sample_records.jsonl](examples/sample_records.jsonl) for examples (the Usenet row is explicitly a placeholder).
- Source inventories are in `sources/`.
- Read [docs/ACQUISITION.md](docs/ACQUISITION.md) for the acquisition CLI and safety model.
- Read [docs/HISTORICAL_ADAPTERS.md](docs/HISTORICAL_ADAPTERS.md) for Internet Archive discovery, scanned-file catalogs, Usenet mbox normalization and Gopher menu parsing.

Install locally with Python 3.10+:

```sh
python -m pip install -e .
python -m preinternet.cli --help
```

Discover historical RFC metadata (metadata only; no RFC text is downloaded):

```sh
python -m preinternet.cli discover-rfcs --cutoff-year 1996 --output data/manifests/rfcs.jsonl

# Search Internet Archive metadata for an operator-selected historical collection
python -m preinternet.cli discover-ia --query 'identifier:utzoo*' --rows 100
```

After reviewing rights for each source, create an approved manifest and acquire from an explicitly allowlisted HTTPS host:

```sh
python -m preinternet.cli acquire approved-rfcs.jsonl --host www.rfc-editor.org --yes
python -m preinternet.cli verify data/manifests/acquired.jsonl
```

## Architecture and Guardrails

The pipeline separates source discovery, metadata, rights review, acquisition, integrity verification and downstream processing. Acquisition is opt-in, host-allowlisted, HTTPS-only and size-bounded. Artifacts are stored by SHA-256 digest; manifests record acquisition provenance. Unknown rights are blocked unless the operator explicitly opts in. Restricted and blocked material is never acquired.

The RFC adapter is implemented first. Usenet, Gopher, CERN/SLAC and ARPANET remain source inventories until stable endpoints, collection terms and rights have been verified. The tool does not spider websites, bypass authentication, unpack archives or run OCR. OCR remains an optional external stage.

This layer can feed downstream corpus systems, but it does not depend on or conflate the classical five senses with any separate five-senses software framework.

## License

The repository's own code and documentation are MIT licensed; individual source materials retain their own licenses and rights status. The repository license does not grant rights to third-party archive contents.
