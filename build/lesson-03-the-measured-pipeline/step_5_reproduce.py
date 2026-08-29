"""Step 5 - a number you cannot reproduce cannot be attributed to anything."""

from __future__ import annotations

import hashlib

from step_2_ladder import run_pipeline
from step_4_report import build_report


def run_once() -> str:
    entries, _, _ = run_pipeline()
    return build_report(entries)


def main() -> int:
    first, second = run_once(), run_once()
    digests = [hashlib.sha256(r.encode("utf-8")).hexdigest() for r in (first, second)]

    print(f"run 1: {digests[0]}")
    print(f"run 2: {digests[1]}")
    print(f"\nCHECK: two runs produce byte-identical reports -> "
          f"{'sha256 match' if digests[0] == digests[1] else 'MISMATCH'}")
    if digests[0] != digests[1]:
        print("FAIL: something in this pipeline is not pinned")
        for a, b in zip(first.splitlines(), second.splitlines()):
            if a != b:
                print(f"  run1: {a}\n  run2: {b}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
