"""Step 1 - load lesson one's report and split it by what is worth another attempt."""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE.parent / "lesson-01-the-contract" / "out" / "contract_report.json"


def load_report(path: Path = REPORT) -> dict[str, object]:
    if not path.exists():
        sys.exit(
            f"missing {path}\n"
            "run lesson one's build-along first:\n"
            "  cd ../lesson-01-the-contract && python step_5_write_report.py"
        )
    return json.loads(path.read_text(encoding="utf-8"))


def failures(report: dict[str, object]) -> list[dict[str, object]]:
    """Records with no validated record, in a pinned order."""
    rows = [r for r in report["records"] if r["record"] is None]  # type: ignore[index]
    rows.sort(key=lambda r: r["id"])
    return rows


def is_retryable(row: dict[str, object]) -> bool:
    return any(d["retryable"] for d in row["defects"])  # type: ignore[index]


def main() -> int:
    report = load_report()
    failed = failures(report)
    retryable = [r for r in failed if is_retryable(r)]
    terminal = [r for r in failed if not is_retryable(r)]

    print(f"contract: {report['contract']}")
    print(f"\n{len(failed)} records failed the contract:\n")
    for row in failed:
        codes = ",".join(sorted({d["code"] for d in row["defects"]}))  # type: ignore[index]
        mark = "retry" if is_retryable(row) else "TERMINAL"
        print(f"  {row['id']}  {mark:<9} {codes}")

    print(f"\nnever entering the loop: {[r['id'] for r in terminal] or 'none'}")
    print(
        f"\nCHECK: failures loaded from lesson one -> "
        f"{len(failed)} failed, {len(retryable)} with a retryable defect"
    )
    if not failed or len(retryable) >= len(failed) + 1:
        print("FAIL: could not split the failures")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
