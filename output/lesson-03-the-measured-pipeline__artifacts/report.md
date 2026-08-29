# Structured extraction pipeline - run report

corpus: 40 captured responses (`build/fixtures/raw_responses.jsonl`)

One record is 2.5% of this corpus, so a difference of two or three
records between two configurations is inside the noise. These figures are exact
for this fixed input; they are not a production baseline.

Rung 0, the constrained call, is not exercised: this corpus was captured with
structured outputs mode off, which is what the traffic looks like when that
guarantee is unavailable. On a constrained path most records would never reach
rung 1 and the rates below would not be comparable to these.

## The five numbers

| metric | value | over |
| --- | --- | --- |
| parse rate | 38/40 (95.0%) | the corpus |
| validity rate | 37/40 (92.5%) | the corpus |
| repair yield | 8/10 (80.0%) | records that reached rung 3 |
| quarantine rate | 3/40 (7.5%) | the corpus |
| attempts per accepted | 13/37 (0.35) | accepted records |

Two of these are not over the corpus. Repair yield counts only the records the
loop was given; attempts per accepted is over what came out, not what went in.

## Contract strength

- required fields: 8
- closed enums: 3
- rejects unknown keys: True

Read these next to the rates above. Loosening the contract improves every rate
on this page while making the pipeline worse, and this block is what makes that
visible.

## Exits

| exit | records |
| --- | --- |
| normalised | 2 |
| quarantined | 3 |
| repaired | 8 |
| strict | 27 |
| **total** | **40** |

Quarantine is a rung, not a reason. Each reason below is a different
operational fact - a refusal, a loop that stopped converging, an attempt cap,
an exhausted budget - and they are deliberately not collapsed into one state.

| quarantine reason | records |
| --- | --- |
| no_progress | 2 |
| refusal | 1 |

## Defect codes seen

| code | records |
| --- | --- |
| missing | 3 |
| enum | 2 |
| float_parsing | 2 |
| extra_forbidden | 2 |
| list_type | 1 |
| string_too_long | 1 |
| string_pattern_mismatch | 1 |
| truncated_json | 1 |
| refusal | 1 |

## What this report does not say

Every number here measures conformance to the contract, not correctness. A
record where the model read a routine billing question and confidently returned
`severity: critical` is schema-perfect, wrong, and counted above as a success.
Measuring that needs labelled data and a different kind of evaluation.
