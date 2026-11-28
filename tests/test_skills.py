"""Skills run through fal: loading, enhancement stage, goodness store."""

from pathlib import Path

import pytest

from no_slop_superwrapped import llm, site, skills
from no_slop_superwrapped.context import RunContext
from no_slop_superwrapped.contracts import Asset, BrandKit, Product
from no_slop_superwrapped.stages import enhance

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def skill_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(skills, "SKILL_DIRS", [tmp_path])
    return tmp_path


def _write_skill(base: Path, name: str, body: str = "Do the thing well."):
    d = base / name
    (d / "references").mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: test skill\n---\n{body}\n")
    (d / "references" / "extra.md").write_text("Reference detail.")


def test_find_loads_body_and_references(skill_dir):
    _write_skill(skill_dir, "brief-enhancement")
    s = skills.find("brief-enhancement")
    assert s.description == "test skill"
    assert "Do the thing well." in s.instructions and "Reference detail." in s.instructions
    assert "---\nname:" not in s.instructions  # frontmatter stripped
    assert "non-interactively" in s.system_prompt()
    assert skills.find("missing") is None


def test_enhance_fal_mode_drops_invented_assets(skill_dir, monkeypatch, tmp_path):
    monkeypatch.setattr(enhance, "MODE", "fal")
    _write_skill(skill_dir, "brief-enhancement")
    monkeypatch.setattr(site, "fetch", lambda url: {
        "url": url, "text": "notes app", "image_urls": ["https://x.com/real.png"]})
    seen = {}

    def fake(prompt, schema, *, system=None, web_search=False, **kw):
        seen.update(system=system, prompt=prompt, web_search=web_search)
        return enhance.EnhancementDraft(
            brand_summary="s", brand_kit=BrandKit(palette=["#00ff00"]),
            products=[Product(name="p", description="d")], objective="o", audience="a",
            assets=[Asset(id="real", kind="logo", uri="https://x.com/real.png"),
                    Asset(id="fake", kind="logo", uri="https://x.com/made-up.png")])

    monkeypatch.setattr(llm, "structured", fake)
    ctx = RunContext.create("04-granola", "b", run_dir=tmp_path / "run")
    out = enhance.run(enhance.load_brief(ROOT / "briefs/04-granola.md"), ctx)

    assert "Do the thing well." in seen["system"] and seen["web_search"] is True
    assert "notes app" in seen["prompt"]
    assert [a.id for a in out.assets] == ["real"]
    assert out.brief.slug == "04-granola"


def test_enhance_local_mode_keeps_only_real_downloads(skill_dir, monkeypatch, tmp_path):
    _write_skill(skill_dir, "brief-enhancement")
    monkeypatch.setattr(enhance, "MODE", "local")
    monkeypatch.chdir(tmp_path)
    run_dir = Path("run")  # relative, as the CLI passes it
    seen = {}

    def fake_local(prompt, schema, *, workdir, **kw):
        seen["prompt"], seen["workdir"] = prompt, workdir
        (workdir / "product.png").write_bytes(b"png")
        return enhance.EnhancementDraft(
            brand_summary="s", brand_kit=BrandKit(), product_truth="t",
            products=[Product(name="p", description="d")], objective="o", audience="a",
            assets=[Asset(id="product", kind="product_image", uri="https://x.com/p.png",
                          local_path=str(workdir / "product.png")),
                    Asset(id="ghost", kind="logo", uri="https://x.com/l.png",
                          local_path=str(workdir / "missing.png")),
                    Asset(id="outside", kind="logo", uri="/etc/passwd",
                          local_path="/etc/passwd")])

    monkeypatch.setattr(skills, "run_local", fake_local)
    ctx = RunContext.create("04-granola", "b", run_dir=run_dir)
    out = enhance.run(enhance.load_brief(ROOT / "briefs/04-granola.md"), ctx)

    assert "Use the `brief-enhancement` skill" in seen["prompt"]
    assert seen["workdir"] == (tmp_path / "run" / "assets")
    by_id = {a.id: a for a in out.assets}
    assert by_id["product"].local_path.endswith("product.png")
    assert by_id["ghost"].local_path is None  # claimed a file that isn't there
    assert "outside" not in by_id  # not a URL and not a file in the run
    assert out.product_truth == "t"
