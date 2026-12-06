"""Measure end-to-end header hashes with an installed verushash module."""
import argparse
import json
import math
from pathlib import Path
from statistics import median
from time import perf_counter

from verushash import verushash_v2b2


def benchmark(version, iterations):
    rows = json.loads(Path(__file__).with_name("mainnet_headers.json").read_text())
    corpus = []
    for row in rows:
        header = bytes.fromhex(row["header"])
        if header[143:147] == version.to_bytes(4, "little"):
            corpus.append((header, bytes.fromhex(row["hash"])[::-1]))
    start = perf_counter()
    first = verushash_v2b2(corpus[0][0])
    cold = perf_counter() - start
    assert first == corpus[0][1]
    print(f"First header {cold * 1e6:.1f} us")
    for name, inputs in (("distinct", corpus), ("repeated", corpus[:1])):
        for header, expected in inputs:
            assert verushash_v2b2(header) == expected
        rates, times = [], []
        for _ in range(5):
            elapsed = 0
            for i in range(iterations):
                header, expected = inputs[i % len(inputs)]
                start = perf_counter()
                result = verushash_v2b2(header)
                duration = perf_counter() - start
                if result != expected:
                    raise ValueError("header digest mismatch")
                elapsed += duration
                times.append(duration)
            rates.append(iterations / elapsed)
        p95 = sorted(times)[math.ceil(len(times) * 0.95) - 1]
        print(f"{name}: {median(rates):,.0f} headers/s, p95 {p95 * 1e6:.1f} us")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", type=int, choices=(8, 9), help="header solution version")
    parser.add_argument("--iterations", type=int, default=2000)
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("--iterations must be positive")
    benchmark(args.version, args.iterations)
