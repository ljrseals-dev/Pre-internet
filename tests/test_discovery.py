import json, tempfile, unittest
from pathlib import Path
from preinternet.adapters import SourceAdapter, SourcePage
from preinternet.discovery import DiscoveryStore, DiscoveryRunner, parse_date_precision

class FakeAdapter(SourceAdapter):
    source_id="fake"
    request_delay_seconds=0.0
    def describe(self): return {"source_id":"fake"}
    def validate_configuration(self,config): pass
    def discover(self,query,checkpoint=None):
        offset=int((checkpoint or {}).get("offset",0))
        records=[{"id":f"r{n}","source_repository":"fake","url":f"https://example.org/{n}","title":f"record {n}","published_at":"1969","provenance":{"source_url":"https://example.org/api"}} for n in range(offset,min(offset+2,5))]
        end=offset+len(records)
        return SourcePage(records,{"offset":end},end>=5)
    def normalize(self,record): return dict(record)

class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Path(self.tmp.name)/"catalog.sqlite"; self.store=DiscoveryStore(self.db)
    def tearDown(self): self.store.close(); self.tmp.cleanup()
    def test_migration_and_precision(self):
        self.assertEqual(parse_date_precision("1969")["precision"],"year")
        self.assertEqual(parse_date_precision("1969-04")["precision"],"month")
        self.assertEqual(parse_date_precision("1969-04-07")["precision"],"day")
        self.assertEqual(parse_date_precision(None)["precision"],"unknown")
        self.assertEqual(self.store.db.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0],3)
    def test_legacy_rights_values_are_preserved_but_not_approved(self):
        payload={"id":"legacy-1","rights_status":"public_domain","provenance":{"source_url":"https://example.org"}}
        with self.store.db:
            self.store.db.execute("""INSERT INTO source_records(source_id,source_record_id,rights_status,download_status,ocr_status,payload_json,first_seen_at,last_seen_at)
            VALUES(?,?,?,?,?,?,?,?)""",("legacy","legacy-1","public_domain","pending","not_processed",json.dumps(payload),"2020-01-01","2020-01-01"))
        self.store.migrate()
        row=self.store.db.execute("SELECT rights_status,payload_json FROM source_records WHERE source_id=? AND source_record_id=?",("legacy","legacy-1")).fetchone()
        self.assertEqual(row["rights_status"],"review_required")
        self.assertEqual(json.loads(row["payload_json"])["legacy_rights_status"],"public_domain")

    def test_dry_run_is_offline(self):
        runner=DiscoveryRunner(self.store,{"fake":FakeAdapter()})
        self.assertEqual(runner.run("fake",{})["status"],"dry_run")
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM discovery_jobs").fetchone()[0],0)
    def test_explicit_authorization(self):
        runner=DiscoveryRunner(self.store,{"fake":FakeAdapter()})
        with self.assertRaises(PermissionError): runner.run("fake",{},dry_run=False)
    def test_resume_and_deduplication(self):
        runner=DiscoveryRunner(self.store,{"fake":FakeAdapter()})
        first=runner.run("fake",{},limit=2,dry_run=False,network_authorized=True)
        self.assertEqual(first["records_seen"],2)
        second=runner.run("fake",{},limit=5,dry_run=False,network_authorized=True)
        self.assertEqual(second["status"],"completed")
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM source_records WHERE source_id='fake'").fetchone()[0],5)
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM checkpoint_history").fetchone()[0],3)
        date_row=self.store.db.execute("SELECT original_value,precision FROM normalized_dates WHERE source_id=? AND source_record_id=? AND date_kind=?",( "fake","r0","published_at")).fetchone()
        self.assertEqual((date_row["original_value"],date_row["precision"]),("1969","year"))
    def test_rights_history_is_evidence_backed_and_immutable_for_prohibited(self):
        job=self.store.start_job("fake",{})
        record={"id":"rights-1","source_repository":"fake","url":"https://example.org/rights-1","rights_status":"unknown","provenance":{"source_url":"https://example.org/api"}}
        self.store.persist_page(job,"fake",[record],{"offset":1})
        decision=self.store.record_rights_decision("fake","rights-1","prohibited",{"source":"collection terms URL"},"reviewer@example.org")
        saved=self.store.db.execute("SELECT rights_status,payload_json FROM source_records WHERE source_id=? AND source_record_id=?",("fake","rights-1")).fetchone()
        self.assertEqual(saved["rights_status"],"prohibited")
        self.assertIn(decision,saved["payload_json"])
        with self.assertRaises(ValueError): self.store.record_rights_decision("fake","rights-1","approved",{"evidence":"override"},"reviewer@example.org",decision)

    def test_limit_never_commits_partial_page_checkpoint(self):
        runner=DiscoveryRunner(self.store,{"fake":FakeAdapter()})
        result=runner.run("fake",{},limit=3,dry_run=False,network_authorized=True)
        self.assertEqual(result["status"],"bounded")
        self.assertEqual(result["records_seen"],2)
        import hashlib
        fingerprint=hashlib.sha256(json.dumps({},sort_keys=True,separators=(",",":")).encode()).hexdigest()
        self.assertEqual(self.store.checkpoint("fake",f"fake:{fingerprint}"),{"offset":2,"cutoff_year":1996})
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM source_records WHERE source_id='fake'").fetchone()[0],2)

    def test_failed_persistence_does_not_advance_checkpoint(self):
        job=self.store.start_job("fake",{})
        with self.assertRaises(ValueError): self.store.persist_page(job,"fake",[{"id":"bad","source_repository":"wrong"}],{"offset":99})
        self.assertIsNone(self.store.checkpoint("fake"))

if __name__=="__main__": unittest.main()
