"""Offline compatibility tests for the installed Python extension."""
import json
from pathlib import Path
import unittest

import verushash


def fixtures(name):
    return json.loads(Path(__file__).with_name(name).read_text())


class HeaderTests(unittest.TestCase):
    def test_mainnet(self):
        headers = fixtures("mainnet_headers.json")
        for row in headers + headers[::-1]:
            data = bytes.fromhex(row["header"])
            expected = bytes.fromhex(row["hash"])[::-1]
            with self.subTest(height=row["height"]):
                self.assertEqual(verushash.verushash_v2b2(data), expected)
                # Exercise historical entry points used by ElectrumX.
                if row["height"] in (100000, 310001, 800201):
                    entry = {100000: verushash.verushash, 310001: verushash.verushash_v2b,
                             800201: verushash.verushash_v2b1}[row["height"]]
                    self.assertEqual(entry(data), expected)
        for parent, child in zip(headers, headers[1:]):
            if child["height"] == parent["height"] + 1:
                self.assertEqual(verushash.verushash_v2b2(bytes.fromhex(parent["header"])),
                                 bytes.fromhex(child["header"])[4:36])

    def test_post_activation_blocks(self):
        for row in fixtures("post_activation_blocks.json"):
            with self.subTest(height=row["height"]):
                header = bytes.fromhex(row["header"])
                self.assertEqual(header[143:147], b"\x09\x00\x00\x00")
                self.assertEqual(verushash.verushash_v2b2(header)[::-1].hex(), row["hash"])

    def test_pbaas_header_selection(self):
        for row in fixtures("header_vectors.json"):
            with self.subTest(name=row["name"]):
                self.assertEqual(verushash.verushash_v2b2(bytes.fromhex(row["header"])),
                                 bytes.fromhex(row["digest"]))


if __name__ == "__main__":
    unittest.main()
