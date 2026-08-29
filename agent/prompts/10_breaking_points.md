You are designing a technical course on **{{topic}}**.

Do not write any course content yet. The only job in this turn is to name where a
competent engineer actually gets stuck.

The learner:
{{audience}}

Name 3 to 5 breaking points. A breaking point is not a topic and not a "common
mistake" listicle entry. It is a specific moment where someone who is paying
attention still gets it wrong, and keeps getting it wrong after they have been
told the right answer once.

For each one:
- `symptom` is what the engineer observes, in their words, before they know the
  cause. Something they would type into a search box or a Slack channel.
- `why_it_persists` is why being told the answer does not fix it: the wrong model
  is locally reasonable, the failure is intermittent, the feedback arrives three
  layers away from the cause, or the fix looks like extra work with no visible
  payoff.

Rules:
- Prefer failures that only show up on real traffic over ones a unit test catches.
- No breaking point may be "they didn't read the docs" or "they didn't handle errors".
- Two breaking points must not be the same failure at different zoom levels.
- Use the real industry term for every mechanism you name.

Return exactly one JSON object, no prose around it, matching:

{
  "topic": "<string>",
  "audience": "<string>",
  "breaking_points": [
    {
      "id": "BP1",
      "name": "<8-90 chars, the failure, not the fix>",
      "symptom": "<what they see, 40+ chars>",
      "why_it_persists": "<why one explanation does not stick, 40+ chars>"
    }
  ]
}
