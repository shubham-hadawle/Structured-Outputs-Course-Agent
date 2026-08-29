"""Step 4 - the capstone: five numbers, each next to the denominator it is over."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lesson-01-the-contract"))

from step_3_contract import Category, Severity, Sentiment, Ticket  # noqa: E402

from step_2_ladder import LEDGER, Entry, exit_counts, run_pipeline, write_ledger  # noqa: E402

OUT = HERE / "out"
REPORT = OUT / "report.md"

ACCEPTING = ("strict", "normalised", "repaired")


def contract_strength() -> dict[str, int | bool]:
    required = sum(1 for f in Ticket.model_fields.values() if f.is_required())
    closed = sum(
        1 for f in Ticket.model_fields.values()
        if f.annotation in (Category, Severity, Sentiment)
    )
    return {
        "required_fields": required,
        "closed_enums": closed,
        "rejects_extra_keys": Ticket.model_config.get("extra") == "forbid",
    }


def build_report(entries: list[Entry]) -> str:
    total = len(entries)
    counts = exit_counts(entries)
    accepted = sum(counts.get(e, 0) for e in ACCEPTING)
    parsed = sum(1 for e in entries if e.parsed)
    entered = sum(1 for e in entries if e.entered_repair)
    repaired = counts.get("repaired", 0)
    quarantined = counts.get("quarantined", 0)
    attempts = sum(e.attempts for e in entries)
    strength = contract_strength()

    codes = Counter(code for e in entries for code in e.defect_codes)

    lines = [
        "# Structured extraction pipeline - run report",
        "",
        f"corpus: {total} captured responses (`build/fixtures/raw_responses.jsonl`)",
        "",
        f"One record is {1 / total:.1%} of this corpus, so a difference of two or three",
        "records between two configurations is inside the noise. These figures are exact",
        "for this fixed input; they are not a production baseline.",
        "",
        "Rung 0, the constrained call, is not exercised: this corpus was captured with",
        "structured outputs mode off, which is what the traffic looks like when that",
        "guarantee is unavailable. On a constrained path most records would never reach",
        "rung 1 and the rates below would not be comparable to these.",
        "",
        "## The five numbers",
        "",
        "| metric | value | over |",
        "| --- | --- | --- |",
        f"| parse rate | {parsed}/{total} ({parsed / total:.1%}) | the corpus |",
        f"| validity rate | {accepted}/{total} ({accepted / total:.1%}) | the corpus |",
        f"| repair yield | {repaired}/{entered} ({repaired / entered:.1%}) | records that reached rung 3 |",
        f"| quarantine rate | {quarantined}/{total} ({quarantined / total:.1%}) | the corpus |",
        f"| attempts per accepted | {attempts}/{accepted} ({attempts / accepted:.2f}) | accepted records |",
        "",
        "Two of these are not over the corpus. Repair yield counts only the records the",
        "loop was given; attempts per accepted is over what came out, not what went in.",
        "",
        "## Contract strength",
        "",
        f"- required fields: {strength['required_fields']}",
        f"- closed enums: {strength['closed_enums']}",
        f"- rejects unknown keys: {strength['rejects_extra_keys']}",
        "",
        "Read these next to the rates above. Loosening the contract improves every rate",
        "on this page while making the pipeline worse, and this block is what makes that",
        "visible.",
        "",
        "## Exits",
        "",
        "| exit | records |",
        "| --- | --- |",
    ]
    for name, n in sorted(counts.items()):
        lines.append(f"| {name} | {n} |")
    reasons = Counter(e.reason for e in entries if e.reason)
    lines += [
        f"| **total** | **{sum(counts.values())}** |",
        "",
        "Quarantine is a rung, not a reason. Each reason below is a different",
        "operational fact - a refusal, a loop that stopped converging, an attempt cap,",
        "an exhausted budget - and they are deliberately not collapsed into one state.",
        "",
        "| quarantine reason | records |",
        "| --- | --- |",
        *[f"| {name} | {n} |" for name, n in sorted(reasons.items())],
        "",
        "## Defect codes seen",
        "",
        "| code | records |",
        "| --- | --- |",
    ]
    for code, n in codes.most_common():
        lines.append(f"| {code} | {n} |")
    lines += [
        "",
        "## What this report does not say",
        "",
        "Every number here measures conformance to the contract, not correctness. A",
        "record where the model read a routine billing question and confidently returned",
        "`severity: critical` is schema-perfect, wrong, and counted above as a success.",
        "Measuring that needs labelled data and a different kind of evaluation.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    entries, _, _ = run_pipeline()
    write_ledger(entries)
    OUT.mkdir(exist_ok=True)
    report = build_report(entries)
    REPORT.write_text(report, encoding="utf-8", newline="\n")
    print(report)

    counts = exit_counts(entries)
    accepted = sum(counts.get(e, 0) for e in ACCEPTING)
    entered = sum(1 for e in entries if e.entered_repair)
    print(
        f"CHECK: the five numbers are printed with their denominators -> "
        f"validity {accepted}/{len(entries)}, "
        f"quarantine {counts.get('quarantined', 0)}/{len(entries)}, "
        f"yield {counts.get('repaired', 0)}/{entered}"
    )
    if not REPORT.exists() or "repair yield" not in report:
        print("FAIL: the report is missing")
        return 1
    print(f"wrote {REPORT.name} and {LEDGER.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
