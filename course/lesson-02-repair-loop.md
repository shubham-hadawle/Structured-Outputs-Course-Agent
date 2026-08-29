# Repair on purpose

_You replace the retry that resends the same prompt with a repair turn that names the field, the rule and the value, and you can show what it bought you._

**By the end of this lesson you can:**


- **C2.1** Build a repair message out of a defect list that names the field, the rule it broke and the value it broke on, and measure what it does to the valid rate on the same corpus.
- **C2.2** Classify a defect as retryable or terminal and stop the loop on terminal defects instead of spending another attempt on a failure that cannot move.

**Assumes you have already:** turn a validation failure into a typed defect record with a field path and an error code; extract a single JSON value from a response that is wrapped in prose or fences.

**Build-along:** `Add a bounded, defect-driven repair loop` — consumes ../lesson-01-the-contract/out/contract_report.json, produces out/repair_ledger.jsonl, one line per record recording every attempt and its outcome (~18 min).

---

### 2.1 What a repair turn has to contain

A retry resends the prompt. A repair turn sends something the first call never had: what went wrong. That is the entire difference, and it is why one of them moves the valid rate and the other moves the bill.

Three things go into the repair turn.

**The original request**, so the model still knows the task and the contract. Include the schema again. Dropping it to save tokens produces a model that fixes the field you complained about and drifts on a different one.

**The previous output, verbatim.** Not a summary of it. The model is editing a specific artifact, and it needs the bytes. Note that on current Claude models you cannot put this back as an assistant prefill — prefilled assistant turns are rejected with a 400 on the Opus 5, Sonnet 5, and 4.6-and-later families — so the previous output goes inside your user message, clearly delimited.

**The defects, rendered.** This is the part people get wrong by being vague. "The JSON was invalid" is the same information as the exception you already had. Render each defect as the field path, the rule it broke, and the value it broke on:

```
- severity: "Urgent" is not one of low, medium, high, critical  (enum)
- refund_amount_usd: expected a number, got "$45.00"            (float_parsing)
- summary: 247 characters, limit is 200                         (string_too_long)
```

Every line names a field, a constraint, and an observed value. A model can act on that without inferring anything. Two of those three come straight out of the `Defect` records from lesson one; you are formatting data you already have.

Then constrain the edit. The instruction that matters is *fix exactly these defects and leave everything else unchanged*. Without it you get a second draft: the enum is fixed, and `summary` has been rewritten to something also acceptable but different. That is not fatal, but it destroys attribution — when the second attempt fails on a new field you cannot tell whether your repair prompt caused it. Narrow repairs fail in ways you can read.

One more instruction earns its place: if a defect exists because the source genuinely lacks the information, say so rather than inventing a value that satisfies the schema. Without it, a `missing` defect on a field the ticket never mentioned reliably comes back filled with something plausible and wrong. You asked for schema conformance and you will get it, including when the honest answer was that the data is not there.

### 2.2 Retryable and terminal are different failures

The `retryable` flag from lesson one was a per-defect-code guess. Now it has to hold up against a running loop, because it is the flag that decides whether an attempt is spent or saved.

A defect is retryable when the information needed to satisfy the rule is present in the source and the model simply produced a value outside the contract. Enum drift is the clean case: the ticket says the customer cannot log in at all, the model wrote `"Urgent"`, your domain is `low, medium, high, critical`. Everything needed is there. Tell it the allowed values and it lands. Same for a summary over the character limit, a currency string where a number belongs, a malformed SKU that appears correctly in the ticket text.

A defect is terminal when no number of attempts can help, and there are three distinct reasons for that.

**The information is absent.** The contract requires `customer_email` and the ticket was submitted through a widget that did not capture one. Every attempt will either fail identically or invent an address, and the second outcome is worse than the first.

**The contract is wrong.** This is the uncomfortable one. If `missing` on the same field dominates your terminal defects, the model is not failing — you made a field required that your source frequently does not contain. The fix is `Optional` and an explicit `unknown` member in the enum, not a better prompt. A repair loop applied here converts a schema bug into a recurring cost, and it will do that quietly for as long as you let it.

**The model declined.** `stop_reason: "refusal"` means there is no output to repair. Retrying an identical request is the one case where you can be confident nothing changes.

There is a fourth signal you can only see from inside the loop, and it is worth more than the table: **no progress**. Hash the sorted list of `(path, code)` pairs into a defect signature after each attempt. If attempt two produces the same signature as attempt one, the loop is not converging, and attempt three will not either. Stop on repeat, whatever the table said. This catches cases your static classification got wrong, which is most of the interesting ones.

Terminal does not mean discard. It means stop spending attempts and route the record somewhere a human or a different process will see it — a quarantine table, a dead-letter queue, whatever your stack calls it. The next lesson turns that route into a counted exit. A record silently dropped because it was hard is the failure mode all of this exists to prevent.

<svg viewBox="0 0 720 392" width="720" xmlns="http://www.w3.org/2000/svg" font-family="system-ui, sans-serif" role="img" aria-label="Repair loop state machine with one accepting exit and three distinct stopping exits: terminal defect, max attempts, and budget exhausted.">
  <defs>
    <marker id="b" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="#334155"/>
    </marker>
    <marker id="q" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="#b45309"/>
    </marker>
  </defs>

  <rect x="14" y="64" width="100" height="44" rx="6" fill="#f1f5f9" stroke="#94a3b8"/>
  <text x="64" y="83" text-anchor="middle" font-size="12.5" fill="#0f172a">model</text>
  <text x="64" y="99" text-anchor="middle" font-size="12.5" fill="#0f172a">response</text>

  <rect x="150" y="58" width="150" height="56" rx="6" fill="#ffffff" stroke="#334155" stroke-width="2"/>
  <text x="225" y="82" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">validate</text>
  <text x="225" y="100" text-anchor="middle" font-size="12" fill="#475569">against the contract</text>

  <rect x="545" y="58" width="165" height="56" rx="6" fill="#ecfdf5" stroke="#059669" stroke-width="2"/>
  <text x="627" y="82" text-anchor="middle" font-size="13" font-weight="700" fill="#065f46">ACCEPTED</text>
  <text x="627" y="100" text-anchor="middle" font-size="12" fill="#047857">the only success exit</text>

  <rect x="150" y="158" width="150" height="56" rx="6" fill="#ffffff" stroke="#334155" stroke-width="2"/>
  <text x="225" y="182" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">classify defects</text>
  <text x="225" y="200" text-anchor="middle" font-size="12" fill="#475569">retryable or terminal?</text>

  <rect x="380" y="158" width="160" height="56" rx="6" fill="#ffffff" stroke="#334155" stroke-width="2"/>
  <text x="460" y="180" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">check the bounds</text>
  <text x="460" y="198" text-anchor="middle" font-size="11.5" fill="#475569">attempts · budget · signature</text>

  <rect x="380" y="278" width="160" height="56" rx="6" fill="#eff6ff" stroke="#1d4ed8" stroke-width="2"/>
  <text x="460" y="300" text-anchor="middle" font-size="13" font-weight="700" fill="#1e3a8a">repair turn</text>
  <text x="460" y="318" text-anchor="middle" font-size="11.5" fill="#1e40af">prior output + defect lines</text>

  <rect x="150" y="258" width="150" height="48" rx="6" fill="#fffbeb" stroke="#b45309"/>
  <text x="225" y="278" text-anchor="middle" font-size="12" font-weight="700" fill="#92400e">QUARANTINE</text>
  <text x="225" y="295" text-anchor="middle" font-size="11.5" fill="#92400e">terminal_defect</text>

  <rect x="560" y="150" width="150" height="44" rx="6" fill="#fffbeb" stroke="#b45309"/>
  <text x="635" y="168" text-anchor="middle" font-size="12" font-weight="700" fill="#92400e">QUARANTINE</text>
  <text x="635" y="184" text-anchor="middle" font-size="11.5" fill="#92400e">max_attempts</text>

  <rect x="560" y="212" width="150" height="44" rx="6" fill="#fffbeb" stroke="#b45309"/>
  <text x="635" y="230" text-anchor="middle" font-size="12" font-weight="700" fill="#92400e">QUARANTINE</text>
  <text x="635" y="246" text-anchor="middle" font-size="11.5" fill="#92400e">budget_exhausted</text>

  <line x1="114" y1="86" x2="144" y2="86" stroke="#334155" stroke-width="2" marker-end="url(#b)"/>
  <line x1="300" y1="86" x2="539" y2="86" stroke="#059669" stroke-width="2" marker-end="url(#b)"/>
  <text x="420" y="78" text-anchor="middle" font-size="12" font-weight="600" fill="#047857">no defects</text>

  <line x1="225" y1="114" x2="225" y2="152" stroke="#334155" stroke-width="2" marker-end="url(#b)"/>
  <text x="233" y="140" font-size="12" fill="#475569">defects</text>

  <line x1="225" y1="214" x2="225" y2="252" stroke="#b45309" stroke-width="2" marker-end="url(#q)"/>
  <text x="233" y="240" font-size="12" font-weight="600" fill="#92400e">terminal</text>

  <line x1="300" y1="186" x2="374" y2="186" stroke="#334155" stroke-width="2" marker-end="url(#b)"/>
  <text x="337" y="178" text-anchor="middle" font-size="11.5" fill="#475569">retryable</text>

  <line x1="540" y1="176" x2="554" y2="172" stroke="#b45309" stroke-width="2" marker-end="url(#q)"/>
  <line x1="540" y1="196" x2="554" y2="234" stroke="#b45309" stroke-width="2" marker-end="url(#q)"/>

  <line x1="460" y1="214" x2="460" y2="272" stroke="#334155" stroke-width="2" marker-end="url(#b)"/>
  <text x="468" y="248" font-size="12" fill="#475569">within bounds</text>

  <path d="M460 334 L460 364 L126 364 L126 40 L219 40 L219 52" fill="none" stroke="#1d4ed8" stroke-width="2" stroke-dasharray="5 4" marker-end="url(#b)"/>
  <text x="300" y="32" font-size="12" font-weight="600" fill="#1e40af">attempt += 1 — the defect list travels back with the prompt</text>

  <text x="150" y="384" font-size="12" fill="#b91c1c" font-weight="600">Three stopping exits, not one. Collapsing them into `failed` is what makes a pipeline unexplainable.</text>
</svg>

### 2.3 Bounding the loop before it bounds you

A repair loop with a terminal check and no other bound is still unbounded, because the interesting failures are the ones your classification did not anticipate. Three bounds, and they fail differently, so you need all three.

**An attempt cap.** Two repair attempts is the usual right answer, and you should verify it rather than inherit it. Instrument attempts-to-success on your own corpus and look at where the marginal yield goes. The shape is consistent across extraction workloads: the first repair recovers most of what is recoverable, the second recovers a thin tail, and the third almost exclusively spends money on records that were terminal all along. Set the cap where your curve flattens, then leave it.

**A token budget.** Not per call — per batch. This is the bound people skip, and it is the one that produces the incident. Notice the shape of the cost: a repair turn resends the original prompt, plus the schema, plus the previous output, plus the defects. Repair calls are *more* expensive than the call that failed, often close to double. A batch where 30% of records need two repairs does not cost 30% more than the clean run; work it out for your own numbers before someone else does. Give the run a total token allowance, decrement it as you go, and stop escalating when it is gone.

**A wall-clock bound**, if anything downstream is waiting. Three sequential model calls per record is three round trips of latency, and a queue that was keeping up at one call per record will not be at three.

Each bound needs its own exit reason. `budget_exhausted` and `max_attempts` and `terminal_defect` are three different operational facts: the first says provision more, the second says your cap or your prompt is wrong, the third says look at your schema. Collapsing them into a single `failed` state is how a pipeline becomes unexplainable.

One thing to get right before you scale this: repair must be idempotent at the record level. The loop retries, and a retry that partially wrote is a duplicate. Do the writing once, after the record has been accepted or exhausted — never inside the loop body. If your sink is not transactional, key the write on the record id so a replay overwrites rather than appends.

Bounds are also what make the whole thing measurable. A loop that can run forever has no cost per accepted record, because the denominator is not fixed. Every number in the next lesson depends on this loop reliably stopping.

### 2.4 Prove the loop was worth adding

You have built a thing that costs money on every failure. The claim that it works has to be a number, on a corpus you did not change, that someone else can reproduce.

The number is **repair yield**: of the records the loop was actually given, what fraction did it recover?

```python
yield_ = repaired_accepted / entered_repair       # not / strict_failed, not / total
```

The denominator is where this goes wrong, and it goes wrong in the flattering direction. On the corpus this course runs against, one loop recovers ten records, and that single fact can be reported three ways. Over the whole corpus: 10/40, 25.0% — which measures your prompt, because the records that passed first time were never the loop's to win. Over everything that failed strict validation: 10/13, 76.9% — better, and still wrong, because one of those thirteen was a refusal that was classified terminal and never entered the loop at all. Over the twelve records the loop actually received: 10/12, 83.3%. Only the last one is repair yield. The other two are answers to questions nobody asked.

Run the corpus with repair disabled, then enabled, and put the two side by side. Valid rate before and after is the headline; repair yield explains it; attempts spent tells you what it cost. Three numbers from one fixed input, and the loop is either defensible or it is not:

```
strict only:   27/40 valid (67.5%)
with repair:   37/40 valid (92.5%)   yield 10/12 (83.3%), 15 attempts spent
```

Attempts spent is the one people leave out, and it is the one that gets asked about. Fifteen extra model calls to gain ten records is a real trade with a real price attached. It might well be excellent — ten records that would otherwise be quarantined and handled by a person usually is — but state it, because the alternative is finding out during a cost review, from someone who worked it out before you did.

Two guardrails on the comparison. Hold the corpus identical between the two runs; if you regenerated it, you measured two different populations and the delta means nothing. And if the underlying model responses are sampled rather than fixed, run each configuration more than once, because a swing of a couple of records on a 40-record corpus is well inside the noise. The next lesson makes both of those constraints structural rather than a matter of remembering.

A repair loop that cannot show its yield is indistinguishable from a retry with extra steps, and it costs more.

---

## Build-along: Add a bounded, defect-driven repair loop

Five steps, about eighteen minutes, run from inside `build/lesson-02-repair-loop/`.
This lesson consumes `../lesson-01-the-contract/out/contract_report.json`, so run
lesson one's build-along first — step 1 will tell you plainly if you have not.

At the end you have `out/repair_ledger.jsonl`: one line per record that entered the
loop, every attempt it took, and the exit it left by. Lesson three consumes it.

### Step 1 — take delivery of the defects

    python step_1_load_failures.py

Reads the report and splits the failures by whether anything in them is worth
another attempt.

    CHECK: failures loaded from lesson one -> 13 failed, 12 with a retryable defect

The one with nothing retryable is `r034`, the response that was entirely prose
declining to answer. It never enters the loop. That is a decision made once, here,
rather than a model call spent finding out.

### Step 2 — write the repair turn

    python step_2_render_repair.py

`render_repair` builds the message from three things: the contract, the previous
output verbatim, and one rendered line per defect naming the field, the rule and
the observed value. It prints the message it would send for `r011`.

    CHECK: the repair message names field, rule and value -> severity / enum / 'Urgent'

Read the message it prints. Everything in it came out of the `Defect` records from
lesson one; nothing was re-derived from an exception string.

### Step 3 — the model, offline

    python step_3_repair_model.py

The repair turns were captured once and live in `../fixtures/repair_responses.jsonl`,
keyed on `(id, attempt)`. `RepairModel.respond` serves them and **raises** on a key
that was never recorded, rather than returning a fallback.

    CHECK: recorded turns replay, unrecorded ones raise -> (r011,1) ok, (r011,7) raised

That refusal to invent is the whole reason the numbers in step 5 are reproducible.
Swap this class for a real API call and nothing else in the loop changes.

### Step 4 — the loop, with its bounds

    python step_4_repair_loop.py

Three bounds, three distinct exits: `max_attempts`, `budget_exhausted`, and
`no_progress` — which fires when an attempt comes back with the same defect
signature as the one before it, meaning the loop is not converging whatever the
static classification said.

    CHECK: the loop stops for a named reason every time -> repaired 10, no_progress 2, terminal 1

Two records exit on `no_progress`: `r032`, where the model keeps nesting the object
inside a string, and `r038`, where the ticket is four words long and simply does not
contain the email address the contract requires. Both come back on the second attempt
with a defect signature identical to the first, so the loop stops rather than spending
a third.

Note that `r038` carries exactly one defect, `missing` on `customer_email` — the same
code, on the same field, as `r018`, which the loop repaired on its first attempt. The
difference is that `r018`'s ticket contains an address and `r038`'s does not. No static
table can separate those two. Watching for progress does.

Note also what the rule does *not* do. `r024` breaks the 200 character limit, and its
first repair comes back still too long — same defect code, same field. That is not a
stalled loop, it is a loop converging slowly, and the signature is compared between
consecutive attempts rather than against the original precisely so that this case
survives to its second attempt, where it succeeds.

The step then re-runs the same corpus with the budget set deliberately low, so you
can see `budget_exhausted` fire and watch the recovered count drop.

    CHECK: a tight budget changes the outcome -> repaired 10 -> 4, budget_exhausted 8

### Step 5 — what the loop bought

    python step_5_measure_yield.py

Repair yield, printed three ways, because the denominator is where this gets
misreported:

    CHECK: repair yield depends on its denominator -> 25.0% of corpus, 76.9% of failures, 83.3% of entrants

Only the last one is repair yield. The first measures your prompt. The middle one
quietly credits the loop for records it was never given. The step also prints the
before-and-after valid rate and the attempts it cost, and asserts the exits still
reconcile to 40.
