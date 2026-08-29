Write one section of a technical course.

Lesson:
{{lesson}}

This section:
{{section}}

The capstone the course builds toward:
{{capstone}}

Terminology you must use correctly and must not replace with invented words:
{{vocabulary}}

Sections already written in this lesson (do not repeat their ground):
{{already_written}}

Hard requirements:
- First line is exactly: `### <id> <title>` using the id and title above.
- 300 to 500 words of prose. Code blocks and SVG do not count toward that, but
  they are not an excuse to write 200 words of prose either.
- One idea. The idea in `one_idea`. Not a survey of the area.
- Every claim must be checkable by running something. If you write "this is
  faster" or "this fails", the learner must be able to see it fail.
- Include at most one short code block, and only if the code is the clearest
  statement of the idea. Python 3.12. Real library names, real API shapes.
- Write for someone who has already shipped this feature badly and is annoyed.
  No "in this section we will", no motivational framing, no recap of the last
  section, no "let's dive in".
- Do not tell the learner what they will build later. The build-along has its
  own space at the end of the lesson.

On accuracy, which matters more than fluency here:
- Do not present a workaround as if the platform feature did not exist. If an
  API-level constraint solves part of the problem, say so and be exact about
  what it does and does not guarantee.
- Do not overclaim what any technique guarantees. Distinguish "the output will
  match the schema" from "the output will be correct".
- If a limit is version- or provider-specific, say which.

Diagrams, if any, are inline HTML or SVG only. No Mermaid. No PNG or JPEG.

Return only the markdown for this section, starting with the heading line.
