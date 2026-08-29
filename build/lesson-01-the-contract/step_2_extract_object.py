"""Step 2 - pull the object out of the envelope, and watch a regex get it wrong.

extract_json_objects scans for candidate openers and lets the JSON decoder decide
where each value ends. The regex below is here to fail, on a real corpus record.
"""

from __future__ import annotations

import json
import re
from typing import Any

from step_1_load_corpus import load_corpus

OPENERS = re.compile(r"[{\[]")
GREEDY = re.compile(r"\{.*\}", re.DOTALL)
LAZY = re.compile(r"\{.*?\}", re.DOTALL)


def extract_json_objects(text: str) -> list[dict[str, Any]]:
    """Every top-level JSON object in `text`, in order.

    The regex only proposes starting points; `raw_decode` decides where a value
    ends, so a brace inside a string value cannot truncate anything. Values that
    decode but are not objects (a bare array left over from a truncated
    response, for instance) are skipped - the contract expects an object.
    """
    decoder = json.JSONDecoder()
    found: list[dict[str, Any]] = []
    idx = 0
    while (match := OPENERS.search(text, idx)) is not None:
        try:
            value, end = decoder.raw_decode(text[match.start() :])
        except json.JSONDecodeError:
            idx = match.start() + 1
            continue
        if isinstance(value, dict):
            found.append(value)
        idx = match.start() + end
    return found


def classify_no_object(text: str) -> str:
    """No object came out. These two failures are not the same failure."""
    return "truncated_json" if "{" in text else "refusal"


def _parses_bare(text: str) -> bool:
    try:
        json.loads(text)
    except json.JSONDecodeError:
        return False
    return True


def regex_summary(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    if match is None:
        return None
    try:
        return json.loads(match.group(0)).get("summary")
    except json.JSONDecodeError:
        return None


def main() -> int:
    corpus = load_corpus()
    recovered = 0
    empty: list[tuple[str, str]] = []
    multiple: list[str] = []
    for row in corpus:
        objects = extract_json_objects(row["response"])
        if objects:
            recovered += 1
            if len(objects) > 1:
                multiple.append(row["id"])
        else:
            empty.append((row["id"], classify_no_object(row["response"])))

    print(f"no object could be extracted from {len(empty)} responses:")
    for rid, why in empty:
        print(f"  {rid}  {why}")
    print(f"more than one top-level object: {multiple or 'none'}")
    print(
        f"\nCHECK: envelope-safe extraction recovers an object -> "
        f"{recovered}/{len(corpus)} ({recovered / len(corpus):.1%})"
    )

    by_id = {r["id"]: r["response"] for r in corpus}
    print("\nthe regex everyone reaches for, on two records from this corpus:")
    print("  r036 - the ticket quotes a customer writing: use {handler} }")
    print("  r028 - the model returned two objects, the customer raised two issues")
    verdicts: dict[str, dict[str, str | None]] = {}
    for rid in ("r036", "r028"):
        objects = extract_json_objects(by_id[rid])
        print(f"\n  {rid}: extractor -> {len(objects)} object(s)")
        print(f"    summary: {objects[0]['summary'][:70]}")
        verdicts[rid] = {}
        for name, pattern in (("lazy", LAZY), ("greedy", GREEDY)):
            got = regex_summary(pattern, by_id[rid])
            verdicts[rid][name] = got
            shown = "no parseable span" if got is None else got[:70]
            print(f"    {name:<7}-> {shown}")

    lazy_reads_036 = verdicts["r036"]["lazy"] is not None
    greedy_reads_028 = verdicts["r028"]["greedy"] is not None
    print(
        f"\nCHECK: no single regex reads both records -> "
        f"lazy on r036 {'ok' if lazy_reads_036 else 'fails'}, "
        f"greedy on r028 {'ok' if greedy_reads_028 else 'fails'}"
    )
    if lazy_reads_036 or greedy_reads_028:
        print("FAIL: expected each pattern to fail on the record the other one handles")
        return 1

    n_objects = len(extract_json_objects(by_id["r028"]))
    print(
        f"CHECK: and where lazy does parse r028 it drops data silently -> "
        f"returned 1 of {n_objects} objects, no error"
    )
    if verdicts["r028"]["lazy"] is None or n_objects != 2:
        print("FAIL: expected lazy to return exactly one of r028's two objects")
        return 1

    naive = sum(1 for r in corpus if _parses_bare(r["response"]))
    if recovered <= naive:
        print(f"FAIL: extraction ({recovered}) did not beat a bare parse ({naive})")
        return 1
    if any(why not in {"truncated_json", "refusal"} for _, why in empty):
        print("FAIL: an unrecovered response was not labelled")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
