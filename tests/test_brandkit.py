"""brand-extract kit → EnhancedBrief: reuse a valid kit, map tokens and assets, merge understanding."""

import json
from pathlib import Path

from no_slop_superwrapped import brandkit, llm, skills
from no_slop_superwrapped.context import RunContext
from no_slop_superwrapped.contracts import Product
from no_slop_superwrapped.stages import enhance

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = ["Overview", "Brand vibe and audience", "Visual theme", "Logo", "Color", "Typography",
            "Voice and tone", "Imagery and video", "Layout and components", "Dos and don'ts",
            "Agent prompt guide", "Provenance"]


def make_kit(kit: Path) -> None:
    for rel in ("logos/logo-primary.svg", "imagery/app-screenshot.webp", "imagery/hero-art.webp"):
        (kit / rel).parent.mkdir(parents=True, exist_ok=True)
        (kit / rel).write_bytes(b"x")
    brand = {
        "name": "Granola", "sourceUrl": "https://www.granola.ai", "capturedAt": "2026-11-28",
        "logo": {"primary": "logos/logo-primary.svg", "notes": "clear space 1x"},
        "colors": [{"role": "background", "hex": "#f7f7f2"}, {"role": "foreground", "hex": "#292929"},
                   {"role": "accent", "hex": "#5b6f00"}],
        "contrast": [{"fg": "foreground", "bg": "background", "ratio": 13.1, "aa": True}],
        "typography": {"display": {"family": "Quadrant", "fallbacks": ["Newsreader"]},
                       "body": {"family": "KMR Melange Grotesk"}},
        "voice": {"tone": "calm, understated", "adjectives": ["warm"], "examples": [{"text": "Post-meeting admin, done."}],
                  "vocabulary": {"avoid": ["revolutionary"]}},
        "imagery": {"style": "tactile analogue art", "samples": [
            {"file": "imagery/app-screenshot.webp", "kind": "product screenshot", "caption": "enhanced notes"},
            {"file": "imagery/hero-art.webp", "kind": "hero", "caption": "rock art"}]},
    }
    (kit / "brand.json").write_text(json.dumps(brand))
    (kit / "BRAND.md").write_text("# Granola brand guide\n\n" + "\n\n".join(f"## {s}\ntext" for s in SECTIONS))


def test_validate_and_mapping(tmp_path):
    make_kit(tmp_path)
    ok, out = brandkit.validate(tmp_path)
    assert ok, out
    brand, guide = brandkit.load(tmp_path)
    kit = brandkit.to_brand_kit(brand)
    assert kit.palette[0] == "#5b6f00"  # accent first
    assert kit.typography[0].startswith("display: Quadrant (fallbacks: Newsreader)")
    assert "Post-meeting admin, done." in kit.voice and "revolutionary" in kit.donts
    assets = {a.id: a for a in brandkit.to_assets(brand, tmp_path)}
    assert assets["logo-primary"].kind == "logo"
    assert assets["app-screenshot"].kind == "product_image"
    assert assets["hero-art"].kind == "lifestyle_image"
    assert all(Path(a.local_path).is_file() for a in assets.values())


def test_enhance_reuses_valid_kit_and_merges_understanding(tmp_path, monkeypatch):
    monkeypatch.setattr(brandkit, "OUTPUTS", tmp_path / "outputs")
    make_kit(tmp_path / "outputs" / "04-granola" / "brandkit")
    monkeypatch.setattr(enhance, "MODE", "brandkit")
    monkeypatch.setattr(skills, "run_local", lambda *a, **k: (_ for _ in ()).throw(AssertionError("should reuse")))
    seen = {}

    def fake(prompt, schema, **kw):
        seen["prompt"] = prompt
        return enhance.Understanding(
            brand_summary="s", products=[Product(name="Granola", description="notepad")],
            product_truth="three messy words become notes", objective="o", audience="a",
            visual_signatures=["notes expanding"], sonic_signatures=["soft typing"],
            dos=["show the notes"], donts=["no bots"], assumptions=["objective inferred"])

    monkeypatch.setattr(llm, "structured", fake)
    ctx = RunContext.create("04-granola", "b", run_dir=tmp_path / "run")
    out = enhance.run(enhance.load_brief(ROOT / "briefs/04-granola.md"), ctx)

    assert "Agent prompt guide" in seen["prompt"]  # BRAND.md was given to the model
    assert out.brand_kit.palette[0] == "#5b6f00"  # measured, not from the LLM
    assert out.brand_kit.sonic_signatures == ["soft typing"]
    assert set(out.brand_kit.donts) == {"revolutionary", "no bots"}
    assert out.product_truth == "three messy words become notes"
    assert {a.id for a in out.assets} == {"logo-primary", "app-screenshot", "hero-art"}
    assert out.brand_guide.startswith("# Granola brand guide")
    trace = json.loads((ctx.run_dir / "traces.json").read_text())
    extract = next(s for s in trace["steps"] if s["name"] == "enhance.brand_extract")
    assert extract["outputs"] == {"reused": True}
