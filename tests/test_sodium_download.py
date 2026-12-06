"""Exercise the build's archive handling without contacting the release server."""
import hashlib
import io
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        with patch("setuptools.setup"):
            script = runpy.run_path(str(Path(__file__).resolve().parents[1] / "setup.py"))
        self.fetch = script["fetch_archive"]
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.name = "libsodium-1.0.22.tar.gz"
        self.url = "https://github.com/jedisct1/libsodium/releases/download/1.0.22-RELEASE/" + self.name
        self.digest = hashlib.sha256(b"release").hexdigest()

    def test_replace_invalid_cache_then_reuse_verified_archive(self):
        path = self.directory / self.name
        path.write_bytes(b"404 Not Found")
        with patch.dict(self.fetch.__globals__, urlopen=lambda url, timeout: self.response(url)):
            self.assertEqual(self.fetch(self.directory, self.name, self.digest).read_bytes(), b"release")
        with patch.dict(self.fetch.__globals__, urlopen=self.fail):
            self.assertEqual(self.fetch(self.directory, self.name, self.digest), path)

    def response(self, url):
        self.assertEqual(url, self.url)
        return io.BytesIO(b"release")

    def test_reject_wrong_digest(self):
        with patch.dict(self.fetch.__globals__, urlopen=lambda *a, **kw: io.BytesIO(b"wrong")):
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                self.fetch(self.directory, self.name, self.digest)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_http_failure_stops_build(self):
        def missing(url, timeout):
            raise HTTPError(url, 404, "Not Found", {}, None)

        with patch.dict(self.fetch.__globals__, urlopen=missing):
            with self.assertRaises(HTTPError) as caught:
                self.fetch(self.directory, self.name, self.digest)
        self.assertEqual(caught.exception.code, 404)
        self.assertEqual(list(self.directory.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
