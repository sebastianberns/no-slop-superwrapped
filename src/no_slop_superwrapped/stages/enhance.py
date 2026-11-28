"""Brief → EnhancedBrief: brand guide, asset gathering, brand + product understanding.

Live mode:
  1. Python fetches the brand's site (text, meta tags, CSS colours, image URLs)
  2. the enhancement skill (.claude/skills/$NOSLOP_ENHANCE_SKILL/SKILL.md, default
     "brief-enhancement") runs through fal with that as input, plus web search
  3. if no skill is checked in yet, a built-in instruction does the same job
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from pydantic import BaseModel, Field

from .. import site, skills
from ..context import RunContext
from ..contracts import Asset, BrandKit, Brief, EnhancedBrief, Product

SKILL = skills.skill_name("NOSLOP_ENHANCE_SKILL", "brief-enhancement")
WEB_SEARCH = os.environ.get("NOSLOP_WEB_SEARCH", "1") == "1"

TASK = """\
Enhance this creative brief for a 15-20 second promotional video. Produce the brand
guide (palette as hex, typography, voice, visual signatures, dos and don'ts), product
understanding (what it is, key features that can be shown on screen), the campaign
objective and target audience (infer them if the brief doesn't state them, and record
every inference in `assumptions`), and the brand assets worth using: pick real image URLs
from the fetched site only, never invent URLs. Asset ids are short kebab-case names.
"""

BUILTIN_INSTRUCTIONS = """\
# Skill: brief-enhancement (built-in fallback)

You are a brand strategist preparing a brief for a creative team. Be concrete and
specific to this brand: exact colours, the product's physical and functional details,
the tone the brand actually uses. Prefer facts from the fetched website; use web search
to fill gaps; mark anything inferred as an assumption.
"""


class EnhancementDraft(BaseModel):
    brand_summary: str
    brand_kit: BrandKit
    products: list[Product]
    objective: str
    audience: str
    assets: list[Asset] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)


def load_brief(path: str | Path) -> Brief:
    path = Path(path)
    raw = path.read_text()
    name = re.search(r"^#\s+(.+)$", raw, re.M)
    url = re.search(r"^URL:\s*(\S+)", raw, re.M)
    body = [ln for ln in raw.splitlines() if ln.strip() and not ln.startswith(("#", "URL:"))]
    return Brief(
        slug=path.stem,
        name=name.group(1).strip() if name else path.stem,
        url=url.group(1) if url else None,
        description=" ".join(body).strip(),
        raw=raw,
    )


def run(brief: Brief, ctx: RunContext) -> EnhancedBrief:
    if ctx.dry_run:
        return _dummy(brief, ctx)

    with ctx.tracer.step("enhance.fetch_site", inputs={"url": brief.url}) as step:
        page = site.fetch(brief.url) if brief.url else {"error": "no URL in brief"}
        step.outputs = {k: v for k, v in page.items() if k != "text"}

    skill = skills.find(SKILL)
    name = skill.name if skill else f"{SKILL} (built-in fallback)"
    with ctx.tracer.step("enhance.skill", inputs={"skill": name, "web_search": WEB_SEARCH}) as step:
        if skill is None:
            skill = skills.Skill(name=SKILL, path=Path("."), description="built-in",
                                 instructions=BUILTIN_INSTRUCTIONS)
        draft = skills.run(skill, TASK, {"brief": brief.raw, "website": page},
                           EnhancementDraft, web_search=WEB_SEARCH)
        found = set(page.get("image_urls", []))
        assets = [a for a in draft.assets if a.uri in found]  # drop invented URLs
        out = EnhancedBrief(brief=brief, **draft.model_dump(exclude={"assets"}), assets=assets)
        step.outputs = {"enhanced_brief": out.model_dump(exclude={"brief"}),
                        "dropped_assets": [a.uri for a in draft.assets if a.uri not in found]}
        return out


def _dummy(brief: Brief, ctx: RunContext) -> EnhancedBrief:
    with ctx.tracer.step("enhance", inputs={"brief": brief.slug}) as step:
        out = EnhancedBrief(
            brief=brief,
            brand_summary=brief.description,
            brand_kit=BrandKit(),
            products=[Product(name=brief.name, description=brief.description)],
            objective="Drive awareness and desire for the product (inferred: brief states none)",
            audience="Inferred from brand positioning (brief states none)",
            assumptions=["dry-run: objective and audience are placeholders"],
        )
        step.outputs = {"enhanced_brief": out.model_dump()}
        return out
