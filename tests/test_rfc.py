import unittest
from unittest.mock import patch

from preinternet.rfc import discover_rfcs


class RFCDiscoveryTests(unittest.TestCase):
    @patch("preinternet.rfc.urllib.request.urlopen")
    def test_discovery_emits_metadata_without_claiming_rights(self, open_url):
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self, _size):
                return b"""<rfc-index><rfc-entry><doc-id>RFC0001</doc-id><title>Host Software</title><date><month>April</month><year>1969</year></date></rfc-entry><rfc-entry><doc-id>RFC9999</doc-id><title>Newer</title><date><month>May</month><year>2025</year></date></rfc-entry></rfc-index>"""
        open_url.return_value = Response()
        records = discover_rfcs(cutoff_year=1996)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["extra"]["rfc_number"], 1)
        self.assertEqual(records[0]["rights_status"], "unknown")
        self.assertEqual(records[0]["download_status"], "pending")
        self.assertEqual(records[0]["published_at"], "1969-04-01T00:00:00+00:00")


if __name__ == "__main__":
    unittest.main()
