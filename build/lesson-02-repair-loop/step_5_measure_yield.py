"""Step 5 - what the loop bought, and the denominator that decides the answer."""

from __future__ import annotations

from step_1_load_failures import failures, load_report
from step_4_repair_loop import repair_all, summarise


def main() -> int:
    report = load_report()
    total = len(report["records"])  # type: ignore[arg-type]
    failed = failures(report)
    strict_valid = total - len(failed)

    results, model, terminal = repair_all()
    counts = summarise(results)
    repaired = counts.get("repaired", 0)
    entered = len(results)
    attempts = sum(len(r.attempts) for r in results)
    after = strict_valid + repaired

    print(f"corpus                     {total}")
    print(f"valid before repair        {strict_valid}  ({strict_valid / total:.1%})")
    print(f"valid after repair         {after}  ({after / total:.1%})")
    print(f"failed strict              {len(failed)}  ({terminal} of them terminal)")
    print(f"entered the loop           {entered}")
    print(f"recovered                  {repaired}")
    print(f"attempts spent             {attempts}  (~{model.approx_tokens()} tokens)")

    print("\nthe same recovery, over three different denominators:")
    print(f"  / corpus    {repaired}/{total}  = {repaired / total:.1%}   <- measures your prompt")
    print(f"  / failures  {repaired}/{len(failed)}  = {repaired / len(failed):.1%}   <- credits the loop for records it never saw")
    print(f"  / entrants  {repaired}/{entered}  = {repaired / entered:.1%}   <- repair yield")

    print(
        f"\nCHECK: repair yield depends on its denominator -> "
        f"{repaired / total:.1%} of corpus, "
        f"{repaired / len(failed):.1%} of failures, "
        f"{repaired / entered:.1%} of entrants"
    )

    accounted = strict_valid + repaired + (entered - repaired) + terminal
    print(
        f"CHECK: every record is still accounted for -> "
        f"{strict_valid} + {repaired} + {entered - repaired} + {terminal} = {accounted}"
    )
    if accounted != total:
        print("FAIL: the exits do not reconcile to the corpus")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
