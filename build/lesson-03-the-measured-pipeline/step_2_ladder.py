"""Step 2 - the escalation ladder. One named exit per record, no exceptions.

Rung 0 is missing here on purpose. Section 3.1 puts the constrained call first,
because when structured outputs mode is available most records never enter the
ladder at all. This corpus was captured with constrained decoding switched off -
that is the whole point of it - so there is nothing for rung 0 to intercept and
implementing it would be four lines that provably never run. If your traffic does
come from a constrained call, rung 0 goes above rung 1 and everything below it
stays exactly as written.
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lesson-01-the-contract"))
sys.path.insert(0, str(HERE.parent / "lesson-02-repair-loop"))

from step_1_load_corpus import load_corpus  # noqa: E402
from step_2_extract_object import classify_no_object, extract_json_objects  # noqa: E402
from step_3_contract import validate_object  # noqa: E402
from step_2_render_repair import defect_signature, render_repair  # noqa: E402
from step_3_repair_model import RepairModel  # noqa: E402

from step_1_normalise import normalise  # noqa: E402

OUT = HERE / "out"
LEDGER = OUT / "pipeline_ledger.jsonl"

MAX_ATTEMPTS = 2
TOKEN_BUDGET = 20_000


@dataclass
class Entry:
    id: str
    exit: str
    reason: str = ""
    attempts: int = 0
    parsed: bool = False
    normalisations: list[str] = field(default_factory=list)
    defect_codes: list[str] = field(default_factory=list)
    entered_repair: bool = False
    approx_tokens: int = 0


def as_dicts(defects: list[Any]) -> list[dict[str, Any]]:
    return [
        {"path": d.path, "code": d.code, "message": d.message, "value": d.value,
         "retryable": d.retryable}
        for d in defects
    ]


def revalidate(text: str) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    objects = extract_json_objects(text)
    if not objects:
        code = classify_no_object(text)
        return None, [{"path": "<root>", "code": code, "message": "no object",
                       "value": None, "retryable": code == "truncated_json"}]
    record, defects = validate_object(objects[0])
    if record is None:
        return None, as_dicts(defects)
    return record.model_dump(mode="json"), []


def run_pipeline(
    max_attempts: int = MAX_ATTEMPTS, token_budget: int = TOKEN_BUDGET
) -> tuple[list[Entry], list[dict[str, Any]], RepairModel]:
    """Every record down the rungs in cost order. Returns the ledger."""
    model = RepairModel()
    entries: list[Entry] = []
    accepted: list[dict[str, Any]] = []

    for row in load_corpus():
        rid = row["id"]
        entry = Entry(id=rid, exit="quarantined")

        # rung 1: extract and validate
        objects = extract_json_objects(row["response"])
        if not objects:
            code = classify_no_object(row["response"])
            entry.defect_codes = [code]
            if code == "refusal":
                entry.reason = "refusal"
                entries.append(entry)
                continue
            defects: list[dict[str, Any]] = [
                {"path": "<root>", "code": code, "message": "response was cut off",
                 "value": None, "retryable": True}
            ]
            data: dict[str, Any] | None = None
        else:
            data = objects[0]
            record, raw_defects = validate_object(data)
            if record is not None:
                entry.exit, entry.parsed = "strict", True
                accepted.append(record.model_dump(mode="json"))
                entries.append(entry)
                continue
            defects = as_dicts(raw_defects)

        entry.parsed = data is not None
        entry.defect_codes = sorted({d["code"] for d in defects})

        # rung 2: deterministic normalisation
        if data is not None:
            cleaned, applied = normalise(data)
            if applied:
                record, raw_defects = validate_object(cleaned)
                if record is not None:
                    entry.exit = "normalised"
                    entry.normalisations = applied
                    accepted.append(record.model_dump(mode="json"))
                    entries.append(entry)
                    continue
                defects = as_dicts(raw_defects)

        # rung 3: bounded model repair
        if not any(d["retryable"] for d in defects):
            entry.reason = "terminal_defect"
            entries.append(entry)
            continue

        entry.entered_repair = True
        previous_output = row["response"]
        previous_signature: str | None = None
        spent_before = model.approx_tokens()
        # Three ways to stop, kept apart on purpose: 'quarantined' is the rung,
        # and the reason is the operational fact. Collapsing them into one state
        # is how a pipeline stops being explainable.
        reason = "max_attempts"

        for attempt in range(1, max_attempts + 1):
            prompt = render_repair(previous_output, defects)
            if model.approx_tokens() + len(prompt) // 4 > token_budget:
                reason = "budget_exhausted"
                break
            previous_output = model.respond(rid, attempt, prompt)
            entry.attempts = attempt
            record_dict, defects = revalidate(previous_output)
            if record_dict is not None:
                entry.exit = "repaired"
                accepted.append(record_dict)
                break
            signature = defect_signature(defects)
            if signature == previous_signature:
                reason = "no_progress"
                break
            previous_signature = signature

        if entry.exit != "repaired":
            entry.exit, entry.reason = "quarantined", reason
        entry.approx_tokens = model.approx_tokens() - spent_before
        entries.append(entry)

    entries.sort(key=lambda e: e.id)
    return entries, accepted, model


def write_ledger(entries: list[Entry], path: Path = LEDGER) -> None:
    OUT.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for entry in entries:
            fh.write(json.dumps(asdict(entry), sort_keys=True) + "\n")


def exit_counts(entries: list[Entry]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for e in entries:
        counts[e.exit] = counts.get(e.exit, 0) + 1
    return counts


def main() -> int:
    entries, accepted, model = run_pipeline()
    write_ledger(entries)
    counts = exit_counts(entries)

    for e in entries:
        extra = f" attempts={e.attempts}" if e.attempts else ""
        norm = f" via {e.normalisations}" if e.normalisations else ""
        why = f" ({e.reason})" if e.reason else ""
        print(f"  {e.id}  {e.exit:<12}{why}{extra}{norm}")

    total = len(entries)
    summed = " + ".join(f"{k} {v}" for k, v in sorted(counts.items()))
    print(f"\nwrote {LEDGER.name} ({total} lines), {model.calls} model calls")
    print(f"\nCHECK: every record leaves by exactly one named exit -> {summed} = {sum(counts.values())}")
    if sum(counts.values()) != total or total != len(load_corpus()):
        print("FAIL: a record was dropped between the corpus and the ledger")
        return 1
    if len(accepted) != counts.get("strict", 0) + counts.get("normalised", 0) + counts.get("repaired", 0):
        print("FAIL: accepted records do not match the accepting exits")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
