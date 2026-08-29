Your previous response did not satisfy the contract it was asked for.

The original request was:
---
{{original_prompt}}
---

You returned:
---
{{previous_output}}
---

Validation found these defects:
{{defects}}

Fix exactly these defects. Each defect names the field path, the error code, and
what was wrong. Do not rewrite the parts that validated — a repair is not a
second draft, and changing content that was already accepted makes the failure
harder to attribute.

If a defect is caused by the contract asking for something the source material
cannot support, say so in the field it belongs to rather than inventing a value
to make validation pass.

Return exactly one JSON object, no prose around it.
