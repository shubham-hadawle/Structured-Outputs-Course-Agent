Draw one diagram for this lesson as a single inline SVG.

Lesson:
{{lesson}}

The brief:
{{brief}}

Requirements:
- Output a single `<svg>...</svg>` element and nothing else. No markdown fence,
  no prose before or after, no XML declaration.
- Must have a `viewBox` so it scales. Target roughly 720 wide.
- No `<image>`, no `xlink:href`, no external fonts, no raster anything. Use
  `font-family="system-ui, sans-serif"`.
- Use `fill="currentColor"` or explicit hex colors that are legible on a white
  background. Assume it may be rendered on a light background only.
- Every box and arrow must carry a label a reader can act on. If a box could be
  labeled "process" it should not be a box.
- The diagram must show something the prose cannot: a branch the reader keeps
  getting wrong, an ordering, or where the numbers come from. Do not restate
  the section headings as a flowchart.
- Keep it under about 40 elements. A diagram that needs a legend to read has
  failed.

Return only the SVG.
