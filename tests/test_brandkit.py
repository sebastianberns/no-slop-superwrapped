import json

from no_slop_superwrapped import brandkit
from no_slop_superwrapped.stages.generate import _RefUploads
from no_slop_superwrapped.stages.ideate.steps import _assets
from no_slop_superwrapped.contracts import Brief, EnhancedBrief, BrandKit

KIT = {"name": "Acme", "logo": {"primary": "logo"},
       "imagery": {"samples": [{"asset": "shot", "kind": "product-ui"}]},
       "assets": [
           {"id": "logo", "type": "image", "url": "https://a.com/l.svg", "fal_asset_id": "A1", "fal_url": "https://v3b.fal.media/l.png"},
           {"id": "shot", "type": "image", "url": "https://a.com/s.png", "fal_asset_id": "A2", "fal_url": "https://v3b.fal.media/s.png"},
           {"id": "unreg", "type": "image", "url": "https://a.com/u.png"}]}


def test_kit_assets_flow_to_ideate_and_generate(tmp_path):
    d = tmp_path / "acme" / "brandkit"; d.mkdir(parents=True)
    (d / "brand.json").write_text(json.dumps(KIT))
    kit = brandkit.load("acme", tmp_path)
    found = brandkit.assets(kit)
    assert [(a.id, a.kind) for a in found] == [("logo", "logo"), ("shot", "product_image")]
    eb = EnhancedBrief(brief=Brief(slug="acme", name="Acme", description="", raw=""), brand_summary="",
                       brand_kit=BrandKit(), products=[], objective="", audience="", assets=found)
    assert all(a["has_reference_image"] for a in _assets(eb))
    assert _RefUploads(eb).url("logo") == "https://v3b.fal.media/l.png"
