Write the build-along for this lesson.

Lesson:
{{lesson}}

Its sections:
{{sections}}

The capstone:
{{capstone}}

How the capstone is split across lessons:
{{capstone_split}}

A build-along is not an exercise and not a finished file dropped in front of the
learner. It is a sequence of steps where each step is a runnable script that
prints a visible check, and each step adds one thing to the last. The learner
should be able to stop after any step and still have something that runs.

Requirements:
- 4 to 5 steps, named `step_1_<verb>.py` ... `step_N_<verb>.py`, in the lesson's
  build folder.
- Every step is runnable on its own with `python step_N_x.py` from inside the
  lesson folder, with no arguments, on Python 3.12.
- Every step ends by printing a check the learner can read, in the form
  `CHECK: <claim> -> <observed value>`, and exits non-zero if the check fails.
  A step that prints "done" has not checked anything. The check must be a real
  assertion about data the step produced, not a restatement of the code.
- Steps build up: later steps import from earlier steps' modules or read their
  output files rather than redefining the work.
- The last step of the lesson writes the artifact named in `build_along.produces`,
  into `out/`.
- If `build_along.consumes` names a file from a previous lesson, read it from
  `../<previous lesson slug>/out/<file>`, and fail with a clear message telling
  the learner to run the previous lesson first if it is not there.
- Standard library plus `pydantic` only. No network calls, ever: the corpus at
  `../fixtures/raw_responses.jsonl` is the traffic. Where a step needs a model
  reply that is not in the corpus, it must go through the local stub and say so.
- Total learner time under 20 minutes. Fewer, denser steps beat more, thinner ones.
- Real code. Type hints, small functions, no `# TODO`, no placeholder bodies, no
  `pass` where logic belongs. Handle the failure the step is about.

Also write the walkthrough: the prose that goes at the end of the lesson and
walks the learner through the steps. It explains what each step adds and what to
look for in its output. It shows the check lines the learner should expect. It
does not paste the full source of every step.

Return file blocks in exactly this format, one per file:

=== file: <slug>/walkthrough.md ===
```
## Build-along: <name>
<the walkthrough markdown, starting at that heading>
```

Use the lesson's `slug` value as the folder name in every path. For example, if
the slug is `lesson-01-the-contract`, the paths are
`lesson-01-the-contract/walkthrough.md` and
`lesson-01-the-contract/step_1_x.py`.

=== file: <slug>/step_1_<verb>.py ===
```python
<source>
```

=== file: <slug>/step_2_<verb>.py ===
```python
<source>
```

...and so on for every step.
