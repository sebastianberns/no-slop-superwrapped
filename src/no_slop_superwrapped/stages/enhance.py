"""Brief → EnhancedBrief: brand guide, asset gathering, brand + product understanding.

TODO(owner): live implementation (fetch site, extract palette/fonts/assets, Claude summary).
"""

from __future__ import annotations

import re
from pathlib import Path

from ..context import RunContext
from ..contracts import BrandKit, Brief, EnhancedBrief, Product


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
    with ctx.tracer.step("enhance", inputs={"brief": brief.slug}) as step:
        if not ctx.dry_run:
            raise NotImplementedError("enhance: live mode not built yet; use --dry-run")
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
