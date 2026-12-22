import json, tempfile, unittest
from pathlib import Path
from preinternet.catalog import Catalog

def row(title="Host Software"):
    return {"id":"rfc-1","url":"https://www.rfc-editor.org/rfc/rfc1.txt","source_repository":"rfc-editor",
      "platform":"rfc","title":title,"description":"Foundational networking document",
      "published_at":"1969-04-07T00:00:00+00:00","rights_status":"unknown","download_status":"pending",
      "ocr_status":"not_processed","provenance":{"source_url":"https://www.rfc-editor.org/rfc-index.xml"}}

class CatalogTests(unittest.TestCase):
    def test_import_search_export(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); source=p/"in.jsonl"; source.write_text(json.dumps(row())+"\\n")
            with Catalog(p/"catalog.sqlite") as c:
                self.assertEqual(c.import_jsonl(source),1); self.assertEqual(c.count(),1)
                self.assertEqual(c.search("networking")[0]["id"],"rfc-1")
                out=p/"out.jsonl"; self.assertEqual(c.export_jsonl(out),1)
                self.assertEqual(json.loads(out.read_text())["id"],"rfc-1")
    def test_reimport_updates_source_record(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); source=p/"in.jsonl"
            with Catalog(p/"catalog.sqlite") as c:
                source.write_text(json.dumps(row("Old"))+"\\n"); c.import_jsonl(source)
                source.write_text(json.dumps(row("Updated"))+"\\n"); c.import_jsonl(source)
                self.assertEqual(c.count(),1); self.assertEqual(c.search("Updated")[0]["title"],"Updated")
    def test_checkpoint_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            with Catalog(Path(d)/"catalog.sqlite") as c:
                self.assertIsNone(c.get_checkpoint("rfc-editor"))
                c.set_checkpoint("rfc-editor",{"page":4,"etag":"abc"})
                self.assertEqual(c.get_checkpoint("rfc-editor"),{"page":4,"etag":"abc"})
    def test_bad_provenance_rolls_back(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); bad=row(); bad["provenance"]={}
            source=p/"bad.jsonl"; source.write_text(json.dumps(bad)+"\\n")
            with Catalog(p/"catalog.sqlite") as c:
                with self.assertRaises(ValueError): c.import_jsonl(source)
                self.assertEqual(c.count(),0)

if __name__=="__main__": unittest.main()
