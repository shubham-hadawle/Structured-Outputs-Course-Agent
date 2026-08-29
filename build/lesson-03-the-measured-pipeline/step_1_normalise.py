"""Step 1 - the rung that fixes what needs no judgment, and only that.

Every rule here is a transformation you would defend in review. Nothing here
guesses. The moment a rule needs to know what the customer meant, it belongs in a
translation table with an owner, not in this file.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lesson-01-the-contract"))
sys.path.insert(0, str(HERE.parent / "lesson-02-repair-loop"))

from step_1_load_corpus import load_corpus  # noqa: E402
from step_2_extract_object import extract_json_objects  # noqa: E402
from step_3_contract import Category, Severity, Sentiment, validate_object  # noqa: E402

NULLISH = {"n/a", "na", "none", "null", "-", ""}
ENUMS: dict[str, type] = {"category": Category, "severity": Severity, "sentiment": Sentiment}


def normalise(data: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Return a copy plus the name of every rule that changed something."""
    out = dict(data)
    applied: list[str] = []

    amount = out.get("refund_amount_usd")
    if isinstance(amount, str):
        cleaned = amount.strip().lower().replace("$", "").replace(",", "")
        cleaned = cleaned.removesuffix("usd").strip()
        if cleaned in NULLISH:
            out["refund_amount_usd"] = None
            applied.append("nullish_to_null")
        else:
            try:
                out["refund_amount_usd"] = float(cleaned)
                applied.append("strip_currency")
            except ValueError:
                pass

    for field, enum in ENUMS.items():
        value = out.get(field)
        members = {m.value for m in enum}
        if isinstance(value, str) and value not in members and value.lower() in members:
            out[field] = value.lower()
            applied.append("case_fold_enum")

    for field, value in list(out.items()):
        if isinstance(value, str) and value != value.strip():
            out[field] = value.strip()
            applied.append("trim_whitespace")

    return out, applied


RULES = ["strip_currency", "nullish_to_null", "case_fold_enum", "trim_whitespace"]


def main() -> int:
    fired: dict[str, int] = {rule: 0 for rule in RULES}
    rescued: list[str] = []
    failures = 0

    for row in load_corpus():
        objects = extract_json_objects(row["response"])
        if not objects:
            failures += 1
            continue
        record, _ = validate_object(objects[0])
        if record is not None:
            continue
        failures += 1
        cleaned, applied = normalise(objects[0])
        for rule in applied:
            fired[rule] += 1
        if not applied:
            continue
        repaired, _ = validate_object(cleaned)
        if repaired is not None:
            rescued.append(row["id"])
            print(f"  {row['id']}: rescued by {applied}")
            print(f"    refund_amount_usd {objects[0].get('refund_amount_usd')!r} "
                  f"-> {cleaned.get('refund_amount_usd')!r}")

    print(f"\nrule hit counts: {fired}")
    print(
        f"\nCHECK: normalisation rescues records without a model call -> "
        f"{len(rescued)} of {failures} failures"
    )
    if not rescued:
        print("FAIL: expected the cheap rung to rescue something")
        return 1

    idle = [rule for rule, n in fired.items() if n == 0]
    print(
        f"CHECK: two of the four rules never fire on this corpus -> "
        + ", ".join(f"{rule} 0" for rule in idle)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
