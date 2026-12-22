# Historical archive adapters

This stage adds metadata discovery and local archive normalization. It deliberately
does not turn every discovered record into a downloadable file.

## Internet Archive discovery

`discover-ia` queries the Internet Archive Advanced Search metadata endpoint.
The default output is metadata-only. It can catalog collections such as UTZOO
or ARPANET documents after the operator supplies a reviewed IA search query.

```sh
python -m preinternet.cli discover-ia \
  --query 'identifier:utzoo*' --rows 100 \
  --output data/manifests/ia-utzoo.jsonl
```

Use an exact identifier from those results with `discover-ia-scans` to list
PDF/DjVu/TIFF/JPEG/JP2/PNG scan files:

```sh
python -m preinternet.cli discover-ia-scans utzoo-item-id \
  --output data/manifests/ia-scans.jsonl
```

These commands read public metadata only. They do not download book scans,
Usenet bodies, or other archived content. The item's license URL is retained as
a claim for review; `rights_status` stays `unknown` until a human verifies
the terms applicable to that exact item and file.

## Usenet mbox

`parse-mbox` reads a local, operator-supplied mbox archive. It normalizes
Message-ID, From, Date, Newsgroups, Subject, References and a SHA-256 of each
raw message. Message-ID is the primary deduplication key; messages without one
use their raw-message digest. No NNTP connection or remote archive scraping is
performed.

```sh
python -m preinternet.cli parse-mbox archive.mbox \
  --collection-id utzoo-tape-001 \
  --output data/manifests/utzoo-metadata.jsonl
```

## Gopher menus

`parse-gopher-menu` reads a locally supplied Gopher menu dump. It preserves
item type, selector, host, port and menu order. It does not contact Gopher
servers or recursively retrieve selectors.

```sh
python -m preinternet.cli parse-gopher-menu menu.txt \
  --collection-id gopherbot-snapshot \
  --host example.org \
  --output data/manifests/gopher-menu.jsonl
```

## Rights and processing

All IA, mbox and Gopher records default to `rights_status=unknown`. Historical
age, public availability, an archive mirror, or the repository's MIT license
does not establish permission to redistribute source content.

Scanned-document records are marked `ocr_status=not_processed` and
`extra.ocr_candidate=true`. OCR is a separate processing event: preserve the
original bytes, record the OCR engine/version/configuration, and hash both
input and output. This adapter does not run OCR or rewrite the source scan.
