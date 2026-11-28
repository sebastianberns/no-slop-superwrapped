"""Schemas Claude fills in during ideation (internal to this stage).

Kept free of dict/map fields so they work with structured outputs.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from ...contracts import Shot


class Strategy(BaseModel):
    proposition: str = Field(description="The single thing the film must make people feel or believe, in under 15 words")
    insight: str = Field(description="A human truth about the audience that the proposition answers")
    tension: str = Field(description="A cultural or category tension the film can push against")
    product_truths: list[str] = Field(description="Concrete, filmable facts about the product: what it looks like and does")
    brand_cues: list[str] = Field(description="Recognisable brand cues that must appear: colours, shapes, sounds, the product itself")
    audience_moment: str = Field(description="Where and how the audience will meet this film, e.g. vertical feed, sound off, thumb hovering")
    avoid: list[str] = Field(description="Category clichés and tropes this film must not use")
    aspect_ratio: Literal["16:9", "9:16", "1:1"]


class ConceptDraft(BaseModel):
    territory_index: int = Field(description="Index of the assigned territory this concept answers")
    title: str
    logline: str = Field(description="The whole film in one or two sentences")
    hook: str = Field(description="Exactly what is on screen in the first 1.5 seconds")
    payoff: str = Field(description="The final beat and what the viewer is left with")
    product_role: str = Field(description="How the product is seen doing its thing")
    rationale: str = Field(description="Why this works, tied to the insight")
    risks: list[str] = Field(description="What could go wrong when rendered with AI video models")


class ConceptBatch(BaseModel):
    concepts: list[ConceptDraft]


class RuleScore(BaseModel):
    rule_id: str
    score: float = Field(description="0 to 10")
    note: str = Field(description="One short sentence of evidence")


class ConceptJudgement(BaseModel):
    concept_id: str
    rule_scores: list[RuleScore]
    feasibility: float = Field(description="0 to 10: can today's image/video models render this convincingly?")
    distinctiveness: float = Field(description="0 to 10: how different from the other concepts and from category norms")
    verdict: str


class JudgeBatch(BaseModel):
    judgements: list[ConceptJudgement]


class StoryboardDraft(BaseModel):
    aspect_ratio: Literal["16:9", "9:16", "1:1"]
    music_brief: str = Field(description="Genre, tempo (BPM), instrumentation, and where it hits")
    shots: list[Shot]


class Issue(BaseModel):
    shot_id: str | None = Field(description="Shot this applies to, or null for the whole film")
    rule_id: str | None = None
    problem: str
    fix: str


class Critique(BaseModel):
    rule_scores: list[RuleScore]
    overall: float = Field(description="0 to 10: would a demanding creative director ship this?")
    issues: list[Issue] = Field(description="Most important first; empty if nothing material")
    strongest_moment: str
