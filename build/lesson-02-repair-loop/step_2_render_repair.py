"""Step 2 - build the repair turn: contract, previous output, rendered defects."""

from __future__ import annotations

import hashlib
from typing import Any

from step_1_load_failures import failures, load_report

CONTRACT = """ticket_id          string matching TCK-<four digits>
category           one of: billing, bug, feature_request, account_access, other
severity           one of: low, medium, high, critical
customer_email     string containing @
refund_requested   boolean
refund_amount_usd  number >= 0, or null when no refund is requested
product_ids        array of strings matching SKU-<three digits>
summary            string, at most 200 characters
sentiment          one of: positive, neutral, negative, unknown
needs_human        boolean
No other keys are allowed."""


def defect_line(defect: dict[str, Any]) -> str:
    """Field, rule, observed value. All three, or the model is guessing."""
    return f"- {defect['path']}: {defect['message']} (got {defect['value']!r})"


def defect_signature(defects: list[dict[str, Any]]) -> str:
    """Stable hash of (path, code) pairs, used to detect a loop going nowhere."""
    pairs = sorted(f"{d['path']}|{d['code']}" for d in defects)
    return hashlib.sha256("\n".join(pairs).encode("utf-8")).hexdigest()[:12]


def render_repair(previous_output: str, defects: list[dict[str, Any]]) -> str:
    return f"""The JSON object you returned did not satisfy the contract.

The contract:
{CONTRACT}

You returned:
---
{previous_output}
---

Validation found these defects:
{chr(10).join(defect_line(d) for d in defects)}

Fix exactly these defects and leave every other field byte-identical. This is a
repair, not a second draft: changing a field that already validated makes the next
failure impossible to attribute.

If a defect exists because the source ticket genuinely does not contain the
information, say so rather than inventing a value that satisfies the contract.

Return one JSON object and nothing else."""


def main() -> int:
    rows = {r["id"]: r for r in failures(load_report())}
    row = rows["r011"]
    defects: list[dict[str, Any]] = row["defects"]  # type: ignore[assignment]

    message = render_repair('{"severity": "Urgent", ...}', defects)
    print(message)
    print(f"\ndefect signature: {defect_signature(defects)}")

    rendered = defect_line(defects[0])
    names_field = "severity" in rendered
    names_rule = "low" in rendered and "critical" in rendered
    names_value = "Urgent" in rendered
    print(
        f"\nCHECK: the repair message names field, rule and value -> "
        f"{defects[0]['path']} / {defects[0]['code']} / {defects[0]['value']!r}"
    )
    if not (names_field and names_rule and names_value):
        print("FAIL: a repair line must carry the field, the rule and the value")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
