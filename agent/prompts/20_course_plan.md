You are planning a course on **{{topic}}** for this learner:
{{audience}}

These are the breaking points you named. Everything in the plan exists to close
one of them:
{{breaking_points}}

The capstone the learner ends up holding:
{{capstone}}

Design backwards from that capstone.

**Split the capstone first.** Cut it into 2 or 3 pieces where each piece is
useful on its own — something the learner would still want if they stopped
there. Then write the lessons that produce those pieces in order. If the
capstone only splits cleanly into two, use two lessons. Two lessons done
properly beat three done thin. Only use three if the third piece is genuinely
useful standing alone AND the work for one lesson would otherwise exceed twenty
minutes of build time.

**Checkpoints, not objectives.** A checkpoint is something the learner can now
do and could not before, stated so that you could watch them do it and tell
whether it happened. "Understands schema design" is not a checkpoint. "Turns a
validation failure into a typed defect record with a field path and an error
code" is. 1 to 3 per lesson.

**Prerequisite order is enforced.** `teaches` lists the capabilities a lesson
introduces; `assumes` lists what it requires the learner to already have. Every
string in `assumes` must appear verbatim in an earlier lesson's `teaches`. Lesson
one assumes nothing. This is validated in code and the plan will be rejected if
it does not hold, so keep the strings identical, not merely equivalent.

**Artifacts compound.** Lesson one's build-along output is lesson two's input.
The last build-along completes the capstone. Say so concretely in `consumes` and
`produces`: name files, not concepts.

**Vocabulary** is the real terminology the learner should walk away using
correctly — the words that appear in the API docs, the library, and the incident
channel. At least 8 terms. Do not invent terminology.

Return exactly one JSON object, no prose around it:

{
  "topic": "<string>",
  "audience": "<string>",
  "capstone": "<what the learner is holding at the end, 40+ chars>",
  "capstone_split": [
    {"lesson_id": "L1", "piece": "<the piece this lesson produces>",
     "useful_alone_because": "<25+ chars>"}
  ],
  "lessons": [
    {
      "id": "L1",
      "slug": "lesson-01-<kebab-case>",
      "title": "<string>",
      "promise": "<what changes for the learner, 30+ chars>",
      "teaches": ["<capability introduced here>"],
      "assumes": [],
      "checkpoints": [
        {"id": "C1.1", "statement": "<observable capability, 25+ chars>",
         "addresses": ["BP1"]}
      ],
      "build_along": {
        "name": "<imperative, what they build>",
        "consumes": "<concrete input: a file, or 'nothing yet'>",
        "produces": "<concrete output file>",
        "minutes": 15
      }
    }
  ],
  "vocabulary": ["<term>"]
}
