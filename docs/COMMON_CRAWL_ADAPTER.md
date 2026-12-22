# Common Crawl adapter

The `common-crawl` adapter queries the official CDXJ index endpoint at `https://index.commoncrawl.org/{crawl_id}-index`. The caller must supply a real collection ID (for example `CC-MAIN-YYYY-NN`) and a CDX URL pattern. Pagination uses the documented `page` and `pageSize` parameters; page size is measured in compressed index blocks, not capture records. The adapter caps it at 20 blocks and applies a 3-second request delay by default.

Each capture is normalized to a stable SHA-256 source-record ID from URL, timestamp and digest. WARC filename, offset and length are cataloged in `website_captures`. Discovery does not fetch WARC payloads. The adapter treats a CDX 404 as an empty terminal page; other request errors fail the job without advancing the checkpoint.

The official service asks users not to overload its index server. Bulk workloads should use published index files or the URL Index instead of high-volume API requests. Captured third-party content retains separate rights and terms. Live pagination and rate-limit acceptance tests remain required before production use.