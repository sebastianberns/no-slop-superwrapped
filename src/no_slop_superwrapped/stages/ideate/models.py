"""Schemas the LLM fills in during ideation (internal to this stage).

Concepts follow the whats-good skill's concept schema (SKILL.md, Mode 1).
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from ...contracts import Shot


class Constraints(BaseModel):
    style: str
    emotion: str
    narrative_shape: str


class Beat(BaseModel):
    t: str = Field(description='Time range, e.g. "0-2s"')
    visual: str
    camera: str
    sound: str
    type: str = Field(description='On-screen type added in post, or "none"')
    needs_product_ref: bool


class WGConcept(BaseModel):
    concept_id: str
    constraints: Constraints
    idea: str = Field(description="One sentence a stranger could retell")
    logline: str
    brand_device: str = Field(description="The one ownable sound/gesture/colour moment")
    beats: list[Beat]
    sound_plan: str = Field(description="Music character (melodic), key foley, silence moments")
    end_frame: str
    risks: list[str] = Field(description="Where generation could break and the fallback")


class WGConceptBatch(BaseModel):
    concepts: list[WGConcept]


class StoryboardDraft(BaseModel):
    music_brief: str = Field(description="Genre, tempo (BPM), instrumentation, and where it hits")
    shots: list[Shot]
