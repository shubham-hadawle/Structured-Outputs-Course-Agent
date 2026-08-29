"""Step 1 - load the captured corpus and measure what a naive parse gets you.

The point of this step is the size of the gap, not the fix. Run it and read the
decoder errors: they are three different failures wearing one exception type.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parent / "fixtures" / "raw_responses.jsonl"


def load_corpus(path: Path = CORPUS) -> list[dict[str, str]]:
    """Load the corpus, sorted by id so every run processes it in one order."""
    if not path.exists():
        sys.exit(f"corpus not found at {path}\nrun this from build/lesson-01-the-contract/")
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    rows.sort(key=lambda r: r["id"])
    return rows


def naive_parse(text: str) -> tuple[Any | None, str | None]:
    """What almost every first version of this code does."""
    try:
        return json.loads(text), None
    except json.JSONDecodeError as exc:
        return None, exc.msg


def main() -> int:
    corpus = load_corpus()
    failures = [(r["id"], naive_parse(r["response"])[1]) for r in corpus]
    failures = [(rid, err) for rid, err in failures if err is not None]
    parsed = len(corpus) - len(failures)

    print(f"corpus: {len(corpus)} captured responses from {CORPUS.name}")
    print(f"\nresponses a bare json.loads() cannot read ({len(failures)}):")
    for rid, err in failures:
        print(f"  {rid}  JSONDecodeError: {err}")

    print(
        f"\nCHECK: naive json.loads parses raw responses -> "
        f"{parsed}/{len(corpus)} ({parsed / len(corpus):.1%})"
    )
    if not failures:
        print("FAIL: expected some captured responses to defeat a bare json.loads()")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
