"""Step 3 - the model behind the loop, replayed from captured turns.

Swap this class for a real API call and the loop in step 4 does not change. What
it must keep is the raising: a turn that was never recorded is an error, not a
silently invented answer, because otherwise the numbers in step 5 are fiction.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TURNS = HERE.parent / "fixtures" / "repair_responses.jsonl"


class MissingRepairTurn(KeyError):
    """Asked to replay a repair turn that was never captured."""


class RepairModel:
    """Replays captured repair turns, keyed on (record id, attempt number)."""

    def __init__(self, path: Path = TURNS) -> None:
        if not path.exists():
            sys.exit(f"missing repair turns at {path}")
        self._turns: dict[tuple[str, int], str] = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            self._turns[(row["id"], int(row["attempt"]))] = row["response"]
        self.calls = 0
        self.chars_spent = 0

    def respond(self, record_id: str, attempt: int, prompt: str) -> str:
        try:
            response = self._turns[(record_id, attempt)]
        except KeyError as exc:
            raise MissingRepairTurn(
                f"no captured repair turn for {record_id!r} attempt {attempt}; "
                f"re-record it against a live API rather than guessing"
            ) from exc
        self.calls += 1
        self.chars_spent += len(prompt) + len(response)
        return response

    def approx_tokens(self) -> int:
        """A stand-in for a real token count.

        Four characters per token is a rough proxy, good enough to reason about a
        budget and not good enough to bill anyone. In production, count properly -
        the Anthropic API exposes a token counting endpoint for exactly this.
        """
        return self.chars_spent // 4


def main() -> int:
    model = RepairModel()
    print(f"captured repair turns: {len(model._turns)}")
    for key in sorted(model._turns):
        print(f"  {key[0]} attempt {key[1]}")

    ok = model.respond("r011", 1, "…repair prompt…")
    print(f"\n(r011, 1) replayed {len(ok)} chars")

    try:
        model.respond("r011", 7, "…repair prompt…")
    except MissingRepairTurn as exc:
        raised = True
        print(f"(r011, 7) raised: {type(exc).__name__}")
    else:
        raised = False

    print(
        f"\nCHECK: recorded turns replay, unrecorded ones raise -> "
        f"(r011,1) ok, (r011,7) {'raised' if raised else 'DID NOT RAISE'}"
    )
    if not raised:
        print("FAIL: an unrecorded turn must raise rather than return a fallback")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
