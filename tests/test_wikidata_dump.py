import bz2, json, tempfile, unittest
from pathlib import Path
from preinternet.wikidata_dump import iter_wikidata_dump, normalize_dump_entity
from preinternet.discovery import DiscoveryStore
from preinternet.global_catalog import import_wikidata_dump

class WikidataDumpTests(unittest.TestCase):
    def test_stream_bzip2_and_resume_offset(self):
        rows=[{"id":"Q1","labels":{"en":{"value":"One"}}},{"id":"Q2","labels":{"en":{"value":"Two"}}}]
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"entities.json.bz2"
            path.write_bytes(bz2.compress(b"".join((json.dumps(row)+"\n").encode() for row in rows)))
            first=list(iter_wikidata_dump(path,limit=1))
            self.assertEqual(first[0][2]["id"],"Q1")
            resumed=list(iter_wikidata_dump(path,offset=first[0][0],limit=1))
            self.assertEqual(resumed[0][2]["id"],"Q2")
            normalized=normalize_dump_entity(resumed[0][2])
            self.assertEqual(normalized["id"],"Q2")
            self.assertEqual(normalized["title"],"Two")

    def test_catalog_dump_import_resumes_from_committed_offset(self):
        rows=[{"id":"Q10","labels":{"en":{"value":"Ten"}}},{"id":"Q11","labels":{"en":{"value":"Eleven"}}}]
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"entities.jsonl"
            path.write_text("".join(json.dumps(row)+"\n" for row in rows),encoding="utf-8")
            store=DiscoveryStore(Path(tmp)/"catalog.sqlite")
            try:
                first=import_wikidata_dump(store,path,limit=1,batch_size=1)
                second=import_wikidata_dump(store,path,limit=1,batch_size=1,resume_job_id=first["job_id"])
                self.assertEqual(first["records_seen"],1)
                self.assertEqual(second["records_seen"],1)
                self.assertEqual(store.db.execute("SELECT COUNT(*) FROM entities").fetchone()[0],2)
            finally: store.close()

    def test_official_json_array_lines_and_trailing_commas(self):
        rows=[{"id":"Q30","labels":{"en":{"value":"Thirty"}}},{"id":"Q31","labels":{"en":{"value":"Thirty One"}}}]
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"entities.json"
            path.write_text("[\\n"+json.dumps(rows[0])+",\\n"+json.dumps(rows[1])+"\\n]\\n",encoding="utf-8")
            parsed=list(iter_wikidata_dump(path))
            self.assertEqual([item[2]["id"] for item in parsed],["Q30","Q31"])
    def test_invalid_entity_row_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.jsonl"; path.write_text('{"label":"no id"}\n',encoding="utf-8")
            with self.assertRaises(ValueError): list(iter_wikidata_dump(path))
