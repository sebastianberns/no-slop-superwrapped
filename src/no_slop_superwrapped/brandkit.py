"""Adapter for Sebastian's brand-extract skill (.claude/skills/brand-extract).

The skill measures a brand from its live site and writes a kit to outputs/<slug>/brandkit/:
brand.json (tokens), BRAND.md (guide for agents), logos/, imagery/, videos/, fonts/.
This module runs it (locally, in headless Claude Code, because it drives a browser and
curates files), validates the kit with the skill's own validate.py, and maps it onto
our contracts. Kits are reused across runs once they validate.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from . import skills
from .contracts import Asset, BrandKit, Brief
from .trace import record_call

ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = ROOT / ".claude" / "skills" / "brand-extract"
OUTPUTS = ROOT / "outputs"
TIMEOUT_S = 1500

TOOLS = [
    "Read", "Write", "Edit", "Glob", "Grep", "WebFetch",
    "Bash(python3:*)", "Bash(npx agent-browser:*)", "Bash(agent-browser:*)",
    "Bash(curl:*)", "Bash(mkdir:*)", "Bash(cp:*)", "Bash(mv:*)", "Bash(ls:*)",
    "Bash(file:*)", "Bash(ffprobe:*)", "Bash(identify:*)",
]

PROMPT = """\
Use the `brand-extract` skill on the brief file {brief_path} (slug `{slug}`).

You are running non-interactively inside an automated pipeline:
- Write the kit to {kit_dir} exactly (it does not exist yet; create it).
- Do not ask questions. If the site has an anti-bot wall, fall back to public knowledge and
  mark those values "(from brand knowledge)" as the skill describes.
- Do not delete files (no rm): leave leftover candidate folders under _evidence/ in place.
- Shell commands must be single commands (no `cd`, `&&`, `;`, pipes or loops); use absolute
  paths. Run Python scripts as `python3 <absolute path>`.
- Finish by running `python3 {validate} {kit_dir}` and fixing problems until it prints OK.

Your final answer is the JSON object: the kit directory, the validator's last output, what
was measured versus inferred, and any gaps.
"""


class ExtractReport(BaseModel):
    kit_dir: str
    validate_output: str
    measured: list[str]
    inferred: list[str]
    gaps: list[str]


def kit_dir(slug: str) -> Path:
    return OUTPUTS / slug / "brandkit"


def validate(kit: Path) -> tuple[bool, str]:
    proc = subprocess.run([sys.executable, str(SKILL_DIR / "scripts" / "validate.py"), str(kit)],
                          capture_output=True, text=True)
    out = (proc.stdout + proc.stderr).strip()
    record_call("brand-extract:validate.py", {"kit": str(kit)}, {"ok": proc.returncode == 0,
                                                                  "output": out})
    return proc.returncode == 0, out


def extract(brief: Brief, kit: Path) -> ExtractReport:
    if not brief.path:
        raise ValueError("brand-extract needs the brief file path")
    prompt = PROMPT.format(brief_path=brief.path, slug=brief.slug, kit_dir=kit.resolve(),
                           validate=SKILL_DIR / "scripts" / "validate.py")
    kit.parent.mkdir(parents=True, exist_ok=True)
    return skills.run_local(prompt, ExtractReport, workdir=kit.parent.resolve(),
                            allowed_tools=TOOLS, timeout_s=TIMEOUT_S)


def load(kit: Path) -> tuple[dict[str, Any], str]:
    brand = json.loads((kit / "brand.json").read_text())
    guide = (kit / "BRAND.md").read_text() if (kit / "BRAND.md").exists() else ""
    return brand, guide


# --------------------------------------------------------------------------- mapping


def to_brand_kit(brand: dict[str, Any]) -> BrandKit:
    """Measured tokens → BrandKit. Signatures, dos and don'ts are filled in later by the
    understanding step (they need judgement)."""
    colors = brand.get("colors", [])
    order = ["accent", "background", "foreground", "accent-secondary", "surface", "muted", "border"]
    colors = sorted(colors, key=lambda c: order.index(c.get("role")) if c.get("role") in order else 99)
    typo = brand.get("typography", {})
    faces = []
    for role in ("display", "body", "mono"):
        t = typo.get(role) or {}
        if t.get("family"):
            fb = ", ".join(t.get("fallbacks") or [])
            faces.append(f"{role}: {t['family']}" + (f" (fallbacks: {fb})" if fb else "")
                         + (f". {t['notes']}" if t.get("notes") else ""))
    voice = brand.get("voice", {})
    voice_txt = "; ".join(filter(None, [
        voice.get("tone"),
        f"adjectives: {', '.join(voice['adjectives'])}" if voice.get("adjectives") else "",
        f"person: {voice['person']}" if voice.get("person") else "",
        f"casing: {voice['casing']}" if voice.get("casing") else "",
        "examples: " + " / ".join(f'"{e["text"]}"' for e in voice.get("examples", [])[:5])
        if voice.get("examples") else "",
    ]))
    imagery = brand.get("imagery", {})
    visual = [s for s in [imagery.get("style"), imagery.get("treatment")] if s]
    visual += list((brand.get("layout") or {}).get("postureRules") or [])
    return BrandKit(
        palette=[c["hex"] for c in colors if c.get("hex")],
        typography=faces,
        voice=voice_txt,
        visual_signatures=visual,
        donts=list(voice.get("vocabulary", {}).get("avoid") or []) + list(imagery.get("avoid") or []),
    )


def to_assets(brand: dict[str, Any], kit: Path) -> list[Asset]:
    """Logos, imagery samples and videos in the kit → reference assets with local paths."""
    out: list[Asset] = []
    seen: set[str] = set()

    def add(rel: str | None, kind: str, description: str) -> None:
        if not rel:
            return
        path = (kit / rel).resolve()
        if not path.is_file() or str(path) in seen:
            return
        seen.add(str(path))
        stem = Path(rel).stem.lower().replace("_", "-").replace(" ", "-")
        aid = stem if stem not in {a.id for a in out} else f"{stem}-{len(out)}"
        out.append(Asset(id=aid, kind=kind, uri=brand.get("sourceUrl", ""), description=description,
                         owner="brand", local_path=str(path)))

    logo = brand.get("logo", {})
    add(logo.get("primary"), "logo", f"Primary logo. {logo.get('notes', '')}".strip())
    add(logo.get("mark"), "logo", "Logo mark / symbol")
    for alt in logo.get("alternates") or []:
        add(alt, "logo", "Alternate logo")
    for s in (brand.get("imagery") or {}).get("samples", []):
        kind = (s.get("kind") or "").lower()
        is_product = any(k in kind for k in ("product", "screenshot", "app", "ui"))
        add(s.get("file"), "product_image" if is_product else "lifestyle_image",
            f"{s.get('kind', '')}: {s.get('caption', '')}".strip(": "))
    for v in brand.get("videos") or []:
        add(v.get("file"), "video", v.get("caption", ""))
    return out
