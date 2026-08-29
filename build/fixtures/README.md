# fixtures

`raw_responses.jsonl` is a captured corpus: 40 responses from a model that was asked
to turn a raw support ticket into one JSON object matching the ticket contract used
throughout this course. Each line is `{"id", "ticket", "response"}`, where `response`
is the model's raw output as a string, exactly as it came back — whatever went wrong
went wrong inside that string.

It stands in for a day of real traffic. It is deliberately uneven: most responses are
fine, the failures are not evenly distributed across kinds, and a few are things
nobody would have thought to write a test for.

## What is in it

    22  conform to the contract once you have the object
    18  break it, spread across:
          envelope   fenced block, conversational preamble, trailing commentary
          shape      two objects in one response, a JSON object nested as a string,
                     a response truncated mid-object at the output token limit
          values     enum drift on severity and on category, a currency string where
                     a number belongs, "N/A" where null belongs, a malformed SKU,
                     a summary over the 200 character limit
          keys       a required field missing (twice: once where the ticket does
                     contain the information, once where it genuinely does not),
                     null where an array belongs, an extra invented key
          refusal    one response that is entirely prose, declining to answer

`r036` is the one to read before writing any extraction code. The response has a
preamble *and* a `}` inside a string value, because the ticket quotes a customer
writing `use {handler} }`. A regex that grabs from the first `{` to the last `}`
returns something that parses. A lazy one returns something that also parses, with a
truncated summary. Neither raises.

## repair_responses.jsonl

`{"id", "attempt", "response"}` — what the model returned when it was sent a repair
turn for that record. Lesson two's loop reads these instead of calling an API, keyed
on `(id, attempt)`, so the loop is exercised end to end offline and two runs produce
identical numbers. A key that was never recorded raises rather than returning a
fallback, so the loop cannot silently pass on a turn that was never captured.

## Regenerating this against a live API

Capture, do not synthesise. Send each `ticket` to the extraction prompt with
constrained decoding **off** (that is the point of the corpus — it is what the traffic
looks like when the guarantee is unavailable), and record `response` verbatim
including any preamble, fence, or truncation. Keep `stop_reason` if your provider
returns one; `max_tokens` truncation is a failure mode worth preserving rather than
retrying away at capture time.

Treat this file as versioned. Every number this course prints is computed over it, so
regenerating it invalidates every baseline. If you regenerate, bump a version and
re-baseline deliberately rather than in passing.
