# Source Inventory — Early Internet & Pre-Web

Concrete links, metadata notes, and access methods.  
Last reviewed: 2026-12.

---

## 1. RFC Series (Request for Comments)

**What it is**  
The foundational technical document series of the Internet, beginning with RFC 1 (7 April 1969). Written first on paper and distributed by post, later becoming the primary standards vehicle.

**Primary official archive**  
- https://www.rfc-editor.org/  
- https://www.rfc-editor.org/rfc/ (individual RFCs)  
- https://www.rfc-editor.org/rfc-index.html  
- Search / download tools: https://www.rfc-editor.org/search/rfc_search.php  

**Key early RFCs**  
| RFC | Date | Title / Note |
|-----|------|--------------|
| RFC 1 | 1969-04-07 | Host Software (Steve Crocker) — the first |
| RFC 2 | 1969-04-09 | Response to RFC 1 |
| RFC 675 | 1974 | Specification of Internet Transmission Control Program (early TCP) |
| RFC 791 | 1981 | Internet Protocol (IPv4) |
| RFC 793 | 1981 | Transmission Control Protocol |
| RFC 822 | 1982 | Standard for the format of ARPA Internet text messages |
| RFC 1034 / 1035 | 1987 | Domain names |

**Metadata notes**  
- Public domain / freely redistributable (see RFC Editor copyright policy).  
- Stable URLs of the form `https://www.rfc-editor.org/rfc/rfcNNNN.txt` (or `.html`, `.pdf`).  
- Excellent for language-model training on technical English and protocol design history.  
- Also available via many mirrors and the Internet Archive.

**Related historical commentary**  
- RFC 2555 (1999) — “30 Years of RFCs” retrospective.  
- https://www.rfc-editor.org/history.html (Internet Archaeology notes, IENs, etc.)

---

## 2. Early Usenet Archives

**What it is**  
Distributed discussion system that began in 1980. The largest surviving pre-Web conversational corpus.

### UTZOO NetNews Archive (core early collection)
- Coverage: approximately February 1981 – June 1991  
- Originally 141 magnetic tapes preserved by Henry Spencer (University of Toronto)  
- Contains millions of early posts (A-news and B-news eras)

**Access points (as of late 2026)**  
- Historical discussion and mirrors frequently referenced via Internet Archive and third-party sites.  
- Search for “UTZOO NetNews Archive” or “Henry Spencer Usenet archive”.  
- Later expanded projects (e.g. UsenetArchives-style efforts) have incorporated the early material into much larger searchable collections (hundreds of millions to >1 billion posts spanning 1980–2020s).

**Modern large-scale Usenet efforts**  
- Projects that have ingested UTZOO + later spools and mbox collections into searchable databases.  
- Example scale reported in public write-ups: ~1.22 billion posts from ~94 million authors across >145,000 newsgroups (coverage varies by project).

**Metadata fields of interest**  
- Newsgroup name  
- Message-ID  
- From / Author  
- Date  
- Subject  
- References / In-Reply-To (threading)  
- Body text  
- Path / NNTP headers when preserved

**Rights note**  
Usenet posts were generally posted with the expectation of wide distribution, but modern re-use (especially commercial training) still benefits from careful provenance tracking and, where possible, respect for any later-expressed wishes of authors.

---

## 3. CERN — Birth of the World Wide Web

**Key facts**  
- March 1989: Tim Berners-Lee first proposal.  
- November 1990: Reformulated proposal with Robert Cailliau.  
- Christmas 1990: First browser/editor and server running on a NeXT machine at CERN.  
- info.cern.ch = world’s first website and Web server.  
- First page: `http://info.cern.ch/hypertext/WWW/TheProject.html`  
- 30 April 1993: CERN puts the Web software into the public domain (royalty-free).

**Restored first website**  
- https://info.cern.ch/  
- CERN restoration project (2013 onward) put a 1992 version of the first site back online — the earliest complete copy recovered.  
- The absolute 1990 server hard-drive image appears to have been lost.

**Primary historical pages**  
- https://home.cern/science/computing/birth-web  
- https://home.cern/science/computing/birth-web/short-history-web  
- https://web30.web.cern.ch/web-history.html  
- Original project history: http://info.cern.ch/hypertext/WWW/History.html (and archived copies)

**Technical artifacts**  
- Early line-mode browser releases (announced on Usenet alt.hypertext, etc., August 1991 onward).  
- Source code release history tied to the 30 April 1993 public-domain declaration.

**Metadata notes**  
- Platform: `website` (earliest)  
- first_seen / published_at: 1990-12 / 1991  
- rights_status: generally public-domain or permissively released for the core software and early project pages  
- Extremely high historical value; low volume.

---

## 4. SLAC — First Web Server Outside Europe

**Key facts**  
- December 12, 1991: First Web server in North America comes online at SLAC (Stanford Linear Accelerator Center).  
- Served the SPIRES High-Energy Physics preprint database.  
- Announced by Tim Berners-Lee on www-talk / www-interest lists the next day.  
- Full-text SPIRES-HEP service made public June 1993.

**Primary references**  
- SLAC Archives, History & Records Office – Early Web Chronology:  
  https://ahro.slac.stanford.edu/wwwslac-exhibit/early-web-chronology-and-documents-1991-1994  
- Contemporary accounts of Paul Kunz, Louise Addis, Terry Hung, and the “WWW Wizards”.  
- Symmetry Magazine and other physics-community retrospectives.

**Metadata notes**  
- First non-European production Web server.  
- Strong connection to pre-existing SPIRES database → good example of early Web as interface to legacy scientific information systems.  
- Surviving pages and documentation are limited but well-documented by SLAC archives.

---

## 5. ARPANET Directories, Maps & Technical Documents

**What survives**  
- Host directories (1970s–1980s) listing machines, users, addresses (early @HOSTNAME format).  
- Network topology maps and diagrams.  
- Technical notes, Interface Message Processor (IMP) documentation, measurement center reports.

**Public collections**  
- DigiBarn Computer Museum – ARPANET Directory materials (1977, 1982, 1985, etc.):  
  https://archive.org/details/digibarn-documents-arpanet-directory-1977-82-85-info  
- Internet Archive ARPANET text collections (materials gathered for *Where Wizards Stay Up Late* and related research).  
- UCLA special collections (Leonard Kleinrock, Lawrence Roberts, Michael Wingfield papers, Network Measurement Center documentation).  
- Various scanned maps and host lists circulating in computer-history communities.

**Metadata notes**  
- High value for understanding scale, naming, and social structure of the early network.  
- Mostly scanned PDFs / images + some transcribed text.  
- Rights: generally historical / research use; check individual collection licenses.

---

## 6. Gopher

**What it is**  
Text-based distributed information system that was popular in the early 1990s before the Web dominated. Hierarchical menus, easy to navigate, no hypertext in the Web sense.

**Archive efforts**  
- 2007 Gopherbot crawl (John Goerzen / complete.org) attempted a comprehensive snapshot of remaining Gopherspace (~40 GB, ~780k documents at the time).  
- Torrents and mirrors have been hosted at various times on ibiblio and Internet Archive.  
- Search for “Gopherbot 2007 archive” or “Gopherspace archive”.

**Metadata notes**  
- Content-type typically text/plain or simple menus.  
- Valuable as a parallel pre-Web information architecture.  
- Coverage is incomplete (many servers disappeared before any archive attempt).

---

## 7. Early Announcements & Mailing Lists

**Key channels**  
- `alt.hypertext` (Usenet) — Tim Berners-Lee announced WWW availability here in August 1991.  
- `www-talk@cernvax.cern.ch` and `www-interest` lists.  
- Early postings to `comp.sys.next`, `comp.text.sgml`, `comp.mail.multi-media`, etc.

**Where to find them**  
- Surviving copies appear inside the broader Usenet archives.  
- CERN and W3C historical pages sometimes quote or link to early messages.  
- SLAC chronology pages reference the December 1991 announcement of the SPIRES server.

---

## 8. Supporting / Contextual Sources

| Source | Contribution | Link / Access |
|--------|--------------|---------------|
| W3C / Tim Berners-Lee history pages | Authoritative timeline | https://www.w3.org/People/Berners-Lee/History.html |
| Internet Archive – early web datasets | GeoCities, language annotations, link graphs (1996+) | blog.archive.org posts on early-web datasets |
| ibiblio / SunSITE history | Early public FTP + web presence | https://www.ibiblio.org/history/ |
| Computer History Museum / DigiBarn | Physical + digitized artifacts | archive.org DigiBarn collections |
| RFC Editor “Ancient History” | IENs, ARPANET News, etc. | rfc-editor.org historical notes |

---

## Practical Ingestion Notes

1. **RFCs** — easiest high-quality bulk source. Stable, clean text, clear public status.  
2. **Usenet** — highest volume conversational data; requires careful Message-ID deduplication and header parsing.  
3. **CERN / SLAC** — tiny volume, maximum historical significance; treat as curated seed set.  
4. **ARPANET directories** — mostly PDF/image; OCR required for full-text use.  
5. **Gopher** — treat as a separate platform in the Social / Website registry with its own content_type.

All of the above should be recorded with explicit `source_repository`, `first_seen` / `published_at`, and `rights_status` fields before any downstream OCR or training use.
