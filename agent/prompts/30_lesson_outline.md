Outline the sections for this lesson:
{{lesson}}

The capstone the whole course is building toward:
{{capstone}}

The breaking points this course exists to close:
{{breaking_points}}

Rules:
- 3 to 5 sections. Fewer good sections beat more thin ones.
- **One idea per section.** If `one_idea` needs the word "and", split it or cut it.
- Sections run 300 to 500 words. `target_words` is your budget for each; set it
  from how much the idea actually needs, not from a default.
- The sections must arrive in the order the learner needs them to do the
  build-along at the end. A section that is interesting but not load-bearing for
  the checkpoints or the build-along should be cut, not shortened.
- `covers` lists the breaking point ids this section closes, if any. Not every
  section has to close one, but across the lesson the checkpoints must be reachable.
- Section ids are "<lesson number>.<section number>", e.g. "1.1", "1.2".

Also brief the lesson's one diagram. It must earn its place: a diagram that
restates the prose in boxes is worse than no diagram. Good candidates are a
control flow with a decision the reader keeps getting wrong, a state machine, or
a funnel where the numbers at each stage are the point. `diagram_after` is the
section id the diagram should follow.

Return exactly one JSON object, no prose around it:

{
  "lesson_id": "L1",
  "sections": [
    {"id": "1.1", "title": "<6-80 chars>", "one_idea": "<25+ chars, one claim>",
     "covers": ["BP1"], "target_words": 420}
  ],
  "diagram_brief": "<what the diagram must show and why prose cannot, 25+ chars>",
  "diagram_after": "1.1"
}
