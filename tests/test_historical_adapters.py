import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from preinternet.gopher import parse_gopher_menu
from preinternet.internet_archive import discover_items, discover_scanned_files
from preinternet.usenet import parse_mbox


class InternetArchiveAdapterTests(unittest.TestCase):
    @patch("preinternet.internet_archive._get_json")
    def test_search_records_are_rights_unknown(self, get_json):
        get_json.return_value = {"response": {"docs": [{"identifier": "utzoo-1981", "title": "UTZOO", "date": "1981", "mediatype": "texts"}]}}
        rows = discover_items("identifier:utzoo*", rows=10)
        self.assertEqual(rows[0]["rights_status"], "unknown")
        self.assertEqual(rows[0]["extra"]["archive_identifier"], "utzoo-1981")
        self.assertEqual(rows[0]["published_at"], "1981-01-01T00:00:00+00:00")

    @patch("preinternet.internet_archive._get_json")
    def test_scanned_file_listing_does_not_download(self, get_json):
        get_json.return_value = {
            "metadata": {"title": "ARPANET Directory", "date": "1977", "licenseurl": "https://example.org/license"},
            "files": [
                {"name": "directory.pdf", "size": "1234", "format": "Text PDF"},
                {"name": "../escape.pdf", "size": "20"},
                {"name": "metadata.xml", "size": "10"}
            ]
        }
        rows = discover_scanned_files("sample-item")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["rights_status"], "unknown")
        self.assertEqual(rows[0]["ocr_status"], "not_processed")
        self.assertEqual(rows[0]["file_size_bytes"], 1234)


class LocalArchiveParserTests(unittest.TestCase):
    def test_gopher_menu_preserves_selector_and_item_type(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "menu.txt"
            path.write_text("0Readme\t/docs/readme\texample.org\t70\n1Books\t/books\texample.org\t70\n.\n")
            rows = parse_gopher_menu(path, collection_id="snapshot-1", host="example.org")
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["extra"]["selector"], "/docs/readme")
            self.assertEqual(rows[1]["content_type"], "gopher-menu")

    def test_mbox_message_id_and_headers_are_normalized(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "usenet.mbox"
            path.write_text(
                "From sender@example.org Mon Jan  1 00:00:00 1990\n"
                "From: Example User <sender@example.org>\n"
                "Date: Mon, 01 Jan 1990 00:00:00 +0000\n"
                "Message-ID: <abc@example.org>\n"
                "Newsgroups: comp.protocols.tcp-ip\n"
                "Subject: Early networking\n"
                "References: <parent@example.org>\n"
                "\nBody\n\n"
            )
            rows = parse_mbox(path, collection_id="utzoo-test")
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["social_metadata"]["message_id"], "abc@example.org")
            self.assertEqual(rows[0]["social_metadata"]["newsgroup"], "comp.protocols.tcp-ip")
            self.assertEqual(rows[0]["rights_status"], "unknown")


if __name__ == "__main__":
    unittest.main()
