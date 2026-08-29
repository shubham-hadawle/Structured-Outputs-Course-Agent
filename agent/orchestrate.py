"""The course generator.

Run order, and nothing in it is optional:

    breaking_points -> course_plan -> lesson outlines -> sections -> diagrams
    -> fixtures -> build-alongs -> critique -> execute

Every stage that returns structure is validated against agent/schemas.py before
its output is allowed to touch course/ or build/. When validation fails the
orchestrator does not retry blindly: it feeds the specific defects back as a
repair turn, bounded by max_repairs. That is the same loop the course teaches,
which is deliberate - if the pattern could not survive being used to write its
own course it would not be worth teaching.

    python agent/orchestrate.py            # replay the recorded run, offline
    AGENT_MODE=live python agent/orchestrate.py
    python agent/orchestrate.py --verify   # run the build-alongs, fill output/
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, TypeVar

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pydantic import BaseModel, ValidationError  # noqa: E402

import schemas  # noqa: E402
from model_client import ModelClient, Request, build_client  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "agent"
PROMPTS = AGENT / "prompts"
PLAN = AGENT / "plan"
COURSE = ROOT / "course"
BUILD = ROOT / "build"
OUTPUT = ROOT / "output"

M = TypeVar("M", bound=BaseModel)

SYSTEM = (
    "You are the content engine for EducationPals, writing a technical course for "
    "working engineers. Rules you never break: use the real industry term rather "
    "than inventing one; every claim must be checkable by running code; no filler, "
    "no motivational framing, no 'in today's fast-paced world'. When you are asked "
    "for JSON you return one JSON object and nothing else."
)


# --------------------------------------------------------------------------
# envelope handling - the same problem lesson 1 makes the learner solve
# --------------------------------------------------------------------------
def extract_json_object(text: str) -> Any:
    """Pull exactly one JSON object out of a response that may be wrapped.

    Not a regex. Scans for candidate opening braces and lets the JSON decoder
    itself decide where the object ends, so a brace inside a string value does
    not truncate the parse.
    """
    decoder = json.JSONDecoder()
    for match in re.finditer(r"[{\[]", text):
        try:
            value, _ = decoder.raw_decode(text[match.start() :])
        except json.JSONDecodeError:
            continue
        return value
    raise ValueError("no JSON value found in response")


def defects_from(exc: ValidationError) -> list[dict[str, str]]:
    """Turn a ValidationError into a flat list a model can act on."""
    out = []
    for err in exc.errors():
        out.append(
            {
                "path": ".".join(str(p) for p in err["loc"]) or "<root>",
                "code": err["type"],
                "message": err["msg"],
            }
        )
    return out


# --------------------------------------------------------------------------
# prompt rendering
# --------------------------------------------------------------------------
def render(name: str, **ctx: Any) -> str:
    template = (PROMPTS / f"{name}.md").read_text(encoding="utf-8")

    def sub(match: re.Match[str]) -> str:
        key = match.group(1).strip()
        if key not in ctx:
            raise KeyError(f"prompt {name} wants {{{{{key}}}}} which was not supplied")
        value = ctx[key]
        if isinstance(value, (dict, list)):
            return json.dumps(value, indent=2, ensure_ascii=False)
        return str(value)

    return re.sub(r"\{\{([a-z_]+)\}\}", sub, template)


# --------------------------------------------------------------------------
# the two call shapes: structured (schema) and prose (rule checks)
# --------------------------------------------------------------------------
class Generator:
    def __init__(self, client: ModelClient, config: dict[str, Any]) -> None:
        self.client = client
        self.config = config
        self.max_repairs = int(config.get("max_repairs", 2))

    def _ask(self, stage: str, label: str, prompt: str) -> str:
        req = Request(
            stage=stage,
            label=label,
            system=SYSTEM,
            prompt=prompt,
            model=self.config["model"],
            effort=str(self.config.get("effort", "high")),
            max_tokens=int(self.config.get("max_tokens", 16000)),
        )
        return self.client.complete(req).text

    def structured(self, stage: str, label: str, prompt: str, model: type[M]) -> M:
        attempt = 0
        current_prompt = prompt
        current_label = label
        while True:
            raw = self._ask(stage, current_label, current_prompt)
            try:
                return model.model_validate(extract_json_object(raw))
            except (ValidationError, ValueError) as exc:
                defects = (
                    defects_from(exc)
                    if isinstance(exc, ValidationError)
                    else [{"path": "<root>", "code": "not_json", "message": str(exc)}]
                )
                attempt += 1
                print(f"    ! {current_label}: {len(defects)} defect(s)")
                for d in defects[:4]:
                    print(f"      - {d['path']}: {d['code']} - {d['message']}")
                if attempt > self.max_repairs:
                    raise RuntimeError(
                        f"{label} still invalid after {self.max_repairs} repair turns"
                    ) from exc
                current_label = f"{label}-repair{attempt}"
                current_prompt = render(
                    "90_repair_structured",
                    original_prompt=prompt,
                    previous_output=raw,
                    defects=defects,
                )

    def prose(
        self,
        stage: str,
        label: str,
        prompt: str,
        checks: list[Callable[[str], str | None]],
    ) -> str:
        attempt = 0
        current_prompt = prompt
        current_label = label
        while True:
            raw = self._ask(stage, current_label, current_prompt).strip()
            defects = [msg for check in checks if (msg := check(raw)) is not None]
            if not defects:
                return raw
            attempt += 1
            print(f"    ! {current_label}: {len(defects)} defect(s)")
            for d in defects:
                print(f"      - {d}")
            if attempt > self.max_repairs:
                raise RuntimeError(f"{label} still failing checks: {defects}")
            current_label = f"{label}-repair{attempt}"
            current_prompt = render(
                "91_repair_prose",
                original_prompt=prompt,
                previous_output=raw,
                defects=defects,
            )


# --------------------------------------------------------------------------
# prose checks
# --------------------------------------------------------------------------
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
SVG_RE = re.compile(r"<svg.*?</svg>", re.DOTALL)
HTML_TAG_RE = re.compile(r"<[^>]+>")


def prose_words(text: str) -> int:
    """Words a learner actually reads: code fences and inline markup removed."""
    stripped = FENCE_RE.sub(" ", text)
    stripped = SVG_RE.sub(" ", stripped)
    stripped = HTML_TAG_RE.sub(" ", stripped)
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'\-/_.]*", stripped))


def check_word_window(low: int, high: int) -> Callable[[str], str | None]:
    def check(text: str) -> str | None:
        n = prose_words(text)
        if n < low or n > high:
            return f"section is {n} prose words, must be {low}-{high}"
        return None

    return check


def check_heading(section_id: str, title: str) -> Callable[[str], str | None]:
    def check(text: str) -> str | None:
        want = f"### {section_id} {title}"
        if not text.startswith(want):
            return f"first line must be exactly {want!r}"
        return None

    return check


def check_no_raster(text: str) -> str | None:
    if re.search(r"\.(png|jpe?g|gif|webp)\b", text, re.I):
        return "raster image reference found; diagrams must be inline HTML/SVG"
    if "```mermaid" in text:
        return "mermaid block found; diagrams must be inline HTML/SVG"
    return None


def check_svg(text: str) -> str | None:
    if not text.startswith("<svg") or not text.rstrip().endswith("</svg>"):
        return "diagram must be a single inline <svg>...</svg> element"
    if "viewBox" not in text:
        return "svg needs a viewBox so it scales in a markdown renderer"
    if "<image" in text or "xlink:href" in text:
        return "svg must not embed a raster image"
    return None


# --------------------------------------------------------------------------
# file-block emission format
# --------------------------------------------------------------------------
FILE_BLOCK_RE = re.compile(
    r"^=== file: (?P<path>[^\n=]+?) ===\s*\n```[a-z]*\n(?P<body>.*?)\n```",
    re.DOTALL | re.MULTILINE,
)


def parse_file_blocks(text: str) -> dict[str, str]:
    blocks = {m.group("path").strip(): m.group("body") for m in FILE_BLOCK_RE.finditer(text)}
    if not blocks:
        raise ValueError("no '=== file: ... ===' blocks found in response")
    return blocks


def check_file_blocks(required: list[str]) -> Callable[[str], str | None]:
    def check(text: str) -> str | None:
        try:
            blocks = parse_file_blocks(text)
        except ValueError as exc:
            return str(exc)
        missing = [r for r in required if r not in blocks]
        if missing:
            return f"missing required file blocks: {missing}"
        return None

    return check


# --------------------------------------------------------------------------
# stages
# --------------------------------------------------------------------------
def write_json(path: Path, model: BaseModel) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(model.model_dump(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def generate(gen: Generator, config: dict[str, Any]) -> schemas.CoursePlan:
    topic = config["topic"]
    audience = config["audience"]

    print("[1/8] breaking points")
    bps = gen.structured(
        "10_breaking_points",
        "breaking-points",
        render("10_breaking_points", topic=topic, audience=audience),
        schemas.BreakingPoints,
    )
    write_json(PLAN / "breaking_points.json", bps)
    for bp in bps.breaking_points:
        print(f"      {bp.id}  {bp.name}")

    print("[2/8] course plan (checkpoints, capstone split, prerequisite order)")
    plan = gen.structured(
        "20_course_plan",
        "course-plan",
        render(
            "20_course_plan",
            topic=topic,
            audience=audience,
            capstone=config["capstone"],
            breaking_points=bps.model_dump()["breaking_points"],
        ),
        schemas.CoursePlan,
    )
    write_json(PLAN / "course_plan.json", plan)
    for lesson in plan.lessons:
        print(f"      {lesson.id}  {lesson.title}  ({len(lesson.checkpoints)} checkpoints)")

    print("[3/8] lesson outlines")
    outlines: dict[str, schemas.LessonOutline] = {}
    for lesson in plan.lessons:
        outline = gen.structured(
            "30_lesson_outline",
            f"outline-{lesson.slug}",
            render(
                "30_lesson_outline",
                lesson=lesson.model_dump(),
                capstone=plan.capstone,
                breaking_points=bps.model_dump()["breaking_points"],
            ),
            schemas.LessonOutline,
        )
        outlines[lesson.id] = outline
        write_json(PLAN / f"outline_{lesson.slug}.json", outline)
        print(f"      {lesson.slug}: {len(outline.sections)} sections")

    print("[4/8] sections")
    sections: dict[str, dict[str, str]] = {}
    for lesson in plan.lessons:
        sections[lesson.id] = {}
        written: list[str] = []
        for spec in outlines[lesson.id].sections:
            body = gen.prose(
                "40_section",
                f"section-{spec.id}",
                render(
                    "40_section",
                    lesson=lesson.model_dump(),
                    section=spec.model_dump(),
                    capstone=plan.capstone,
                    vocabulary=plan.vocabulary,
                    already_written=written or ["(this is the first section)"],
                ),
                [
                    check_heading(spec.id, spec.title),
                    check_word_window(300, 500),
                    check_no_raster,
                ],
            )
            sections[lesson.id][spec.id] = body
            written.append(f"{spec.id} {spec.title}: {spec.one_idea}")
            print(f"      {spec.id} {spec.title} ({prose_words(body)} words)")

    print("[5/8] diagrams")
    diagrams: dict[str, str] = {}
    for lesson in plan.lessons:
        outline = outlines[lesson.id]
        diagrams[lesson.id] = gen.prose(
            "50_diagram",
            f"diagram-{lesson.slug}",
            render("50_diagram", lesson=lesson.model_dump(), brief=outline.diagram_brief),
            [check_svg],
        )
        print(f"      {lesson.slug}: {len(diagrams[lesson.id])} bytes of svg")

    print("[6/8] fixtures")
    fixture_text = gen.prose(
        "60_fixtures",
        "fixtures",
        render("60_fixtures", capstone=plan.capstone),
        [check_file_blocks(["fixtures/raw_responses.jsonl", "fixtures/README.md"])],
    )
    for path, body in parse_file_blocks(fixture_text).items():
        target = BUILD / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body + "\n", encoding="utf-8", newline="\n")
        print(f"      wrote {target.relative_to(ROOT)}")

    print("[7/8] build-alongs")
    walkthroughs: dict[str, str] = {}
    for lesson in plan.lessons:
        required = [f"{lesson.slug}/walkthrough.md"]
        text = gen.prose(
            "70_build_along",
            f"build-{lesson.slug}",
            render(
                "70_build_along",
                lesson=lesson.model_dump(),
                sections=[s.model_dump() for s in outlines[lesson.id].sections],
                capstone=plan.capstone,
                capstone_split=plan.model_dump()["capstone_split"],
            ),
            [check_file_blocks(required)],
        )
        for path, body in parse_file_blocks(text).items():
            if path.endswith("walkthrough.md"):
                walkthroughs[lesson.id] = body
                continue
            target = BUILD / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body + "\n", encoding="utf-8", newline="\n")
            print(f"      wrote {target.relative_to(ROOT)}")

    print("[8/8] assembling course/")
    COURSE.mkdir(parents=True, exist_ok=True)
    for lesson in plan.lessons:
        assemble_lesson(plan, lesson, outlines[lesson.id], sections[lesson.id],
                        diagrams[lesson.id], walkthroughs[lesson.id])
        print(f"      course/{lesson.slug}.md")

    print("[critic] reviewing the assembled course")
    critique = gen.structured(
        "80_critic",
        "critique",
        render(
            "80_critic",
            plan=plan.model_dump(),
            lessons={l.slug: (COURSE / f"{l.slug}.md").read_text(encoding="utf-8")
                     for l in plan.lessons},
        ),
        schemas.Critique,
    )
    write_json(PLAN / "critique.json", critique)
    print(f"      verdict: {critique.verdict}  findings: {len(critique.findings)}")
    for f in critique.findings:
        print(f"      [{f.severity}] {f.where}: {f.finding}")
    if critique.verdict != "ship":
        print("      NOTE: critic asked for a revision pass; see agent/plan/critique.json")
    return plan


def assemble_lesson(
    plan: schemas.CoursePlan,
    lesson: schemas.LessonPlan,
    outline: schemas.LessonOutline,
    sections: dict[str, str],
    diagram: str,
    walkthrough: str,
) -> None:
    parts: list[str] = []
    parts.append(f"# {lesson.title}")
    parts.append(f"_{lesson.promise}_")
    parts.append("**By the end of this lesson you can:**\n")
    parts.append("\n".join(f"- **{c.id}** {c.statement}" for c in lesson.checkpoints))
    if lesson.assumes:
        parts.append("**Assumes you have already:** " + "; ".join(lesson.assumes) + ".")
    parts.append(
        f"**Build-along:** `{lesson.build_along.name}` "
        f"— consumes {lesson.build_along.consumes}, produces {lesson.build_along.produces} "
        f"(~{lesson.build_along.minutes} min)."
    )
    parts.append("---")
    for spec in outline.sections:
        parts.append(sections[spec.id])
        if spec.id == outline.diagram_after:
            parts.append(diagram)
    parts.append("---")
    parts.append(walkthrough)
    (COURSE / f"{lesson.slug}.md").write_text(
        "\n\n".join(parts).strip() + "\n", encoding="utf-8", newline="\n"
    )


# --------------------------------------------------------------------------
# execution: run what was generated, capture what it printed
# --------------------------------------------------------------------------
def verify(plan_path: Path = PLAN / "course_plan.json") -> int:
    plan = schemas.CoursePlan.model_validate_json(plan_path.read_text(encoding="utf-8"))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    failures = 0
    transcript: list[str] = []
    for lesson in plan.lessons:
        folder = BUILD / lesson.slug
        steps = sorted(folder.glob("step_*.py"))
        if not steps:
            print(f"  !! no steps found in {folder}")
            failures += 1
            continue
        for step in steps:
            rel = step.relative_to(ROOT).as_posix()
            print(f"  $ python {rel}")
            started = time.time()
            proc = subprocess.run(
                [sys.executable, step.name],
                cwd=folder,
                capture_output=True,
                text=True,
                timeout=180,
            )
            body = proc.stdout + (("\n[stderr]\n" + proc.stderr) if proc.stderr else "")
            out_path = OUTPUT / f"{lesson.slug}__{step.stem}.txt"
            out_path.write_text(body, encoding="utf-8", newline="\n")
            status = "ok" if proc.returncode == 0 else f"EXIT {proc.returncode}"
            print(f"    -> {status} ({time.time() - started:.1f}s) -> output/{out_path.name}")
            transcript.append(f"$ python {rel}\n{body}")
            if proc.returncode != 0:
                failures += 1
    (OUTPUT / "TRANSCRIPT.txt").write_text(
        "\n".join(transcript), encoding="utf-8", newline="\n"
    )
    for lesson in plan.lessons:
        src = BUILD / lesson.slug / "out"
        if src.is_dir():
            dst = OUTPUT / f"{lesson.slug}__artifacts"
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
    return failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", action="store_true", help="run the build-alongs and fill output/")
    ap.add_argument("--only-verify", action="store_true", help="skip generation")
    args = ap.parse_args()

    config = json.loads((AGENT / "config.json").read_text(encoding="utf-8"))
    if not args.only_verify:
        client = build_client(config)
        print(f"generator: model={config['model']} mode={client.mode}")
        PLAN.mkdir(parents=True, exist_ok=True)
        generate(Generator(client, config), config)
        print(f"\n{client.calls} model turns; log at agent/run_log.jsonl")

    if args.verify or args.only_verify:
        print("\n[verify] running the generated build-alongs")
        failures = verify()
        print(f"[verify] {'all steps passed' if not failures else f'{failures} step(s) failed'}")
        return 1 if failures else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
