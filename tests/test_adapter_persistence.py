import io, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from preinternet.adapters import CommonCrawlAdapter, WikidataAdapter
from preinternet.discovery import DiscoveryStore, DiscoveryRunner

class AdapterPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=DiscoveryStore(Path(self.tmp.name)/"catalog.sqlite")
    def tearDown(self):
        self.store.close(); self.tmp.cleanup()
    def test_common_crawl_runner_persists_capture_and_warc_locator(self):
        row={"url":"https://example.org/a","timestamp":"20010203040506","mime":"text/html",
             "status":"200","digest":"ABC","filename":"crawl-data/x.warc.gz","offset":"42","length":"99"}
        responses=[io.BytesIO((json.dumps(row)+"\n").encode()),io.BytesIO(b"")]
        with patch("preinternet.acquisition._safe_request",side_effect=responses):
            result=DiscoveryRunner(self.store,{"common-crawl":CommonCrawlAdapter()}).run(
                "common-crawl",{"crawl_id":"CC-MAIN-2025-43","url":"example.org/*","page_size":5},
                limit=10,dry_run=False,network_authorized=True,request_delay=0)
        saved=self.store.db.execute("SELECT * FROM website_captures").fetchone()
        self.assertEqual(result["status"],"completed")
        self.assertEqual(saved["warc_offset"],42)
        self.assertEqual(saved["crawl_id"],"CC-MAIN-2025-43")

    def test_common_crawl_record_batch_checkpoint_resumes_inside_page(self):
        rows=[]
        for n in range(3):
            rows.append({"url":f"https://example.org/{n}","timestamp":f"2001020304050{n}",
                "mime":"text/html","status":"200","digest":f"D{n}","filename":"x.warc.gz",
                "offset":str(100+n),"length":"99"})
        body="".join(json.dumps(row)+"\n" for row in rows).encode()
        query={"crawl_id":"CC-MAIN-2025-43","url":"example.org/*","page_size":5,"record_batch_size":2}
        adapter=CommonCrawlAdapter()
        runner=DiscoveryRunner(self.store,{"common-crawl":adapter})
        with patch("preinternet.acquisition._safe_request",return_value=io.BytesIO(body)):
            first=runner.run("common-crawl",query,limit=2,dry_run=False,network_authorized=True,request_delay=0)
        self.assertEqual(first["status"],"bounded")
        self.assertEqual(first["checkpoint"]["record_offset"],2)
        with patch("preinternet.acquisition._safe_request",side_effect=[io.BytesIO(body),io.BytesIO(b"")]):
            second=runner.run("common-crawl",query,limit=2,dry_run=False,network_authorized=True,
                              request_delay=0,resume_job_id=first["job_id"])
        self.assertEqual(second["status"],"completed")
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM website_captures").fetchone()[0],3)
    def test_wikidata_runner_creates_qid_entity(self):
        row={"id":"Q42","label":"Douglas Adams","description":"English writer",
             "concepturi":"https://www.wikidata.org/entity/Q42"}
        detail={"entities":{"Q42":{"id":"Q42","lastrevid":123,"modified":"2024-01-01T00:00:00Z","labels":{"en":{"value":"Douglas Adams"}},"aliases":{},"claims":{},"sitelinks":{}}}}
        responses=[io.BytesIO(json.dumps({"search":[row]}).encode()),io.BytesIO(json.dumps(detail).encode()),io.BytesIO(json.dumps({"search":[]}).encode())]
        with patch("preinternet.acquisition._safe_request",side_effect=responses):
            result=DiscoveryRunner(self.store,{"wikidata":WikidataAdapter()}).run(
                "wikidata",{"search":"Douglas Adams","page_size":1},limit=10,
                dry_run=False,network_authorized=True,request_delay=0)
        self.assertEqual(result["status"],"completed")
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM entities WHERE entity_id='Q42'").fetchone()[0],1)
        self.assertEqual(self.store.db.execute("SELECT identifier FROM entity_identifiers").fetchone()[0],"Q42")
