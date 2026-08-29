# The pipeline you can measure

_You end with a pipeline that decides what to do with every single record and prints five numbers that let you defend or reverse your next change._

**By the end of this lesson you can:**


- **C3.1** Send every record through an escalation ladder and record which rung accepted it, or quarantine it with the defect that put it there, so no record leaves the pipeline unaccounted for.
- **C3.2** Print the five numbers that describe pipeline health, and say which of them moves in the wrong direction when you loosen the contract to make validation pass.
- **C3.3** Re-run the pipeline and get byte-identical numbers, so a later difference can be attributed to your change rather than to sampling.

**Assumes you have already:** write a repair turn that feeds the specific defects back instead of resending the prompt; separate retryable defects from terminal ones so the loop stops when repair cannot help; turn a validation failure into a typed defect record with a field path and an error code.

**Build-along:** `Assemble the escalation ladder and the measured report` — consumes ../lesson-02-repair-loop/out/repair_ledger.jsonl, produces out/report.md and out/pipeline_ledger.jsonl, the capstone pipeline and the report it prints (~20 min).

---

### 3.1 The escalation ladder and the rung that catches nothing

You now have three ways to get a record: parse it, normalise it, or ask the model again. They cost wildly different amounts, so order them by cost and stop at the first one that works. That ordering is the escalation ladder, and the discipline it enforces is that every record leaves by exactly one named exit.

**Rung 0 — the constrained call.** If structured outputs mode was available, most records never enter the ladder at all. This rung is free and it is first.

**Rung 1 — extract and validate.** The envelope-safe extractor and the contract from lesson one. Local, microseconds, no tokens.

**Rung 2 — deterministic normalisation.** Before spending a model call, apply the fixes that need no judgment: strip a leading `$` and thousands separators from a numeric field, case-fold an enum value that differs only in case, trim whitespace. This rung is worth having and worth fearing. Every normalisation is a decision that a human is not seeing, so keep them to transformations you would defend in review, log each one on the record, and never put anything here that guesses. Mapping `"P1"` to `critical` is not normalisation, it is a translation table someone needs to own.

**Rung 3 — bounded model repair.** Lesson two, unchanged, entered only by records with at least one retryable defect and exited on the bounds you set.

**Rung 4 — quarantine.** Not a failure state, an exit. The record, its final defects, and the rung it died on, written somewhere a person can query.

Two properties make this a ladder rather than a pile of exception handlers. First, exits are exhaustive: `strict + normalised + repaired + quarantined == total`, and that is an assertion you should actually run at the end of every batch, not a comment. If it does not hold you are dropping records, and dropping records is the failure that never shows up in any rate because it removes itself from the denominator.

Second, every rung is counted, which is what makes the title's point actionable. A rung that catches nothing across a real corpus is not harmless — it is code that will be maintained, and reasoned about, and eventually depended on, for a case that does not occur. Delete it. A rung that catches everything is telling you the rung above it is misconfigured. You cannot know either of those things until each exit has a name and a count, which is what the next section writes down.

### 3.2 One ledger line per record

Counters tell you a rate changed. They cannot tell you which records changed, and that is the only question anyone asks next. Write one line per record, as the pipeline runs, before you aggregate anything.

```json
{"id": "r017", "exit": "repaired", "attempts": 2, "normalised": ["refund_amount_usd"],
 "defect_codes": ["float_parsing", "enum"], "terminal": false, "tokens": 1840,
 "record_sha256": "9f2c…"}
```

Everything in that line is a fact the pipeline already knew and would otherwise have thrown away. `exit` is the rung from the previous section, and it is the field that makes the ledger a ledger: every record has exactly one, so the aggregate is a `Counter` over a single column rather than five counters maintained by hand in five places that will drift.

The reason this earns its disk space is diffing. Two runs, two ledgers, join on `id`, and you get the exact set of records whose class changed — the ones that used to be quarantined and are now repaired, and, more usefully, the ones that went the other way. "Validity rate went from 67.5% to 70%" is a fact you cannot act on. "These four records started passing and this one stopped, and the one that stopped is the truncation case" is a work item. Aggregates hide regressions inside net improvements, which is precisely how a change that fixes eight records and breaks three ships as a win.

`record_sha256` over the accepted record is the cheap version of the same idea for the accepted set. A record can stay accepted between runs and still have different field values; hashing catches that, and nothing in the five rates ever will.

Write the ledger as JSONL, one object per line, append-only, sorted by record id. JSONL because you want to stream it and grep it. Sorted because a diff of two ledgers should show what changed, not what got scheduled differently. Include the input corpus version and the model id in a header line or a sidecar file: a ledger you cannot attribute to a configuration is an artifact you will find in six months and be unable to use.

Do not aggregate as you go. Emit the ledger, and compute every number in the next section from it, in a separate pass. Then the report is reproducible from an artifact rather than from a run, anyone can recompute a metric you did not think to print, and you can add a sixth number later without re-running a single model call.

### 3.3 Five numbers, and the one that hides the others

Computed from the ledger, in one pass:

| metric | definition | what it tells you |
|---|---|---|
| parse rate | parsed / total | how often you got JSON at all |
| validity rate | accepted / total | the headline: usable records out |
| repair yield | repaired / entered_repair | whether the loop earns its cost |
| quarantine rate | quarantined / total | how much lands on a human |
| attempts per accepted | attempts / accepted | what a usable record costs you |

Note the denominators differ. Three are over the corpus, repair yield is over the records that entered the loop, and attempts-per-accepted is over accepted records. This is the most common reporting bug in this whole area: four rates that all look like percentages, printed in a row, two of which are not measuring the same population. Label the denominator next to every number in your report.

They are read together because any one of them can be improved by making the pipeline worse, and there is one move that improves four at once.

**Loosen the contract.** Make `customer_email` optional. Add `unknown` to every enum. Allow extra keys. Validity rate goes up, quarantine rate goes down, repair yield goes up because the residual failures were the hard ones, and attempts per accepted goes down because fewer records enter the loop. Every number on the dashboard improves and your pipeline is strictly worse: the defects did not go away, they moved out of your report and into your database as nulls and `unknown` values that some query three teams away will average over.

So carry a sixth thing that is not a rate — a note of what the contract actually requires. Count of required fields, count of closed enums, whether unknown keys are rejected. When you loosen the contract that line moves too, and the pair is honest in a way the five alone are not. `validity 92.5%` means nothing on its own; `validity 92.5%, 8 required fields, 3 closed enums, unknown keys rejected` is a claim somebody can argue with.

And say the limit out loud, in the report, because it will be misread otherwise: **these five measure conformance, not correctness.** A record where the model read a routine billing question and confidently returned `severity: critical` is schema-perfect and wrong, and it is counted as a success by every number above. Catching that needs labelled data and a different kind of evaluation. Nothing in this pipeline knows the difference, and a report that does not admit it will be quoted as though it did.

<svg viewBox="0 0 720 424" width="720" xmlns="http://www.w3.org/2000/svg" font-family="system-ui, sans-serif" role="img" aria-label="The corpus falling through the escalation ladder, each rung with a named exit, and the five metrics annotated with the denominator each is computed over.">
  <defs>
    <marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="#334155"/>
    </marker>
  </defs>

  <rect x="30" y="44" width="430" height="36" rx="5" fill="#e2e8f0" stroke="#64748b"/>
  <text x="245" y="67" text-anchor="middle" font-size="13" font-weight="700" fill="#0f172a">corpus in — 40 captured responses</text>

  <rect x="50" y="100" width="390" height="36" rx="5" fill="#f8fafc" stroke="#334155"/>
  <text x="245" y="123" text-anchor="middle" font-size="12.5" fill="#0f172a">rung 1 · extract from envelope, validate</text>

  <rect x="70" y="156" width="350" height="36" rx="5" fill="#f8fafc" stroke="#334155"/>
  <text x="245" y="179" text-anchor="middle" font-size="12.5" fill="#0f172a">rung 2 · deterministic normalisation</text>

  <rect x="90" y="212" width="310" height="36" rx="5" fill="#eff6ff" stroke="#1d4ed8"/>
  <text x="245" y="235" text-anchor="middle" font-size="12.5" fill="#1e3a8a">rung 3 · bounded model repair</text>

  <rect x="110" y="268" width="270" height="36" rx="5" fill="#fffbeb" stroke="#b45309"/>
  <text x="245" y="291" text-anchor="middle" font-size="12.5" fill="#92400e">rung 4 · quarantine</text>

  <line x1="245" y1="80" x2="245" y2="94" stroke="#334155" stroke-width="2" marker-end="url(#f)"/>
  <line x1="245" y1="136" x2="245" y2="150" stroke="#334155" stroke-width="2" marker-end="url(#f)"/>
  <line x1="245" y1="192" x2="245" y2="206" stroke="#334155" stroke-width="2" marker-end="url(#f)"/>
  <line x1="245" y1="248" x2="245" y2="262" stroke="#334155" stroke-width="2" marker-end="url(#f)"/>
  <text x="256" y="147" font-size="11" fill="#64748b">did not conform</text>
  <text x="256" y="203" font-size="11" fill="#64748b">still did not conform</text>
  <text x="256" y="259" font-size="11" fill="#64748b">terminal, or out of bounds</text>

  <line x1="440" y1="118" x2="474" y2="118" stroke="#059669" stroke-width="2" marker-end="url(#f)"/>
  <text x="482" y="122" font-size="12" font-weight="600" fill="#047857">accepted · strict</text>

  <line x1="420" y1="174" x2="474" y2="174" stroke="#059669" stroke-width="2" marker-end="url(#f)"/>
  <text x="482" y="178" font-size="12" font-weight="600" fill="#047857">accepted · normalised</text>

  <line x1="400" y1="230" x2="474" y2="230" stroke="#059669" stroke-width="2" marker-end="url(#f)"/>
  <text x="482" y="234" font-size="12" font-weight="600" fill="#047857">accepted · repaired</text>

  <line x1="380" y1="286" x2="474" y2="286" stroke="#b45309" stroke-width="2" marker-end="url(#f)"/>
  <text x="482" y="290" font-size="12" font-weight="600" fill="#92400e">quarantined · with defects</text>

  <line x1="30" y1="326" x2="700" y2="326" stroke="#cbd5e1" stroke-width="1"/>
  <text x="30" y="346" font-size="12.5" font-weight="700" fill="#0f172a">Where each number comes from — the denominators are not the same:</text>
  <text x="30" y="365" font-size="12" fill="#334155">parse rate = parsed / 40 · validity rate = (strict + normalised + repaired) / 40 · quarantine rate = quarantined / 40</text>
  <text x="30" y="382" font-size="12" fill="#b91c1c">repair yield = repaired / entered rung 3 · attempts per accepted = attempts / accepted — neither is over 40</text>
  <text x="30" y="406" font-size="12.5" font-weight="600" fill="#0f172a">strict + normalised + repaired + quarantined = 40. Assert it every run: a dropped record leaves no trace in any rate.</text>
</svg>

### 3.4 Make the run reproducible or stop measuring

Two runs of the same pipeline over the same corpus should produce the same report. If they do not, every comparison you make is a coin flip with extra steps, and the honest move is to stop quoting numbers until they do.

Three things vary, and you have to pin all three.

**The corpus.** Check it into the repository and treat changing it as a versioned event with a changelog entry. Regenerating fixtures because they felt stale is the most common way a team loses a baseline.

**The ordering.** Sort by record id before you process and before you write the ledger. Set iteration, `os.listdir`, dictionary insertion order after a merge, and any concurrency at all will reorder your output, and then a diff of two identical runs is a wall of noise that trains everyone to ignore diffs.

**The model responses.** This is the one people assume is impossible, and it is where the assumption costs the most. Setting temperature to zero does not make a model deterministic — batching, routing, and floating-point non-determinism all still move the output, and on current Claude models the question is moot because sampling parameters like `temperature` are not accepted at all.

The mechanism that actually works is record and replay. Hash the full request — model id, system prompt, user content, every parameter that could change the response — and use that hash as a cache key. First run records each response to disk. Every later run replays from the cache and makes no network call. Now the model is a fixed function of its input, and the only thing that can change your report is a change you made.

This is worth being precise about, because it is easy to mistake for mocking. A mock is a response someone invented to make a test pass. A replay cache holds the real responses from a real run, keyed so that changing the prompt misses the cache and forces a re-record rather than silently serving you the answer to a question you are no longer asking. That property is what makes it safe: you cannot accidentally evaluate a new prompt against an old response.

The check that closes this out is blunt. Run the pipeline twice, hash both reports, assert the hashes are equal. If they differ, you have found an unpinned source of variation, and finding it now is much cheaper than discovering it halfway through arguing about whether last week's schema change helped.

---

## Build-along: Assemble the escalation ladder and the measured report

Five steps, about twenty minutes, run from inside
`build/lesson-03-the-measured-pipeline/`. This lesson consumes
`../lesson-02-repair-loop/out/repair_ledger.jsonl`, so run lesson two's build-along
first — step 3 will tell you if you have not.

At the end you have the capstone: `out/report.md`, printed by a pipeline that gives
every record in the corpus exactly one named exit, and `out/pipeline_ledger.jsonl`,
the per-record artifact it was computed from.

### Step 1 — the cheap rung

    python step_1_normalise.py

Deterministic normalisation, applied before any model call: strip a currency symbol
from a numeric field, read `"N/A"` as null, case-fold an enum value that differs only
in case, trim whitespace.

    CHECK: normalisation rescues records without a model call -> 2 of 13 failures
    CHECK: two of the four rules never fire on this corpus -> case_fold_enum 0, trim_whitespace 0

Both numbers matter. The two records it rescues are two model calls not spent. The
two rules that fire zero times are the lesson from section 3.1 arriving in your own
output: `case_fold_enum` cannot save `"Urgent"`, because lowercasing it gives
`"urgent"`, which is still not in the domain. Mapping `"Urgent"` to `critical` would
be a translation table, and a translation table is a decision that needs an owner —
not something to bury in a normalisation helper.

### Step 2 — the ladder

    python step_2_ladder.py

Every record goes down the rungs in cost order — strict, normalise, repair,
quarantine — and leaves by exactly one. The ledger records which rung, how many
attempts, and what it cost.

Rung 0 from section 3.1, the constrained call, is not in this code. The corpus was
captured with structured outputs mode off, so rung 0 would have nothing to catch and
would be four lines that never run. The step's docstring says so, and the report says
so, because a rung that exists in the prose and not in the code is exactly the kind of
gap a reader discovers at the worst possible moment.

    CHECK: every record leaves by exactly one named exit -> normalised 2 + quarantined 3 + repaired 8 + strict 27 = 40

That assertion is the one to keep in production. A dropped record does not show up
in any rate, because it removes itself from the denominator.

The ledger records two separate things for each record: the rung it left by, and —
when that rung is `quarantined` — the reason. `refusal`, `no_progress`,
`max_attempts` and `budget_exhausted` are four different operational facts that
happen to share an exit, and the first version of this pipeline collapsed them into
one `quarantined` state. That is the mistake section 2.3 warns about, committed in
the capstone, and the next step is what caught it.

### Step 3 — diff the two runs

    python step_3_diff_ledgers.py

Lesson two ran the same corpus without a normalisation rung. Join the two ledgers on
record id and look at what moved.

    CHECK: adding the normalisation rung moved exactly the records it should -> 2 changed, repaired 10 -> 8

`r014` and `r016` used to cost a model call each and now do not. Nothing else
changed class, which is the result you want from a cheap rung: it should intercept
work, not alter outcomes. If a record had gone the other way — repaired before,
quarantined now — this diff is where you would see it, and no aggregate rate would
have told you.

Run this diff before the pipeline had a `reason` field and it reports four records
changed, because `r032` and `r038` moved from `no_progress` to a flat `quarantined`.
Nothing about those records changed; only the label did. That is the diff earning
its place on the first day it existed: a comparison this sharp fails loudly when two
runs stop describing themselves the same way.

### Step 4 — the report

    python step_4_report.py

The five numbers, each printed next to its denominator, plus the contract strength
that keeps them honest.

    CHECK: the five numbers are printed with their denominators -> validity 37/40, quarantine 3/40, yield 8/10

Read `out/report.md`. Note that repair yield is over the ten records that reached
rung 3, not over the forty in the corpus and not over the thirteen that failed
strict; that quarantine is broken out by reason rather than reported as a single
number; and that the line at the bottom states plainly that all of this measures
conformance and none of it measures correctness.

### Step 5 — prove it reproduces

    python step_5_reproduce.py

Runs the whole pipeline twice in one process and hashes both reports.

    CHECK: two runs produce byte-identical reports -> sha256 match

If this ever fails, something is unpinned — the corpus changed, an iteration order
leaked in, or a model response is being sampled rather than replayed. Find it before
you compare two configurations, because until it passes, every comparison you make
is noise with a percentage sign after it.
