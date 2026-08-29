Build the corpus the learner's pipeline will run against.

The capstone:
{{capstone}}

This corpus stands in for a day of real traffic. The learner points their code at
it, and every failure mode they need to meet is somewhere in here. It must be a
believable capture, not a tidy teaching set: the failures are uneven, some are
boring, and a few are things nobody would think to write a test for.

The extraction task the responses are answers to: a model was asked to turn a
raw customer support ticket into one JSON object with this contract.

  ticket_id          string, matches TCK-\d{4}
  category           one of: billing, bug, feature_request, account_access, other
  severity           one of: low, medium, high, critical
  customer_email     string, contains @
  refund_requested   boolean
  refund_amount_usd  number >= 0, or null when no refund is requested
  product_ids        array of strings, each matching SKU-\d{3}
  summary            string, at most 200 characters
  sentiment          one of: positive, neutral, negative, unknown
  needs_human        boolean

  No other keys are allowed.

Produce 40 records. Each line of the JSONL is an object:

  {"id": "r001", "ticket": "<the raw ticket text, 1-3 sentences>",
   "response": "<the model's raw response text, exactly as it came back>"}

`response` is a **string**, including when it contains JSON. Whatever went wrong
went wrong inside that string.

Distribution, approximately:
- 22 clean and valid.
- 18 broken, spread across these and not evenly: fenced in ```json, a
  conversational preamble before the object, trailing commentary after it,
  an enum value the contract does not allow (`"Urgent"`, `"P1"`, `"billing issue"`),
  a currency string where a number belongs (`"$45.00"`, `"45 USD"`), `"N/A"` or
  `"none"` where null belongs, a required key missing, `null` where an array
  belongs, an extra invented key, a summary well over 200 characters, a malformed
  SKU, two JSON objects in one response, a response truncated mid-object because
  it hit the output token limit, a JSON object embedded as a string inside
  another field, and one response that is entirely prose declining to answer
  because the ticket had no usable information.

Make at least one broken response contain a `}` inside a string value, so that a
regex that grabs from the first `{` to the last `}` produces something subtly
wrong rather than obviously wrong. That case is the whole point of one section.

Ticket text should read like real tickets: typos, missing context, one that is
mostly an angry paragraph, one that is four words.

Return your answer as file blocks in exactly this format:

=== file: fixtures/raw_responses.jsonl ===
```
{"id": "r001", ...}
{"id": "r002", ...}
```

=== file: fixtures/README.md ===
```
<what this corpus is, how it was produced, what the distribution of failures is,
and how a reader would regenerate it against a live API>
```
