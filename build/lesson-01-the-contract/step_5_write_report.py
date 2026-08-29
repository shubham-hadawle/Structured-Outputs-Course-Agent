"""Step 5 - write out/contract_report.json, which lesson two consumes."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from step_1_load_corpus import CORPUS
from step_3_contract import Defect
from step_4_classify_corpus import classify_corpus

OUT = Path(__file__).resolve().parent / "out"
REPORT = OUT / "contract_report.json"


def build_report() -> dict[str, object]:
    results = classify_corpus()
    return {
        "corpus": CORPUS.name,
        "contract": "Ticket (extra=forbid, 3 closed enums, 6 required fields)",
        "records": [
            {
                "id": row["id"],
                "status": row["status"],
                "record": row["record"],
                "defects": [asdict(d) for d in row["defects"]],  # type: ignore[arg-type]
            }
            for row in results
        ],
    }


def main() -> int:
    OUT.mkdir(exist_ok=True)
    report = build_report()
    REPORT.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    reloaded = json.loads(REPORT.read_text(encoding="utf-8"))
    records = reloaded["records"]
    valid = sum(1 for r in records if r["record"] is not None)
    print(f"wrote {REPORT.relative_to(REPORT.parent.parent)} ({REPORT.stat().st_size} bytes)")
    print(
        f"CHECK: report written and reloadable -> "
        f"{REPORT.name}, {len(records)} records, {valid} valid"
    )
    if len(records) != 40:
        print("FAIL: expected 40 records in the report")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
