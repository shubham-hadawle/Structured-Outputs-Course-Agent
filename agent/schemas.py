"""Contracts for every structured stage of the generator.

The generator is itself a structured-output pipeline, which is the point: the
course teaches a schema -> validate -> repair loop, and the thing that wrote
the course runs one. Every stage below is validated before its result is
allowed to touch course/ or build/.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Strict(BaseModel):
    """Reject unknown keys everywhere. additionalProperties: false."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class BreakingPoint(Strict):
    id: str = Field(pattern=r"^BP\d$")
    name: str = Field(min_length=8, max_length=90)
    symptom: str = Field(min_length=40)
    why_it_persists: str = Field(min_length=40)


class BreakingPoints(Strict):
    topic: str
    audience: str
    breaking_points: list[BreakingPoint] = Field(min_length=3, max_length=6)

    @field_validator("breaking_points")
    @classmethod
    def unique_ids(cls, v: list[BreakingPoint]) -> list[BreakingPoint]:
        ids = [bp.id for bp in v]
        if len(set(ids)) != len(ids):
            raise ValueError(f"duplicate breaking point ids: {ids}")
        return v


class Checkpoint(Strict):
    id: str = Field(pattern=r"^C\d\.\d$")
    statement: str = Field(min_length=25)
    addresses: list[str] = Field(min_length=1)


class BuildAlong(Strict):
    name: str
    consumes: str
    produces: str
    minutes: int = Field(ge=5, le=20)


class LessonPlan(Strict):
    id: str = Field(pattern=r"^L\d$")
    slug: str = Field(pattern=r"^lesson-\d{2}-[a-z0-9-]+$")
    title: str
    promise: str = Field(min_length=30)
    teaches: list[str] = Field(min_length=1)
    assumes: list[str] = Field(default_factory=list)
    checkpoints: list[Checkpoint] = Field(min_length=1, max_length=3)
    build_along: BuildAlong


class CapstonePiece(Strict):
    lesson_id: str = Field(pattern=r"^L\d$")
    piece: str
    useful_alone_because: str = Field(min_length=25)


class CoursePlan(Strict):
    topic: str
    audience: str
    capstone: str = Field(min_length=40)
    capstone_split: list[CapstonePiece] = Field(min_length=2, max_length=3)
    lessons: list[LessonPlan] = Field(min_length=2, max_length=3)
    vocabulary: list[str] = Field(min_length=8)

    @field_validator("lessons")
    @classmethod
    def prerequisite_order(cls, lessons: list[LessonPlan]) -> list[LessonPlan]:
        """Lesson N may only assume something an earlier lesson taught."""
        taught: set[str] = set()
        for lesson in lessons:
            missing = [a for a in lesson.assumes if a not in taught]
            if missing:
                raise ValueError(
                    f"{lesson.id} assumes {missing} which no earlier lesson teaches"
                )
            taught.update(lesson.teaches)
        return lessons

    @field_validator("capstone_split")
    @classmethod
    def one_piece_per_lesson(cls, v: list[CapstonePiece]) -> list[CapstonePiece]:
        ids = [p.lesson_id for p in v]
        if len(set(ids)) != len(ids):
            raise ValueError(f"capstone split must be one piece per lesson, got {ids}")
        return v


class SectionSpec(Strict):
    id: str = Field(pattern=r"^\d\.\d$")
    title: str = Field(min_length=6, max_length=80)
    one_idea: str = Field(min_length=25)
    covers: list[str] = Field(default_factory=list)
    target_words: int = Field(ge=300, le=500)


class LessonOutline(Strict):
    lesson_id: str = Field(pattern=r"^L\d$")
    sections: list[SectionSpec] = Field(min_length=3, max_length=5)
    diagram_brief: str = Field(min_length=25)
    diagram_after: str = Field(pattern=r"^\d\.\d$")


class CritiqueFinding(Strict):
    severity: Literal["blocker", "warning"]
    where: str
    finding: str = Field(min_length=20)
    action: str = Field(min_length=10)


class Critique(Strict):
    prerequisite_order_ok: bool
    checkpoints_covered: list[str]
    artifacts_compound: bool
    findings: list[CritiqueFinding]
    verdict: Literal["ship", "revise"]
