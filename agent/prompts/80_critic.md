Review the assembled course as the engineer who has to defend it in review.

The plan it was built from:
{{plan}}

The assembled lessons:
{{lessons}}

Check, in this order, and be specific about where:

1. **Prerequisite order.** Does any lesson lean on something no earlier lesson
   taught? Quote the sentence that does it.
2. **Checkpoint coverage.** For each checkpoint, is there a section or a build
   step that actually gets the learner there? A checkpoint the course only
   gestures at is a blocker, not a warning.
3. **Compounding artifacts.** Does each build-along consume the previous one's
   output, and does the last one complete the capstone? A lesson that restarts
   from scratch is a blocker.
4. **Technical correctness.** Anything overclaimed, any invented terminology,
   any API shape that does not exist, any guarantee that does not hold.
5. **One idea per section.** Any section carrying two.

Do not comment on writing quality, length, tone, or polish. Those are not graded
and your opinion on them is noise.

`checkpoints_covered` lists the checkpoint ids you could trace to concrete
content. Verdict is "ship" only if there are no blockers.

Return exactly one JSON object, no prose around it:

{
  "prerequisite_order_ok": true,
  "checkpoints_covered": ["C1.1"],
  "artifacts_compound": true,
  "findings": [
    {"severity": "blocker", "where": "<lesson/section id>",
     "finding": "<20+ chars, what is wrong>", "action": "<10+ chars, the fix>"}
  ],
  "verdict": "ship"
}
