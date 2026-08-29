# Structured Outputs — a three-lesson course, and the agent that wrote it

## In plain language

*No technical background needed for this section. Skip to **Topic** below if you want the engineering summary.*

AI chatbots are built to write sentences. Software needs tidy boxes — a name here, an amount there, a date in the expected format. This project is about the gap between those two things.

Picture handing someone a form and asking them to fill it in. Usually they do it properly. But sometimes they write *Urgent* in a box that only allows Low, Medium or High. Sometimes they write *$45.00* where only a plain number fits. Sometimes they hand it back with a friendly note stapled to the front, and now the machine that reads forms won't accept it. None of that is stupidity — it is a sensible person answering a slightly ambiguous question. AI models do exactly the same thing, thousands of times a day, and the software receiving the answer usually just breaks: quietly, later, and somewhere far from the actual cause.

**The course in this project teaches an engineer how to deal with that.** Across three short lessons it covers how to write down precisely what a correctly filled form looks like; how to spot exactly which box is wrong, rather than only that something is; how to hand the form back saying *"this box needs a number and you wrote $45.00"* instead of just asking again and hoping; and how to keep score — out of forty messages, how many came back usable, how many needed a second ask, and how many had to go to a human.

**The unusual part is that nobody wrote the course by hand.** A program wrote it, and that program is included here. It was given the topic and told to start by naming where people genuinely get stuck, then to design the lessons backwards from what the learner should be able to do at the end. Every word the AI produced along the way is saved in this project, so anyone can run the program again and get exactly the same course back — no account, no internet connection, and no cost.

So there are really two things in here: **a course**, and **the machine that wrote the course**. The second one is the more interesting of the two.

---

**Topic:** Structured Outputs.
**Written for:** an engineer whose pipeline breaks when the model returns prose instead of JSON. They can already call a model API and parse JSON. They shipped something that works on their laptop and falls over on real traffic.

**Capstone the learner ends up holding:** a schema-validated extraction pipeline with a bounded repair loop. It runs a corpus of captured model responses, accepts what conforms, repairs what can be repaired, quarantines the rest, and prints a measured report — parse rate, validity rate, repair yield, quarantine rate, attempts per accepted record — that reproduces byte-for-byte on a second run.

About 90 minutes of learner time: 13 sections at 2–3 minutes each, plus three build-alongs of under 20 minutes.

---

## Run it

Python 3.12, one dependency, about twenty seconds end to end. No API key, no network, no paid call.

From the repository root. **Windows PowerShell** — three separate commands, because PowerShell 5.1 does not accept `&&` as a statement separator:

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\pip install -r requirements.txt
```

```powershell
.venv\Scripts\python agent\orchestrate.py --verify
```

**macOS / Linux:**

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python agent/orchestrate.py --verify
```

Use the interpreter inside `.venv`, not a bare `python` — on most machines that resolves to a different version with no `pydantic` installed.

### What that command does

Two halves, one pass:

1. **Regenerates `course/` and `build/`** by replaying all 26 recorded model turns from `agent/cache/`, offline. This is the generator genuinely running, not a copy step — delete `course/` and `build/` first if you want to prove that.
2. **Runs all fifteen build-along steps** and captures what each printed into `output/`.

### What success looks like

Every step prints `-> ok`, the last line is `[verify] all steps passed`, and the process exits **0**:

```
  $ python build/lesson-03-the-measured-pipeline/step_5_reproduce.py
    -> ok (0.9s) -> output/lesson-03-the-measured-pipeline__step_5_reproduce.txt
[verify] all steps passed
```

A step whose check fails prints `FAIL:` with the claim that did not hold, and the run exits non-zero.

> **PowerShell gotcha:** piping the run into `Select-Object -First N` closes the pipe early and reports exit 255 even on success. Use `-Last N`, or capture the output first:
>
> ```powershell
> $out = .venv\Scripts\python agent\orchestrate.py --verify 2>&1; $code = $LASTEXITCODE
> ```

### Other ways to run it

Execute the build-alongs against the files as shipped, without regenerating:

```powershell
.venv\Scripts\python agent\orchestrate.py --only-verify
```

Run a single step from inside its lesson folder, which is how a learner meets them:

```powershell
cd build\lesson-01-the-contract
```

```powershell
..\..\.venv\Scripts\python step_1_load_corpus.py
```

Steps run in order and later ones consume earlier output. Jump ahead and the step tells you which lesson to run first rather than crashing.

---

## What to look at once it has run

Roughly in the order I would read it.

**1. The fifteen checks, in one file — `output/TRANSCRIPT.txt`**
Every step's output in run order. This is the fastest way to see whether the build-alongs reach the capstone. The individual files are also there as `output/<lesson-slug>__step_N_<name>.txt`.

**2. The capstone — `build/lesson-03-the-measured-pipeline/out/report.md`**
The five numbers, each printed next to the denominator it is computed over, the quarantine breakdown by reason, the contract-strength block, and the closing note that all of this measures conformance rather than correctness. Copied to `output/lesson-03-the-measured-pipeline__artifacts/report.md`.

**3. The artifacts compounding — read these three in order**

| file | produced by | consumed by |
|---|---|---|
| `build/lesson-01-the-contract/out/contract_report.json` | lesson 1 | lesson 2 |
| `build/lesson-02-repair-loop/out/repair_ledger.jsonl` | lesson 2 | lesson 3 |
| `build/lesson-03-the-measured-pipeline/out/pipeline_ledger.jsonl` | lesson 3 | the report |

Lesson 3's step 3 does not just read lesson 2's ledger, it **diffs against it** — see `output/lesson-03-the-measured-pipeline__step_3_diff_ledgers.txt` for the two records that changed class when the normalisation rung was added.

**4. The course — `course/lesson-01-the-contract.md`, then 02, then 03**
Each is one file: checkpoints, four or five sections, an inline SVG diagram, and the build-along walkthrough at the end. Open them in anything that renders inline SVG.

**5. How it was generated — `agent/`, in this order**

| path | what it is |
|---|---|
| `agent/prompts/` | the ten stage prompts — the part I would read first |
| `agent/schemas.py` | the contract every structured stage must satisfy, including the prerequisite-order check enforced in code |
| `agent/orchestrate.py` | the pipeline, the repair loop, the prose checks, the verifier |
| `agent/plan/breaking_points.json` | the breaking points, named before any content was generated |
| `agent/plan/course_plan.json` | checkpoints, capstone split, `teaches`/`assumes` ordering |
| `agent/plan/critique.json` | the critic's findings on the finished course |
| `agent/cache/` | all 26 turns, each with the exact request that produced it |
| `agent/run_log.jsonl` | every turn, appended across runs — a log, not a manifest |

**6. `writeup.md`** — what I cut and why; where the course is weakest.

If you only have five minutes: `output/TRANSCRIPT.txt`, then `build/lesson-03-the-measured-pipeline/out/report.md`, then `agent/prompts/`.

---

## Checkpoints

A checkpoint is something the learner can do afterwards and could not before. Each one closes a named breaking point (`agent/plan/breaking_points.json`).

### Lesson 1 — The contract, not the parse

| | |
|---|---|
| **C1.1** | Pull the one JSON object out of a response that is fenced, prefaced, or trailed by commentary, without a regex that a brace inside a string value can fool. |
| **C1.2** | Turn a failed validation into a list of typed defects, each carrying a field path, an error code, and whether another attempt could plausibly fix it. |
| **C1.3** | Run the whole corpus through the contract and read off which defect codes actually dominate, rather than the one you happen to remember. |

### Lesson 2 — Repair on purpose

| | |
|---|---|
| **C2.1** | Build a repair message out of a defect list that names the field, the rule it broke and the value it broke on, and measure what it does to the valid rate on the same corpus. |
| **C2.2** | Classify a defect as retryable or terminal and stop the loop on terminal defects instead of spending another attempt on a failure that cannot move. |

### Lesson 3 — The pipeline you can measure

| | |
|---|---|
| **C3.1** | Send every record through an escalation ladder and record which rung accepted it, or quarantine it with the defect that put it there, so no record leaves the pipeline unaccounted for. |
| **C3.2** | Print the five numbers that describe pipeline health, and say which of them moves in the wrong direction when you loosen the contract to make validation pass. |
| **C3.3** | Re-run the pipeline and get byte-identical numbers, so a later difference can be attributed to your change rather than to sampling. |

---

## How the artifacts compound

Each build-along consumes the previous one's output. Nothing restarts.

```
build/fixtures/raw_responses.jsonl        40 captured model responses
        │
        ▼
lesson 1  ─────────────────────────────►  out/contract_report.json
          contract + envelope-safe            every response classified,
          extraction + typed defects          with its defects
        │
        ▼
lesson 2  ─────────────────────────────►  out/repair_ledger.jsonl
          bounded, defect-driven              12 records, every attempt
          repair loop                         and the exit it left by
        │
        ▼
lesson 3  ─────────────────────────────►  out/report.md   ← the capstone
          escalation ladder,                  out/pipeline_ledger.jsonl
          ledger, measured report
```

Lesson 3's step 3 does not merely read lesson 2's ledger, it **diffs against it** — joining the two runs on record id to show which records changed class when the normalisation rung was added, and which did not.

What the capstone prints, from `output/lesson-03-the-measured-pipeline__artifacts/report.md`:

| metric | value | over |
|---|---|---|
| parse rate | 38/40 (95.0%) | the corpus |
| validity rate | 37/40 (92.5%) | the corpus |
| repair yield | 8/10 (80.0%) | records that reached rung 3 |
| quarantine rate | 3/40 (7.5%) | the corpus |
| attempts per accepted | 13/37 (0.35) | accepted records |

---

## How this was generated

The course and the build-alongs were generated, not hand-written. `agent/` is the generator.

```
agent/
  config.json        model, effort, budgets, topic, audience, capstone
  prompts/           one file per stage — the part worth reading
  schemas.py         the contract every structured stage must satisfy
  model_client.py    live/replay client, content-addressed cache
  orchestrate.py     the pipeline, the repair loop, the verifier
  cache/             every request and response, verbatim
  plan/              the intermediate artifacts, in order
  run_log.jsonl      every model turn, appended across runs
```

The run order is fixed and nothing in it is optional:

```
breaking points → course plan (checkpoints, capstone split, prerequisite order)
→ lesson outlines → sections → diagrams → fixtures → build-alongs
→ critic → execute
```

**The generator is itself a structured-output pipeline**, which is the point. Every stage that returns structure is validated against `agent/schemas.py` before it is allowed to touch `course/` or `build/`, and on failure the orchestrator does not retry blindly — it feeds the specific defects back as a repair turn, bounded by `max_repairs`. Prose stages are checked by rule instead: a section that lands outside 300–500 words, or starts with the wrong heading, or references a raster image, comes back as a defect list. The prerequisite ordering is enforced in code: `CoursePlan` rejects any lesson whose `assumes` names something no earlier lesson `teaches`.

### Replay, and how the turns were recorded

`AGENT_MODE=replay` (the default) serves every model turn from `agent/cache/`, keyed by a SHA-256 of the exact request — model, system prompt, user prompt, effort, max tokens. Change a prompt and the fingerprint changes, so the cache misses and the turn must be re-recorded; you cannot accidentally evaluate a new prompt against an old response. `AGENT_MODE=live` with `ANTHROPIC_API_KEY` set sends the identical prompts to the Messages API and records what comes back. That path additionally needs `pip install "anthropic>=1.0,<2"`, which is not in `requirements.txt` on purpose — nothing here imports it unless you ask for live mode, and on Windows without long-path support installing it fails on its own filename lengths. Replay is the default and needs only `pydantic`.

**Disclosure, because it matters for how you read `agent/cache/`:** I had no `ANTHROPIC_API_KEY` available for this exercise. The 26 model turns were executed by Claude Opus 5 through the Claude Code harness rather than through a direct API call, and each response was recorded into the cache alongside the exact request that produced it. The cache is therefore a faithful transcript of the run that produced everything in `course/` and `build/` — replaying it reproduces those files exactly — but the `usage` token counts are null, because the harness did not surface them. The live path in `model_client.py` is written against the current Messages API (`claude-opus-5`, `output_config.effort`, adaptive thinking, no `temperature` — sampling parameters are rejected on Opus 5) and is what a reviewer with a key would run.

### What the verification caught

The last stage runs the generated build-alongs and captures their output. It earned its place three times, and each correction is in the cache as a re-recorded turn:

- **Section 1.3 claimed the wrong failure.** It said a lazy regex silently truncates record `r036` into a mangled summary. Run against the corpus, the lazy regex *fails outright* there — and the greedy one succeeds. The real finding was sharper: neither pattern reads both `r036` and `r028`, and where the lazy one does succeed on `r028` it silently returns one of two objects. The section and the step were rewritten around what the code actually shows.
- **The no-progress rule was wrong, and disagreed with its own prose.** Section 2.2 says to compare an attempt's defect signature to *the previous attempt's*. The implementation compared it to the original, which killed `r024` — a record whose summary gets shorter before it gets legal — on its first attempt. Fixed to match the section, which also required capturing the second attempts that exposed it.
- **The capstone committed the mistake the course warns about.** Sections 2.3 and 3.1 say not to collapse distinct stopping reasons into one `failed` state. The first pipeline collapsed `no_progress`, `max_attempts` and `budget_exhausted` into a flat `quarantined`. The ledger diff in lesson 3 step 3 is what surfaced it, on its first run.

The critic stage's findings are in `agent/plan/critique.json`. Its first finding — that section 3.1 opens with a "rung 0" the implemented ladder does not have — was acted on before shipping, and is now disclosed in the step's docstring, the walkthrough, and the generated report rather than left as a silent disagreement between prose and code.

`agent/run_log.jsonl` appends across runs, so it holds the re-records as well as the final pass; it is a log, not a manifest.

---

## Repo map

```
README.md      this file
course/        three lessons, one file each, diagrams inline as SVG
build/         the code a learner produces, one folder per build-along
  fixtures/    the captured corpus, and the recorded repair turns
output/        what that code printed when I ran it, plus the artifacts
agent/         config, orchestration, prompts, and the recorded transcript
writeup.md     what I cut and why; where the course is weakest
```

Diagrams are inline SVG in the lesson files: the two gates and the leak between them (lesson 1), the repair loop with its three stopping exits (lesson 2), and the corpus falling through the ladder with each metric's denominator marked (lesson 3). No raster images, no Mermaid.

---

## Known limits

Stated plainly in `writeup.md`, and in the generated report itself: every number this pipeline prints measures **conformance to the contract, not correctness**. A record where the model read a routine billing question and confidently returned `severity: critical` is schema-perfect, wrong, and counted as a success by all five metrics. The corpus is also 40 records, so one record is 2.5 percentage points.
