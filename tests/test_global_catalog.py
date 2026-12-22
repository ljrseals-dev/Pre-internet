import json, sqlite3, tempfile, unittest
from pathlib import Path
from preinternet.global_catalog import (migrate_global_schema, upsert_entity, add_website_capture,
    add_downloadable_resource, create_dedup_candidate, global_search, streaming_import)

class GlobalCatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=sqlite3.connect(":memory:")
        self.db.row_factory=sqlite3.Row
        self.db.execute("""CREATE TABLE source_records(source_id TEXT NOT NULL,source_record_id TEXT NOT NULL,
            title TEXT,description TEXT,platform TEXT,published_at TEXT,rights_status TEXT,download_status TEXT,
            ocr_status TEXT,payload_json TEXT,first_seen_at TEXT,last_seen_at TEXT,UNIQUE(source_id,source_record_id))""")
        migrate_global_schema(self.db)
    def tearDown(self):
        self.db.close(); self.tmp.cleanup()
    def test_entity_capture_resource_and_candidate(self):
        entity=upsert_entity(self.db,"website",{"domain":"example.org"})
        capture=add_website_capture(self.db,{"source_id":"common-crawl","source_record_id":"cap1",
            "original_url":"https://example.org","captured_at":"20010101000000","crawl_id":"CC-MAIN-2001-01",
            "mime_type":"text/html","http_status":200,"digest":"sha1:test","warc_filename":"x.warc.gz",
            "warc_offset":1,"warc_length":100,"provenance":{"source_url":"https://index.commoncrawl.org/"}})
        resource=add_downloadable_resource(self.db,{"source_id":"ia","source_record_id":"book1",
            "parent_entity_id":entity,"original_url":"https://archive.org/download/book/book.pdf",
            "format":"pdf","mime_type":"application/pdf","size_bytes":123,"provenance":{"source_url":"https://archive.org/"}})
        other=upsert_entity(self.db,"book",{"title":"same book"})
        candidate=create_dedup_candidate(self.db,entity,other,0.8,"same identifier",{"isbn":"123"})
        self.assertTrue(capture); self.assertTrue(resource); self.assertTrue(candidate)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM website_captures").fetchone()[0],1)
        self.assertEqual(self.db.execute("SELECT rights_status FROM downloadable_resources").fetchone()[0],"unknown")

    def test_approved_resource_rights_require_evidence(self):
        resource={"source_id":"ia","source_record_id":"r","original_url":"https://archive.org/download/x.pdf",
                  "rights_status":"approved","provenance":{"source_url":"https://archive.org/"}}
        with self.assertRaises(ValueError): add_downloadable_resource(self.db,resource)
    def test_streaming_jsonl_import_and_search(self):
        path=Path(self.tmp.name)/"records.jsonl"
        row={"id":"r1","source_repository":"rfc-editor","url":"https://www.rfc-editor.org/rfc/rfc1.txt",
             "title":"ARPANET RFC","description":"historical network","rights_status":"unknown",
             "provenance":{"source_url":"https://www.rfc-editor.org/rfc-index.xml"}}
        path.write_text(json.dumps(row)+"\n",encoding="utf-8")
        result=streaming_import(type("Store",(),{"db":self.db})(),path,"jsonl")
        self.assertEqual((result["records_seen"],result["records_imported"],result["records_rejected"]),(1,1,0))
        self.assertEqual(global_search(self.db,"ARPANET")[0]["id"],"r1")

    def test_bounded_10k_jsonl_import(self):
        path=Path(self.tmp.name)/"ten-thousand.jsonl"
        with path.open("w",encoding="utf-8") as stream:
            for n in range(10000):
                row={"id":f"r{n}","source_repository":"synthetic","url":f"https://example.org/{n}",
                     "title":f"record {n}","rights_status":"unknown",
                     "provenance":{"source_url":"https://example.org/index"}}
                stream.write(json.dumps(row)+"\\n")
        result=streaming_import(type("Store",(),{"db":self.db})(),path,"jsonl")
        self.assertEqual(result["records_imported"],10000)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM source_records").fetchone()[0],10000)
    def test_bad_rows_are_quarantined(self):
        path=Path(self.tmp.name)/"bad.jsonl"; path.write_text('{"id":"missing"}\n{bad-json}\n',encoding="utf-8")
        result=streaming_import(self,path,"jsonl")
        self.assertEqual(result["records_rejected"],2)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM quarantined_records").fetchone()[0],2)
