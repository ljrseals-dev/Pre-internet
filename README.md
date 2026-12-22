# Early Internet & Pre-Web Historical Layer

**WORLD-WIDE WEB & SOCIAL KNOWLEDGE CATALOG — Historical Extension**

This package documents the sources, metadata, and archive links for material that predates (or sits at the very beginning of) the public World Wide Web.  
It is intended as a companion layer to the main catalog that begins with Common Crawl, Internet Archive (mid-1990s+), and modern social corpora.

> **Reality check**  
> There is no complete public dump of “the internet before it became public.”  
> What survives is a patchwork of technical documents, early discussion archives, reconstructed first websites, and partial Gopher/Usenet captures.  
> This layer collects the highest-value publicly available pieces with concrete links and metadata fields.

---

## Scope

| Era | Approximate years | Coverage in this layer |
|-----|-------------------|------------------------|
| ARPANET / early packet networking | 1969 – early 1980s | RFCs, directories, technical notes, maps |
| Pre-Web discussion & information systems | 1980 – 1993 | Usenet, Gopher, early FTP archives |
| Birth of the World Wide Web | 1989 – 1994 | CERN first site, SLAC first US server, early announcements |
| Transition to public Web | 1993 – 1996 | Public-domain release, early public servers |

Modern web-scale crawls (Common Crawl, Wayback from ~1996) are **out of scope** here; they belong in the primary catalog.

---

## Priority Sources in This Layer

| Priority | Source | Why it matters |
|----------|--------|----------------|
| 1 | RFC Series (1969–) | Continuous technical design record of the Internet |
| 2 | Early Usenet archives (esp. UTZOO 1981–1991) | Largest surviving pre-Web conversational corpus |
| 3 | CERN first website reconstructions | Origin of the World Wide Web |
| 4 | SLAC / SPIRES early Web (1991–) | First Web server outside Europe |
| 5 | ARPANET directories & technical documents | Host lists, topology, operational context |
| 6 | Gopher archives | Dominant pre-Web distributed information system |
| 7 | Early Web announcements & mailing lists | www-talk, alt.hypertext, etc. |

---

## Quick Start

1. Read `docs/source-inventory.md` for the full annotated link list.
2. Use `schemas/early_internet_metadata.json` for record structure.
3. See `examples/sample_records.jsonl` for concrete examples.
4. `sources/` contains YAML inventories that can be ingested by a catalog pipeline.

---

## Relationship to Main Catalog

This layer feeds the same four registries (Website, Social, Media, Provenance) but with different source adapters and earlier `first_seen` / `crawl_date` values.  
Rights status is generally more permissive for RFCs and many academic archives, but still requires per-collection review.

---

## License

MIT License — see `LICENSE`.  
Individual source materials retain their original licenses / public-domain status.
