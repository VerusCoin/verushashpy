"""Run with ElectrumX and the candidate verushash extension installed together."""
from electrumx.lib.coins import Verus

from test_headers import fixtures


def check():
    previous_height = previous_digest = None
    for row in fixtures("mainnet_headers.json"):
        header = bytes.fromhex(row["header"])
        height = row["height"]
        digest = Verus.header_hash(header)
        if digest[::-1].hex() != row["hash"]:
            raise ValueError(f"ElectrumX block ID mismatch at height {height}")
        if previous_height == height - 1 and previous_digest != Verus.header_prevhash(header):
            raise ValueError(f"ElectrumX chain link mismatch at height {height}")
        previous_height, previous_digest = height, digest
    print("ElectrumX matches the mainnet headers and all adjacent chain links")


if __name__ == "__main__":
    check()
