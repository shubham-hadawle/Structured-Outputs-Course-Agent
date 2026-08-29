"""Step 4 - run the whole corpus and read the taxonomy off it, not off memory."""

from __future__ import annotations

from collections import Counter

from step_1_load_corpus import load_corpus
from step_3_contract import Defect, Ticket, evaluate


def classify_corpus() -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for row in load_corpus():
        record, defects, status = evaluate(row["response"])
        results.append(
            {
                "id": row["id"],
                "status": "valid" if record is not None else status,
                "record": record.model_dump(mode="json") if record is not None else None,
                "defects": defects,
            }
        )
    return results


def main() -> int:
    results = classify_corpus()
    valid = [r for r in results if r["record"] is not None]
    failed = [r for r in results if r["record"] is None]

    by_code: Counter[str] = Counter()
    by_path: Counter[str] = Counter()
    records_per_code: Counter[str] = Counter()
    for row in failed:
        defects: list[Defect] = row["defects"]  # type: ignore[assignment]
        for d in defects:
            by_code[d.code] += 1
            by_path[d.path] += 1
        for code in {d.code for d in defects}:
            records_per_code[code] += 1

    print("defect codes (occurrences, and how many records they touched):")
    for code, n in by_code.most_common():
        print(f"  {code:<26} {n:>3}  across {records_per_code[code]} records")

    print("\nfield paths:")
    for path, n in by_path.most_common(8):
        print(f"  {path:<26} {n:>3}")

    retryable = sum(
        1 for r in failed
        if any(d.retryable for d in r["defects"])  # type: ignore[attr-defined]
    )
    print(f"\nfailed records with at least one retryable defect: {retryable}/{len(failed)}")

    print(
        f"\nCHECK: every response is accounted for -> "
        f"{len(valid)} valid + {len(failed)} failed = {len(results)}"
    )
    if len(valid) + len(failed) != len(results) or not results:
        print("FAIL: records fell out of the count")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
