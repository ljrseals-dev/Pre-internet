import io, json, unittest
from unittest.mock import patch
from preinternet.adapters import CommonCrawlAdapter, WikidataAdapter

class AdapterExpansionTests(unittest.TestCase):
    def test_common_crawl_page_and_normalization(self):
        payload={"url":"https://example.org/a","timestamp":"20010203040506","mime":"text/html",
                 "status":"200","digest":"ABC","filename":"crawl-data/x.warc.gz","offset":"42","length":"99"}
        with patch("preinternet.acquisition._safe_request",return_value=io.BytesIO((json.dumps(payload)+"\n").encode())):
            adapter=CommonCrawlAdapter()
            page=adapter.discover({"crawl_id":"CC-MAIN-2025-43","url":"example.org/*","page_size":5})
        self.assertEqual(page.checkpoint["page"],1)
        self.assertFalse(page.complete)
        row=adapter.normalize(dict(payload,crawl="CC-MAIN-2025-43"))
        self.assertEqual(row["extra"]["warc_offset"],42)
        self.assertEqual(row["extra"]["crawl_id"],"CC-MAIN-2025-43")
        self.assertEqual(row["rights_status"],"unknown")
    def test_common_crawl_rejects_invalid_collection(self):
        with self.assertRaises(ValueError):
            CommonCrawlAdapter().validate_configuration({"crawl_id":"not-a-crawl","url":"example.org/*"})
    def test_wikidata_continuation_and_normalization(self):
        payload={"search":[{"id":"Q42","label":"Douglas Adams","description":"English writer","concepturi":"http://www.wikidata.org/entity/Q42"}]}
        detail={"entities":{"Q42":{"id":"Q42","lastrevid":123,"modified":"2024-01-01T00:00:00Z","labels":{"en":{"value":"Douglas Adams"}},"aliases":{"en":[{"value":"Douglas Noel Adams"}]},"claims":{"P31":[]},"sitelinks":{"enwiki":{"title":"Douglas Adams"}}}}}
        with patch("preinternet.acquisition._safe_request",side_effect=[io.BytesIO(json.dumps(payload).encode()),io.BytesIO(json.dumps(detail).encode())]):
            adapter=WikidataAdapter()
            page=adapter.discover({"search":"Douglas Adams","page_size":1},{"continue":10})
        self.assertEqual(page.checkpoint["continue"],11)
        self.assertFalse(page.complete)
        row=adapter.normalize(payload["search"][0])
        self.assertEqual(row["id"],"Q42")
        self.assertEqual(row["rights_status"],"metadata_only")
        self.assertEqual(row["extra"]["entity_data"]["lastrevid"],123)
