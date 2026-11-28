"""The "what's good" store: rubric principles + case studies.

Ideation and critique depend only on the GoodnessStore protocol, so the stub
(rules.yaml) can be swapped for a real store without touching the stages.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

import yaml
from pydantic import BaseModel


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
        return self._cases[:k]  # TODO: real retrieval


def load_store() -> GoodnessStore:
    return YamlGoodnessStore(Path(__file__).with_name("rules.yaml"))
