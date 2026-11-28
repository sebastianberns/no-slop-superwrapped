"""The "what's good" store: rubric principles + case studies.

Ideation and critique depend only on the GoodnessStore protocol.

- YamlGoodnessStore: the base rubric in rules.yaml (always loaded)
- SkillGoodnessStore: runs the "what's good" skill (.claude/skills/$NOSLOP_GOODNESS_SKILL,
  default "whats-good") once per brief through fal, and adds its brand-specific
  principles and case studies on top of the base rubric
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Protocol

import yaml
from pydantic import BaseModel, Field

from .. import skills

if TYPE_CHECKING:
    from ..context import RunContext
    from ..contracts import EnhancedBrief

SKILL = skills.skill_name("NOSLOP_GOODNESS_SKILL", "whats-good")
WEB_SEARCH = os.environ.get("NOSLOP_WEB_SEARCH", "1") == "1"


class Principle(BaseModel):
    id: str
    text: str
    applies_to: list[str]  # "concept", "storyboard", "overlay_text", ...
    weight: float = 1.0
    source: str  # where the idea came from (see prior-art/REGISTER.md)


class CaseStudy(BaseModel):
    brand: str
    title: str
    why_it_worked: str
    url: str | None = None


class GoodnessStore(Protocol):
    def principles(self) -> list[Principle]: ...
    def case_studies(self, query: str, k: int = 5) -> list[CaseStudy]: ...


class YamlGoodnessStore:
    def __init__(self, path: Path):
        data = yaml.safe_load(path.read_text())
        self._principles = [Principle(**p) for p in data.get("principles", [])]
        self._cases = [CaseStudy(**c) for c in data.get("case_studies", [])]

    def principles(self) -> list[Principle]:
        return self._principles

    def case_studies(self, query: str, k: int = 5) -> list[CaseStudy]:
        return self._cases[:k]


# --------------------------------------------------------------------------- skill-backed


class PrincipleDraft(BaseModel):
    id: str = Field(description="short kebab-case id, unique")
    text: str
    applies_to: list[Literal["concept", "storyboard", "overlay_text"]]
    weight: float = Field(description="0.5 to 2.0")


class GoodnessPack(BaseModel):
    principles: list[PrincipleDraft] = Field(description="Brand- and category-specific rules, 3-8")
    case_studies: list[CaseStudy] = Field(
        description="Real campaigns only, with a URL; omit any you can't verify")


TASK = """\
For the brief below, define what a great 15-20 second video for this brand would have to
get right: brand- and category-specific principles (beyond generic advice already covered
by <base_rubric>), and real case studies of campaigns that worked for this brand, its
category or its audience, with why they worked.
"""


class SkillGoodnessStore:
    def __init__(self, base: YamlGoodnessStore, pack: GoodnessPack, skill_name: str):
        base_ids = {p.id for p in base.principles()}
        extra = [Principle(**p.model_dump(), source=f"skill:{skill_name}")
                 for p in pack.principles if p.id not in base_ids]
        self._principles = base.principles() + extra
        self._cases = base.case_studies("", k=100) + pack.case_studies

    def principles(self) -> list[Principle]:
        return self._principles

    def case_studies(self, query: str, k: int = 5) -> list[CaseStudy]:
        return self._cases[:k]


def load_store(enhanced: "EnhancedBrief | None" = None,
               ctx: "RunContext | None" = None) -> GoodnessStore:
    base = YamlGoodnessStore(Path(__file__).with_name("rules.yaml"))
    skill = skills.find(SKILL)
    if skill is None or enhanced is None or ctx is None or ctx.dry_run:
        return base
    with ctx.tracer.step("goodness.skill", inputs={"skill": skill.name}) as step:
        pack = skills.run(
            skill, TASK,
            {"enhanced_brief": enhanced.model_dump(exclude={"brief": {"raw"}}),
             "base_rubric": [p.model_dump() for p in base.principles()]},
            GoodnessPack, web_search=WEB_SEARCH,
        )
        step.outputs = pack.model_dump()
    return SkillGoodnessStore(base, pack, skill.name)
