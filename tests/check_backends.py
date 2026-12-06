"""Replay the same offline vectors against both backends of hash_probe."""
import json
from pathlib import Path
import subprocess
import sys


def fixtures(name):
    return json.loads(Path(__file__).with_name(name).read_text())


def check(binary, backend):
    cases = [("writer", r["version"], r["data"], r["digest"])
             for r in fixtures("writer_vectors.json")]
    cases.extend(("header", 0, r["header"], r["digest"]) for r in fixtures("header_vectors.json"))
    for name in ("mainnet_headers.json", "post_activation_blocks.json"):
        cases.extend(("header", 0, r["header"], bytes.fromhex(r["hash"])[::-1].hex())
                     for r in fixtures(name))
    # Repeat and alternate the time order to exercise per-thread key reuse.
    cases += cases[::-1] + [x for pair in zip(cases, reversed(cases)) for x in pair]
    request = "".join(f"{kind} {version} {data or '-'}\n" for kind, version, data, _ in cases)
    output = subprocess.check_output([binary, backend], input=request.encode()).decode().splitlines()
    if len(output) != len(cases):
        raise ValueError(f"{backend} returned {len(output)} of {len(cases)} hashes")
    for index, (case, digest) in enumerate(zip(cases, output)):
        if digest != case[-1]:
            raise ValueError(f"{backend} {case[0]} case {index}: expected {case[-1]}, got {digest}")
    print(f"{backend}: {len(cases)} matching digests")


if __name__ == "__main__":
    for backend in sys.argv[2:] or ["portable", "native"]:
        check(sys.argv[1], backend)
