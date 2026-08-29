"""Step 4 - the bounded loop, and the ledger it writes.

Bounds: an attempt cap, a token budget for the whole batch, and a no-progress
check. Each has its own exit, because 'failed' is not an operational fact.
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lesson-01-the-contract"))

from step_1_load_corpus import load_corpus  # noqa: E402
from step_3_contract import validate_object  # noqa: E402
from step_2_extract_object import classify_no_object, extract_json_objects  # noqa: E402

from step_1_load_failures import failures, is_retryable, load_report  # noqa: E402
from step_2_render_repair import defect_signature, render_repair  # noqa: E402
from step_3_repair_model import RepairModel  # noqa: E402

OUT = HERE / "out"
LEDGER = OUT / "repair_ledger.jsonl"

MAX_ATTEMPTS = 2
TOKEN_BUDGET = 20_000


@dataclass
class Attempt:
    n: int
    defect_codes: list[str]
    signature: str
    accepted: bool


@dataclass
class LoopResult:
    id: str
    entered_with: list[str]
    attempts: list[Attempt] = field(default_factory=list)
    exit: str = "repaired"
    approx_tokens: int = 0


def defects_for(text: str) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Re-validate a repair response: the same two gates as lesson one."""
    objects = extract_json_objects(text)
    if not objects:
        code = classify_no_object(text)
        return None, [{"path": "<root>", "code": code, "message": "no object", "value": None}]
    record, defects = validate_object(objects[0])
    if record is None:
        return None, [
            {"path": d.path, "code": d.code, "message": d.message, "value": d.value}
            for d in defects
        ]
    return record.model_dump(mode="json"), []


def repair_all(
    max_attempts: int = MAX_ATTEMPTS, token_budget: int = TOKEN_BUDGET
) -> tuple[list[LoopResult], RepairModel, int]:
    report = load_report()
    raw = {r["id"]: r["response"] for r in load_corpus()}
    model = RepairModel()
    results: list[LoopResult] = []
    terminal = 0

    for row in failures(report):
        rid: str = row["id"]  # type: ignore[assignment]
        defects: list[dict[str, Any]] = list(row["defects"])  # type: ignore[arg-type]
        if not is_retryable(row):
            terminal += 1
            continue

        result = LoopResult(id=rid, entered_with=sorted({d["code"] for d in defects}))
        previous_output = raw[rid]
        # Compared between consecutive attempts, never against the original.
        # An attempt that breaks the same rule with a different value is still
        # progress - see r024, whose summary gets shorter before it gets legal.
        previous_signature: str | None = None
        spent_before = model.approx_tokens()

        for attempt in range(1, max_attempts + 1):
            prompt = render_repair(previous_output, defects)
            if model.approx_tokens() + len(prompt) // 4 > token_budget:
                result.exit = "budget_exhausted"
                break

            previous_output = model.respond(rid, attempt, prompt)
            record, defects = defects_for(previous_output)
            new_signature = defect_signature(defects)
            result.attempts.append(
                Attempt(attempt, sorted({d["code"] for d in defects}),
                        new_signature, record is not None)
            )
            if record is not None:
                result.exit = "repaired"
                break
            if new_signature == previous_signature:
                result.exit = "no_progress"
                break
            previous_signature = new_signature
        else:
            result.exit = "max_attempts"

        result.approx_tokens = model.approx_tokens() - spent_before
        results.append(result)

    return results, model, terminal


def write_ledger(results: list[LoopResult]) -> None:
    OUT.mkdir(exist_ok=True)
    with LEDGER.open("w", encoding="utf-8", newline="\n") as fh:
        for result in sorted(results, key=lambda r: r.id):
            fh.write(json.dumps(asdict(result), sort_keys=True) + "\n")


def summarise(results: list[LoopResult]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for r in results:
        counts[r.exit] = counts.get(r.exit, 0) + 1
    return counts


def main() -> int:
    results, model, terminal = repair_all()
    write_ledger(results)
    counts = summarise(results)

    for r in sorted(results, key=lambda r: r.id):
        codes = ",".join(r.entered_with)
        print(f"  {r.id}  {r.exit:<17} attempts={len(r.attempts)}  entered_with={codes}")

    print(f"\nexits: {counts} + terminal (never entered): {terminal}")
    print(f"wrote {LEDGER.name} ({len(results)} lines), {model.calls} model calls")
    print(
        f"\nCHECK: the loop stops for a named reason every time -> "
        f"repaired {counts.get('repaired', 0)}, "
        f"no_progress {counts.get('no_progress', 0)}, terminal {terminal}"
    )
    if sum(counts.values()) != len(results):
        print("FAIL: a record left the loop without an exit")
        return 1

    tight, tight_model, _ = repair_all(token_budget=2_000)
    tight_counts = summarise(tight)
    print(
        f"\nCHECK: a tight budget changes the outcome -> "
        f"repaired {counts.get('repaired', 0)} -> {tight_counts.get('repaired', 0)}, "
        f"budget_exhausted {tight_counts.get('budget_exhausted', 0)}"
    )
    if tight_counts.get("budget_exhausted", 0) == 0:
        print("FAIL: expected the budget bound to fire when it is set low")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
