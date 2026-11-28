"""The "what's good" store: rubric principles + case studies.

Ideation and critique depend only on the GoodnessStore protocol.

- YamlGoodnessStore: the base rubric in rules.yaml (always loaded)
- the whats-good skill (.claude/skills/whats-good) will replace this; see load_store
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

import yaml
from pydantic import BaseModel


if TYPE_CHECKING:
    from ..context import RunContext
    from ..contracts import EnhancedBrief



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


def load_store(enhanced: "EnhancedBrief | None" = None,
               ctx: "RunContext | None" = None) -> GoodnessStore:
    """Base rubric for now. TODO: drive ideation/critique from .claude/skills/whats-good
    (its sample_constraints.py, critic_rubric.json and score.py) instead."""
    return YamlGoodnessStore(Path(__file__).with_name("rules.yaml"))
