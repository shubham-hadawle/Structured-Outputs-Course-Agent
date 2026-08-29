# The contract, not the parse

_You stop treating a successful json.loads() as a successful extraction, and you get a validator that tells you precisely which field broke which rule._

**By the end of this lesson you can:**


- **C1.1** Pull the one JSON object out of a response that is fenced, prefaced, or trailed by commentary, without a regex that a brace inside a string value can fool.
- **C1.2** Turn a failed validation into a list of typed defects, each carrying a field path, an error code, and whether another attempt could plausibly fix it.
- **C1.3** Run the whole corpus through the contract and read off which defect codes actually dominate, rather than the one you happen to remember.

**Build-along:** `Build the contract and the defect report` — consumes nothing yet, only the captured response corpus at build/fixtures/raw_responses.jsonl, produces out/contract_report.json, every response in the corpus classified with its defects (~18 min).

---

### 1.1 Two gates, and only one of them is in your code

`json.loads()` returning a dict tells you exactly one thing: the bytes were syntactically JSON. It says nothing about whether the object in front of you is the record your system agreed to store. Those are two separate gates, and most pipelines only ever build the first.

```python
data = json.loads(raw)                 # gate one: is this JSON?
record = Ticket.model_validate(data)   # gate two: is this the record we agreed on?
```

Four families of defect clear gate one every single day.

**Missing or extra keys.** The model omits `needs_human` because the ticket did not obviously need a human, or it helpfully adds `confidence` because that felt useful.

**Wrong type.** `"refund_amount_usd": "$45.00"` instead of `45.0`. It is a string, which is a perfectly good JSON value, and it is not a number.

**Out-of-domain value.** `"severity": "Urgent"` when the domain is `low`, `medium`, `high`, `critical`. This is enum drift, and it is the most common single defect in most extraction corpora because the model is answering the question rather than picking from your list.

**Broken cross-field invariant.** `refund_requested` is `false` and `refund_amount_usd` is `45.0`. Every field is individually the right type and the record is still incoherent.

None of that is exotic and none of it is the model malfunctioning. Each one is a defensible reading of an instruction you actually wrote.

The reason to name the two gates separately is where each failure surfaces. A parse failure raises `JSONDecodeError` at the call site, with the offending text in your hand and the fix obvious. A contract failure raises nothing at all. It returns a dict. That dict travels, gets logged as a success, and fails later: a `KeyError` three functions downstream, or an insert that succeeds because the column happens to be nullable and now there is a row claiming severity `Urgent` that no dashboard filter will ever match.

You can measure the gap rather than argue about it. Take the corpus of captured responses in `build/fixtures/raw_responses.jsonl`, run `json.loads` over all forty, and count how many succeed. Then run the survivors through a real contract and count again. The difference between those two numbers is what your pipeline is currently writing to your database without noticing.

Gate two has to be an actual object in your code, one that either hands back a validated record or hands back a list of specific reasons it refused. Not a boolean. The rest of this lesson builds that object, and every later lesson is a decision made from the reasons it produces.

<svg viewBox="0 0 720 330" width="720" xmlns="http://www.w3.org/2000/svg" font-family="system-ui, sans-serif" role="img" aria-label="Two gates in series: a parse gate and a contract gate, with an unguarded path between them where parseable but invalid records reach the database.">
  <defs>
    <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="#334155"/>
    </marker>
    <marker id="r" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="#b91c1c"/>
    </marker>
  </defs>

  <path d="M232 66 L232 26 L636 26 L636 62" fill="none" stroke="#b91c1c" stroke-width="2" stroke-dasharray="6 4" marker-end="url(#r)"/>
  <text x="434" y="18" text-anchor="middle" font-size="13" font-weight="600" fill="#b91c1c">the leak: parseable, never checked — no exception, one wrong row</text>

  <rect x="8" y="72" width="104" height="48" rx="6" fill="#f1f5f9" stroke="#94a3b8"/>
  <text x="60" y="94" text-anchor="middle" font-size="13" fill="#0f172a">raw model</text>
  <text x="60" y="110" text-anchor="middle" font-size="13" fill="#0f172a">response</text>

  <rect x="160" y="66" width="144" height="60" rx="6" fill="#ffffff" stroke="#334155" stroke-width="2"/>
  <text x="232" y="90" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">GATE 1 · parse</text>
  <text x="232" y="110" text-anchor="middle" font-size="12.5" fill="#475569">json.loads() — is it JSON?</text>

  <rect x="352" y="66" width="164" height="60" rx="6" fill="#ffffff" stroke="#334155" stroke-width="2"/>
  <text x="434" y="90" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">GATE 2 · contract</text>
  <text x="434" y="110" text-anchor="middle" font-size="12.5" fill="#475569">model_validate() — is it ours?</text>

  <rect x="564" y="72" width="146" height="48" rx="6" fill="#ecfdf5" stroke="#059669"/>
  <text x="637" y="94" text-anchor="middle" font-size="13" fill="#065f46">validated record</text>
  <text x="637" y="110" text-anchor="middle" font-size="13" fill="#065f46">→ database</text>

  <line x1="112" y1="96" x2="154" y2="96" stroke="#334155" stroke-width="2" marker-end="url(#a)"/>
  <line x1="304" y1="96" x2="346" y2="96" stroke="#334155" stroke-width="2" marker-end="url(#a)"/>
  <line x1="516" y1="96" x2="558" y2="96" stroke="#334155" stroke-width="2" marker-end="url(#a)"/>

  <line x1="232" y1="126" x2="232" y2="178" stroke="#b91c1c" stroke-width="2" marker-end="url(#r)"/>
  <text x="232" y="198" text-anchor="middle" font-size="12.5" font-weight="600" fill="#b91c1c">JSONDecodeError</text>
  <text x="232" y="215" text-anchor="middle" font-size="12" fill="#64748b">loud, at the call site,</text>
  <text x="232" y="231" text-anchor="middle" font-size="12" fill="#64748b">with the bad text in hand</text>

  <line x1="434" y1="126" x2="434" y2="178" stroke="#b91c1c" stroke-width="2" marker-end="url(#r)"/>
  <text x="434" y="198" text-anchor="middle" font-size="12.5" font-weight="600" fill="#b91c1c">typed defects</text>
  <text x="434" y="215" text-anchor="middle" font-size="12" fill="#64748b">missing / extra key · wrong type</text>
  <text x="434" y="231" text-anchor="middle" font-size="12" fill="#64748b">enum drift · broken invariant</text>

  <line x1="150" y1="262" x2="700" y2="262" stroke="#e2e8f0" stroke-width="1"/>
  <text x="150" y="286" font-size="12.5" fill="#475569">Most pipelines build gate 1 and stop. Everything this course is about lives in the gap:</text>
  <text x="150" y="304" font-size="12.5" fill="#475569">gate 2 does not raise — it returns a dict, and the failure surfaces somewhere else entirely.</text>
  <text x="150" y="322" font-size="12.5" fill="#0f172a" font-weight="600">Put a finger on where your own pipeline stops.</text>
</svg>

### 1.2 Turn on the constraint before you build the workaround

Before writing a single line of repair logic, check whether your provider will simply refuse to emit non-conforming JSON. On the Anthropic Messages API that is structured outputs mode: pass `output_config={"format": {"type": "json_schema", "schema": {...}}}` and the first text block of the response is guaranteed to be JSON matching that schema. The Python SDK wraps it — `client.messages.parse(..., output_format=Ticket)` hands you `response.parsed_output` as a validated Pydantic instance. For values the model produces while calling a tool, the equivalent is strict tool use: `"strict": True` on the tool definition, which requires your `input_schema` to carry `required` and `additionalProperties: false`.

Turn it on. It is free, it is one parameter, and it deletes the entire syntactic half of this problem: no fences, no preamble, no missing keys, no `"Urgent"` where an enum was declared. Under constrained decoding the sampler is prevented from emitting a token that would violate the grammar derived from your schema, so those defects cannot occur rather than occurring rarely.

Then understand precisely what you still do not have, because this is where people stop reading and get hurt.

**Schema-valid is not correct.** The grammar constrains shape, not judgment. `"severity": "low"` on a ticket describing a total outage passes every check you can express in JSON Schema. Constrained decoding moves your failures from parse errors to wrong answers, which are harder to see.

**Invariants across fields mostly do not fit.** `refund_amount_usd` must be null unless `refund_requested` is true. You can sometimes contort that into a schema; usually you will not, and it stays your job.

**The response can still be cut off.** Hitting the output limit gives you `stop_reason: "max_tokens"` and a truncated body. The guarantee is about what the model emits, not about it finishing.

**The model can decline.** `stop_reason: "refusal"` means there is no record at all. Check `stop_reason` before you read `content`, on every call.

**It is not portable.** A local model behind an OpenAI-compatible endpoint, an older model, a provider without constrained decoding, or a batch job that predates the flag all give you nothing. Some features are mutually exclusive too — citations and `output_config.format` cannot be combined.

So the validator does not disappear; its job shrinks and sharpens. It stops catching typos and starts catching truncation, refusals, invariant breaches, and everything that arrives from a path where the constraint was not available. The corpus this course runs against was captured without constrained decoding on purpose: it is what the same traffic looks like the day you have to read it from somewhere that cannot offer you the guarantee.

### 1.3 Getting the object out of the envelope

When the constraint from the last section is not available, the response arrives inside an envelope: a fenced code block tagged json, a sentence of throat-clearing, a closing offer to help further. The object is in there. Getting it out is where almost everyone reaches for the same regex.

```python
match = re.search(r"\{.*\}", raw, re.DOTALL)   # do not ship this
```

This works until it does not, and the corpus shows exactly how. Greedy, it spans from the first `{` to the last `}`. On `r028`, where the model returned two objects because the customer raised two issues, that span covers both and dies with `Extra data`. Make it lazy and it stops at the first `}` it meets. On `r036`, whose ticket quotes a customer writing `use {handler} }`, that brace sits inside a string value and the span dies with `Unterminated string`.

So far, so loud. The trouble is that each pattern works on the record the other one fails. Greedy reads `r036` perfectly. Lazy reads `r028` — and returns the first of the two objects, silently, with the customer's second issue discarded and nothing anywhere saying so. There is no third pattern that is right on both, because which behaviour is correct depends entirely on data you do not control.

The mistake is treating this as pattern matching. It is parsing. JSON is not a regular language; you cannot find the end of a JSON value with a regular expression, because you have to track nesting and string state to know which `}` is the closing one. Something already does that correctly, and it ships with Python.

`json.JSONDecoder().raw_decode(text, idx)` parses one JSON value starting at `idx` and returns the value along with the index where it ended. It stops at the end of the value and ignores whatever follows. So: find candidate start positions, and let the decoder decide where each value ends.

```python
decoder = json.JSONDecoder()
for m in re.finditer(r"[{\[]", text):
    try:
        value, end = decoder.raw_decode(text[m.start():])
    except json.JSONDecodeError:
        continue
    return value, m.start(), m.start() + end
```

The regex here only proposes starting points; it never decides where anything ends. A brace inside a string is proposed, fails to decode, and is skipped.

That leaves a policy question the regex was hiding from you: what if two objects decode? Returning the first is a choice. So is refusing. Both are defensible; silently concatenating them is not. Make it explicit, because "the model returned two objects" is a defect worth counting separately in the next section — it usually means your prompt asked for one thing in a way that reads like two.

Strip fences first if you like; it makes logs readable. It is not what makes this correct.

### 1.4 A defect is data, not an exception

`Ticket.model_validate(data)` raises `ValidationError` when the object does not conform. The instinct is to catch it, log `str(exc)`, and move on. That throws away the only structured thing in the entire failure path.

Pydantic already gives you the structure. `exc.errors()` returns a list of dicts, one per violated rule, each carrying `loc` (a tuple naming the exact field path, `("product_ids", 2)` for the third element of a list), `type` (a stable machine-readable code like `missing`, `int_parsing`, `enum`, `string_too_long`), `msg`, and `input` (the value that broke). One response can produce several. That list is your defect record; all you have to do is stop flattening it into a string.

```python
@dataclass(frozen=True)
class Defect:
    path: str        # "refund_amount_usd"
    code: str        # "float_parsing"
    message: str
    value: object
    retryable: bool
```

The `retryable` verdict is the field that does not come for free, and it is the one everything downstream turns on. It answers a narrow question: could another attempt, given this defect described back to the model, plausibly produce a conforming value? An enum drift (`"Urgent"` where `high` was required) is retryable — the information is present, the model picked a word outside your domain. A `string_too_long` summary is retryable; ask for 200 characters and you get 200 characters. A `missing` field for information that is genuinely absent from the source ticket is not retryable, and neither is a `float_parsing` failure on a field the source never contained. Retrying those buys nothing but latency and tokens, which is the trap the next lesson is about.

Deciding this per defect code, once, in a table you can read, beats deciding it implicitly inside an exception handler. It is also the first place a contract bug becomes visible: if `missing` on a particular field dominates your terminal defects, the model is not failing, your schema is wrong to require that field.

The reason to make defects data rather than exceptions is that every consumer needs to branch on which rule broke, not on the fact that something did. The repair prompt in lesson two is built by rendering this list. The escalation ladder in lesson three routes on `retryable`. The report counts by `code`. A caught exception with the details melted into a message string forces all three of those consumers to re-parse English, and they will each do it slightly differently.

Return `list[Defect]` and a `record` that is either the validated object or `None`. Never a bare boolean, and never just the exception.

### 1.5 Read the corpus, not the anecdote

Everyone working on an extraction pipeline has a favourite failure. It is usually the one that woke them up, or the one a colleague pasted into Slack with three question marks. It is almost never the one that dominates the run.

Now that a failed validation leaves behind a list of typed defects, you can stop guessing. Run the whole corpus, keep every defect, and count.

```python
Counter(d.code for r in results for d in r.defects).most_common()
```

Two aggregations are worth having and they answer different questions. Counting by `code` tells you which rule is being broken and therefore what kind of fix applies: enum drift wants a prompt that lists the allowed values, `string_too_long` wants an explicit character limit, `missing` wants a conversation about whether the field should be required at all. Counting by `path` tells you which field is expensive, which is what you take to whoever owns the schema. The two rankings rarely agree, and the disagreement is informative: a single field producing three different defect codes is a field whose definition is unclear to the model.

Count records, not defects, when you want a rate. One catastrophically bad response can carry six defects and make a code look endemic when it appeared once. Report both: `enum` appeared 9 times across 7 of 40 records is a sentence you can act on. `enum: 9` is not.

The reason to do this before touching anything is that the corpus decides your work order, and the ordering is the whole payoff. Fixing the defect that affects fourteen records is worth doing before the one that affects one, and without the count those two look identical from inside the incident that produced the anecdote. It also protects you from the more expensive mistake: spending a week on a repair loop for a defect class that a two-line change to the schema would have eliminated entirely.

Hold the corpus fixed. The moment you regenerate it, you are comparing two different populations and every number you produce is uninterpretable. A corpus is a fixture: check it into the repository, treat changing it as a deliberate versioned event, and re-baseline when you do.

This taxonomy is also the direct input to the next lesson. The split you make between retryable and terminal defects should be argued from these counts, because that is what tells you the ceiling on what any repair loop can possibly buy you. If eighty percent of your defects are terminal, a repair loop is not your next piece of work.

---

## Build-along: Build the contract and the defect report

Five steps, about eighteen minutes. Each one runs on its own from inside
`build/lesson-01-the-contract/`, prints a `CHECK:` line you can read, and exits
non-zero if the claim it makes turns out to be false. Later steps import earlier
ones, so run them in order the first time.

At the end you have `out/contract_report.json`: every response in the corpus,
classified, with its defects. Lesson two consumes that file.

### Step 1 — see the gap

    python step_1_load_corpus.py

Loads the 40 captured responses and does the thing everyone does first: calls
`json.loads` straight off the wire. It prints the decoder error for every
response that fails, then:

    CHECK: naive json.loads parses raw responses -> 33/40 (82.5%)

Seven responses do not survive a bare parse. Read the errors: `Expecting value`
is a preamble, `Extra data` is trailing commentary or a second object,
`Unterminated string` is truncation. Three different problems that a single
`try/except JSONDecodeError` would have flattened into one.

### Step 2 — get the object out of the envelope

    python step_2_extract_object.py

Adds `extract_json_objects`, which scans for candidate opening braces and lets
`json.JSONDecoder().raw_decode` decide where each value ends. It keeps only
top-level objects, so an array nested inside a truncated response is not mistaken
for the record.

    CHECK: envelope-safe extraction recovers an object -> 38/40 (95.0%)

The two it does not recover are the ones where there is genuinely no object: a
response truncated at the output token limit, and a response that is entirely
prose declining to answer. Those are different failures and the step labels them
differently, which matters in lesson two — one is worth another attempt and one
is not.

Then it runs the regex everyone reaches for against two records, and this is the
part worth sitting with:

    CHECK: no single regex reads both records -> lazy on r036 fails, greedy on r028 fails
    CHECK: and where lazy does parse r028 it drops data silently -> returned 1 of 2 objects, no error

`r036` quotes a customer writing `use {handler} }`, so the lazy pattern stops on a
brace inside a string value. `r028` holds two objects, so the greedy pattern runs
past the end of the first one. Each pattern handles the record the other one fails,
and there is no third pattern that handles both. The case where lazy *succeeds* on
`r028` is the dangerous one: it returns the first object, discards the customer's
second issue, and raises nothing at all.

### Step 3 — write the contract down

    python step_3_contract.py

`Ticket` is a Pydantic model with `extra="forbid"`, closed enums for `category`,
`severity` and `sentiment`, patterns on `ticket_id` and every SKU, and a
`refund_amount_usd` that is optional and non-negative. `validate_object` returns
`(record, defects)` — never a boolean, never a raised exception.

It validates `r011`, where the model answered the severity question rather than
picking from the list:

    CHECK: r011 produces one defect at severity -> enum: 'Urgent'

One defect, one path, one code. That triple is what lesson two sends back to the
model and what lesson three counts.

### Step 4 — classify the whole corpus

    python step_4_classify_corpus.py

Runs extraction and validation over all 40, assigns every response a status —
`valid`, `invalid`, `truncated_json` or `refusal` — and prints two rankings:
defect codes, and the field paths they landed on. The two rankings disagree, and
the disagreement is the interesting part.

    CHECK: every response is accounted for -> 27 valid + 13 failed = 40

That reconciliation is the assertion to keep. A record that falls out of the
count without being counted is the failure mode none of the later rates can see.

### Step 5 — write the artifact lesson two consumes

    python step_5_write_report.py

Serialises everything to `out/contract_report.json`: the corpus id, each record's
status, its defects with `path`, `code`, `message`, `value` and `retryable`, and
the validated record where there is one.

    CHECK: report written and reloadable -> out/contract_report.json, 40 records, 27 valid

Open it. Every decision the next two lessons make is made from this file, and
nothing in it is a summary — it is the defects themselves.
