import bz2, json, tempfile, unittest
from pathlib import Path
from preinternet.wikidata_dump import iter_wikidata_dump, normalize_dump_entity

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
    def test_invalid_entity_row_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.jsonl"; path.write_text('{"label":"no id"}\n',encoding="utf-8")
            with self.assertRaises(ValueError): list(iter_wikidata_dump(path))
