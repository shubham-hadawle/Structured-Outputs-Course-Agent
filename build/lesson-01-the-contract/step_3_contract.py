"""Step 3 - the contract, and a validation failure that is data rather than an exception."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from step_2_extract_object import classify_no_object, extract_json_objects

SKU_RE = re.compile(r"^SKU-\d{3}$")


class Category(str, Enum):
    billing = "billing"
    bug = "bug"
    feature_request = "feature_request"
    account_access = "account_access"
    other = "other"


class Severity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Sentiment(str, Enum):
    positive = "positive"
    neutral = "neutral"
    negative = "negative"
    unknown = "unknown"


class Ticket(BaseModel):
    """The record we agreed to accept. Closed: no key we did not ask for."""

    model_config = ConfigDict(extra="forbid")

    ticket_id: str = Field(pattern=r"^TCK-\d{4}$")
    category: Category
    severity: Severity
    customer_email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    refund_requested: bool
    refund_amount_usd: float | None = Field(default=None, ge=0)
    product_ids: list[str] = Field(default_factory=list)
    summary: str = Field(max_length=200)
    sentiment: Sentiment
    needs_human: bool


# Defects that another attempt could plausibly fix, given the defect described
# back to the model. `missing` is deliberately here: whether it is fixable
# depends on the source, not on the code, and the loop in lesson two finds that
# out by watching for progress rather than by guessing here.
RETRYABLE_CODES = {
    "enum",
    "missing",
    "extra_forbidden",
    "string_too_long",
    "string_pattern_mismatch",
    "float_parsing",
    "int_parsing",
    "bool_parsing",
    "list_type",
    "string_type",
    "greater_than_equal",
    "truncated_json",
    "multiple_objects",
}


@dataclass(frozen=True)
class Defect:
    path: str
    code: str
    message: str
    value: Any
    retryable: bool

    def line(self) -> str:
        """One rendered line, the shape lesson two sends back to the model."""
        return f"- {self.path}: {self.message} (got {self.value!r}) [{self.code}]"


def _defect(path: str, code: str, message: str, value: Any) -> Defect:
    return Defect(path, code, message, value, code in RETRYABLE_CODES)


def validate_object(data: dict[str, Any]) -> tuple[Ticket | None, list[Defect]]:
    """Either a record, or the reasons there is not one. Never a boolean."""
    try:
        ticket = Ticket.model_validate(data)
    except ValidationError as exc:
        defects = [
            _defect(
                path=".".join(str(p) for p in err["loc"]) or "<root>",
                code=err["type"],
                message=err["msg"],
                value=err.get("input"),
            )
            for err in exc.errors()
        ]
        return None, defects

    bad_skus = [s for s in ticket.product_ids if not SKU_RE.fullmatch(s)]
    if bad_skus:
        return None, [
            _defect("product_ids", "string_pattern_mismatch",
                    "each product id must match SKU-<three digits>", bad_skus)
        ]
    if not ticket.refund_requested and ticket.refund_amount_usd is not None:
        return None, [
            _defect("refund_amount_usd", "invariant",
                    "must be null when refund_requested is false",
                    ticket.refund_amount_usd)
        ]
    return ticket, []


def evaluate(response: str) -> tuple[Ticket | None, list[Defect], str]:
    """Run one raw response through both gates and say where it ended up."""
    objects = extract_json_objects(response)
    if not objects:
        code = classify_no_object(response)
        message = (
            "response was cut off before the object closed"
            if code == "truncated_json"
            else "response contains no JSON object at all"
        )
        return None, [_defect("<root>", code, message, response[:60] + "...")], code

    record, defects = validate_object(objects[0])
    if len(objects) > 1:
        defects = [
            *defects,
            _defect("<root>", "multiple_objects",
                    f"{len(objects)} top-level objects in one response; took the first",
                    len(objects)),
        ]
    if record is not None:
        return record, defects, "valid"
    return None, defects, "invalid"


def main() -> int:
    from step_1_load_corpus import load_corpus

    corpus = {r["id"]: r for r in load_corpus()}
    record, defects, status = evaluate(corpus["r011"]["response"])

    print("r011 - the ticket says production is down; the model answered the question")
    print(f"  status : {status}")
    print(f"  record : {record}")
    for d in defects:
        print(f"  defect : {d.line()}  retryable={d.retryable}")

    ok = (
        record is None
        and len(defects) == 1
        and defects[0].path == "severity"
        and defects[0].code == "enum"
    )
    print(
        f"\nCHECK: r011 produces one defect at severity -> "
        f"{defects[0].code}: {defects[0].value!r}"
    )
    if not ok:
        print("FAIL: expected exactly one enum defect at severity")
        return 1

    valid_record, valid_defects, valid_status = evaluate(corpus["r001"]["response"])
    print(
        f"CHECK: a conforming response yields a record and no defects -> "
        f"{valid_status}, {len(valid_defects)} defects"
    )
    if valid_record is None or valid_defects:
        print("FAIL: r001 should validate cleanly")
        return 1

    print(json.dumps(asdict(defects[0]), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
