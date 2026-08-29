"""Step 3 - join lesson two's ledger to this one and look at what moved.

An aggregate rate cannot tell you which records changed class. This can, and it is
the only thing that catches a change that fixes eight records and breaks three.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "lesson-02-repair-loop" / "out" / "repair_ledger.jsonl"

from step_2_ladder import exit_counts, run_pipeline  # noqa: E402


def load_previous() -> dict[str, str]:
    if not PREVIOUS.exists():
        sys.exit(
            f"missing {PREVIOUS}\n"
            "run lesson two's build-along first:\n"
            "  cd ../lesson-02-repair-loop && python step_4_repair_loop.py"
        )
    exits: dict[str, str] = {}
    for line in PREVIOUS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            exits[row["id"]] = row["exit"]
    return exits


def outcome(entry) -> str:
    """Comparable label: lesson two recorded a stopping reason, not a rung."""
    return entry.reason if entry.exit == "quarantined" else entry.exit


def main() -> int:
    before = load_previous()
    entries, _, _ = run_pipeline()
    after = {e.id: outcome(e) for e in entries}

    print(f"lesson two ledger: {len(before)} records that entered its loop")
    changed = []
    for rid, was in sorted(before.items()):
        now = after[rid]
        if was != now:
            changed.append((rid, was, now))
            print(f"  {rid}: {was} -> {now}")

    before_repaired = sum(1 for v in before.values() if v == "repaired")
    after_repaired = exit_counts(entries).get("repaired", 0)
    print(
        f"\nCHECK: adding the normalisation rung moved exactly the records it should -> "
        f"{len(changed)} changed, repaired {before_repaired} -> {after_repaired}"
    )
    if not changed or any(now != "normalised" for _, _, now in changed):
        print("FAIL: the only class changes should be records the cheap rung intercepted")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
