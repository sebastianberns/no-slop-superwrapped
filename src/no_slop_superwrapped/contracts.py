"""Data contracts passed between pipeline stages.

This is the one file every stage depends on. Change it deliberately and tell the team:
each stage reads the previous stage's model from JSON and writes its own.

    Brief ──enhance──▶ EnhancedBrief ──ideate──▶ StoryboardSet ──generate──▶ ClipSet ──assemble──▶ FinalVideo
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

# --------------------------------------------------------------------------- input


class Brief(BaseModel):
    """A brief exactly as passed in (briefs/*.md)."""

    slug: str
    name: str
    url: str | None = None
    description: str
    raw: str
    path: str | None = None  # the brief file, if it came from one


# --------------------------------------------------------------------------- enhance


class Asset(BaseModel):
    id: str
    kind: Literal["logo", "product_image", "lifestyle_image", "video", "font", "other"]
    uri: str  # where it came from (source URL), or a local path
    description: str = ""
    owner: Literal["brand", "third_party"] = "brand"  # e.g. partner logos on the brand's site
    local_path: str | None = None  # downloaded copy inside the run dir (product reference images)
    # Set when the asset lives in the fal Assets library (see assets.py)
    fal_asset_id: str | None = None
    fal_url: str | None = None  # fal-hosted copy; preferred over uri for model calls
    fal_vector_id: str | None = None
    fal_character_id: str | None = None  # product registered as a fal "character" for consistency


class BrandKit(BaseModel):
    palette: list[str] = Field(default_factory=list, description="Hex colours, primary first")
    typography: list[str] = Field(default_factory=list)
    voice: str = ""
    visual_signatures: list[str] = Field(
        default_factory=list, description="Recognisable cues: shapes, textures, motifs"
    )
    sonic_signatures: list[str] = Field(
        default_factory=list, description="Recognisable sounds: product sounds, jingles, foley"
    )
    dos: list[str] = Field(default_factory=list)
    donts: list[str] = Field(default_factory=list)


class Product(BaseModel):
    name: str
    description: str
    key_features: list[str] = Field(default_factory=list)
    asset_ids: list[str] = Field(default_factory=list)


class EnhancedBrief(BaseModel):
    brief: Brief
    brand_summary: str
    brand_kit: BrandKit
    products: list[Product]
    product_truth: str = Field(
        default="", description="The one true, filmable thing the product does for people")
    objective: str
    audience: str
    assets: list[Asset] = Field(default_factory=list)
    assumptions: list[str] = Field(
        default_factory=list, description="Anything inferred rather than stated in the brief"
    )
    brand_guide: str = ""  # BRAND.md from the brand-extract kit: the brand's own rules, verbatim
    brandkit_dir: str | None = None  # outputs/<slug>/brandkit, if one was used


# --------------------------------------------------------------------------- ideate


class Territory(BaseModel):
    """The creative direction a concept was forced into. Sampled per run for diversity."""

    format: str  # e.g. "macro product", "stop-motion", "POV", "surreal"
    tone: str  # e.g. "deadpan", "euphoric", "cinematic"
    structure: str  # e.g. "reveal", "transformation", "loop"
    emotional_arc: str | None = None  # optional VAD-style intent, e.g. "calm → spike → warm"


class Concept(BaseModel):
    id: str
    title: str
    logline: str
    territory: Territory
    hook: str  # what happens in the first ~1.5s
    rationale: str
    detail: dict[str, Any] = Field(default_factory=dict)  # full whats-good concept JSON
    critique: dict[str, Any] = Field(default_factory=dict)  # whats-good concept critique + score


class Shot(BaseModel):
    id: str
    duration_s: float = Field(description="Seconds; ideation checks keep it within 1.5-6")
    purpose: Literal["hook", "build", "product", "payoff", "endcard"]
    render: Literal["t2v", "i2v", "image_kenburns"] = "i2v"
    keyframe_prompt: str  # still image prompt (used for i2v / image_kenburns)
    motion_prompt: str  # camera + action prompt for the video model
    framing: str = ""
    camera: str = ""
    lighting: str = ""
    palette: list[str] = Field(default_factory=list)
    reference_asset_ids: list[str] = Field(default_factory=list)
    overlay_text: str | None = None  # added in post, never generated in-video
    finishing: str | None = None  # finishing-layer work in post: type, end frame, compositing a
    # real UI screenshot (by asset id). Never asked of the image/video model.
    audio: str = ""
    voiceover: str | None = None  # spoken line for this shot, only when the concept calls for a voice
    transition_out: str = "cut"
    continuity_anchors: list[str] = Field(default_factory=list)


class Storyboard(BaseModel):
    concept: Concept
    aspect_ratio: Literal["16:9", "9:16", "1:1"] = "16:9"  # whats-good spec: 16:9, 1080p
    music_brief: str = ""
    shots: list[Shot]
    scores: dict[str, float] = Field(default_factory=dict)
    critique_notes: list[str] = Field(default_factory=list)

    @property
    def duration_s(self) -> float:
        return sum(s.duration_s for s in self.shots)


class StoryboardSet(BaseModel):
    enhanced: EnhancedBrief
    storyboards: list[Storyboard]  # ranked, best first
    rejected: list[Concept] = Field(default_factory=list)

    @property
    def chosen(self) -> Storyboard:
        return self.storyboards[0]


# --------------------------------------------------------------------------- generate


class Clip(BaseModel):
    shot_id: str
    uri: str  # local path after download
    model: str | None = None
    keyframe_uri: str | None = None
    duration_s: float


class ClipSet(BaseModel):
    storyboard: Storyboard
    clips: list[Clip]
    enhanced: EnhancedBrief | None = None  # brand assets + kit for the finishing layer


# --------------------------------------------------------------------------- assemble


class FinalVideo(BaseModel):
    path: str
    duration_s: float
    storyboard_title: str
    contact_sheet: str | None = None
    layers: dict[str, Any] = Field(default_factory=dict)  # foley, voice-over and finishing actually laid
    critique: dict[str, Any] = Field(default_factory=dict)  # whats-good "final" stage + score
    # sound.analyse() output for the track used: source, artist/title, section, drop, cuts, beats
    music: dict[str, Any] = Field(default_factory=dict)
