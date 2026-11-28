"""Load the brand-extract kit (outputs/<slug>/brandkit/brand.json) and its fal-registered assets.

The `brand-extract` skill registers every logo/image/video in the fal Assets library and writes
`fal_asset_id` + `fal_url` into brand.json. Enhance turns those into `Asset`s so ideate and
generate use the fal-hosted copies.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .contracts import Asset

_PRODUCT_HINTS = ("product", "ui", "screenshot", "app", "device")


def load(slug: str, outputs: Path = Path("outputs")) -> dict[str, Any] | None:
    p = outputs / slug / "brandkit" / "brand.json"
    return json.loads(p.read_text()) if p.is_file() else None


def assets(kit: dict[str, Any]) -> list[Asset]:
    """Kit assets that are registered in fal, as pipeline Assets."""
    logo_ids = {v for k, v in (kit.get("logo") or {}).items() if k in ("primary", "mark") and v}
    logo_ids |= set((kit.get("logo") or {}).get("alternates") or [])
    sample_kind = {s["asset"]: s.get("kind", "") for s in (kit.get("imagery") or {}).get("samples", [])}
    out = []
    for a in kit.get("assets", []):
        if not (a.get("fal_asset_id") and a.get("fal_url")):
            continue
        if a["id"] in logo_ids:
            kind = "logo"
        elif a.get("type") == "video":
            kind = "video"
        elif any(h in sample_kind.get(a["id"], "").lower() for h in _PRODUCT_HINTS):
            kind = "product_image"
        else:
            kind = "lifestyle_image"
        out.append(Asset(id=a["id"], kind=kind, uri=a.get("url") or a["fal_url"],
                         description=a.get("caption", ""), fal_asset_id=a["fal_asset_id"],
                         fal_url=a["fal_url"]))
    return out


def summary(kit: dict[str, Any]) -> str:
    """Compact kit JSON for prompts (no raw asset lists; those are passed separately)."""
    keep = {k: kit[k] for k in ("name", "tagline", "description", "colors", "typography", "voice",
                                "imagery", "layout", "motion") if k in kit}
    return json.dumps(keep, indent=1, ensure_ascii=False)


def merge(found: list[Asset], kit_assets: list[Asset]) -> list[Asset]:
    """Kit assets win; keep model-found assets whose source URL the kit doesn't already cover."""
    seen = {a.uri for a in kit_assets} | {a.fal_url for a in kit_assets}
    ids = {a.id for a in kit_assets}
    return kit_assets + [a for a in found if a.uri not in seen and a.id not in ids]
