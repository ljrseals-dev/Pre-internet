import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from preinternet.acquisition import AcquisitionError, acquire_record, validate_url, verify_manifest
from preinternet.cli import load_jsonl


class AcquisitionSafetyTests(unittest.TestCase):
    def test_https_required(self):
        with self.assertRaises(AcquisitionError):
            validate_url("http://example.org/file", {"example.org"})

    def test_host_allowlist_required(self):
        with self.assertRaises(AcquisitionError):
            validate_url("https://example.org/file", {"rfc-editor.org"})

    @patch("preinternet.acquisition.socket.getaddrinfo", return_value=[
        (2, 1, 6, "", ("93.184.216.34", 443))
    ])
    def test_allowlisted_public_host(self, _mock_dns):
        parsed = validate_url("https://example.org/file", {"example.org"})
        self.assertEqual(parsed.hostname, "example.org")

    @patch("preinternet.acquisition.socket.getaddrinfo", return_value=[
        (2, 1, 6, "", ("127.0.0.1", 443))
    ])
    def test_private_ip_rejected(self, _mock_dns):
        with self.assertRaises(AcquisitionError):
            validate_url("https://example.org/file", {"example.org"})

    def test_unknown_rights_override_is_disabled(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(AcquisitionError):
                acquire_record({"url":"https://example.org/x","rights_status":"unknown"},Path(temp),{"example.org"},allow_unknown_rights=True)

    def test_approved_status_requires_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(AcquisitionError):
                acquire_record({"url":"https://example.org/x","rights_status":"approved"},Path(temp),{"example.org"})

    def test_manifest_checksum_verification(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            artifact = root / "objects" / "sample.txt"
            artifact.parent.mkdir()
            artifact.write_text("historical record", encoding="utf-8")
            digest = hashlib.sha256(b"historical record").hexdigest()
            manifest = root / "manifest.jsonl"
            manifest.write_text(json.dumps({
                "download_status": "downloaded",
                "hash_algorithm": "sha256",
                "content_hash": digest,
                "artifact_path": str(artifact),
                "file_size_bytes": artifact.stat().st_size
            }) + "\n", encoding="utf-8")
            checked, errors = verify_manifest(manifest, root)
            self.assertEqual(checked, 1)
            self.assertEqual(errors, [])

    def test_jsonl_rejects_non_object(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.jsonl"
            path.write_text("[1, 2]\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_jsonl(path)


if __name__ == "__main__":
    unittest.main()
