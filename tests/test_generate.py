"""generate: reference-conditioned keyframes, whats-good keyframe gate, video for the winner."""

from pathlib import Path

from no_slop_superwrapped import fal, whatsgood
from no_slop_superwrapped.context import RunContext
from no_slop_superwrapped.contracts import (Asset, BrandKit, Brief, Concept, EnhancedBrief, Shot,
                                            Storyboard, StoryboardSet, Territory)
from no_slop_superwrapped.stages import generate

KF = [c["id"] for c in whatsgood.rubric()["stages"]["keyframes"]["criteria"]]


def _board(cid, refs=()):
    c = Concept(id=cid, title=cid, logline="", hook="", rationale="",
                territory=Territory(format="f", tone="t", structure="s"))
    return Storyboard(concept=c, shots=[
        Shot(id=f"{cid}-s1", duration_s=2.5, purpose="hook", keyframe_prompt="k", motion_prompt="m",
             reference_asset_ids=list(refs)),
        Shot(id=f"{cid}-s2", duration_s=4, purpose="payoff", keyframe_prompt="k", motion_prompt="m",
             render="image_kenburns")])


def test_keyframe_gate_renders_only_the_winner(tmp_path, monkeypatch):
    ref = tmp_path / "product.png"
    ref.write_bytes(b"png")
    enhanced = EnhancedBrief(
        brief=Brief(slug="x", name="x", description="d", raw="r"), brand_summary="s",
        brand_kit=BrandKit(), products=[], objective="o", audience="a",
        assets=[Asset(id="product", kind="product_image", uri="https://x/p.png", local_path=str(ref))])
    boards = StoryboardSet(enhanced=enhanced, storyboards=[_board("c1", ["product"]), _board("c2")])
    calls = []

    def run(app, args):
        calls.append((app, args))
        if "image-to-video" in app:
            return {"video": {"url": "https://fal/v.mp4"}}
        return {"images": [{"url": f"https://fal/{len(calls)}.jpg"}]}

    def download(url, dest):
        dest.parent.mkdir(parents=True, exist_ok=True)
        if url.endswith(".jpg"):  # a real image so the ffmpeg zoom works
            import subprocess
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                            "color=c=red:s=64x36", "-frames:v", "1", str(dest)], check=True)
        else:
            dest.write_bytes(b"mp4")
        return dest

    monkeypatch.setattr(fal, "run", run)
    monkeypatch.setattr(fal, "upload", lambda p: "https://fal/uploaded-ref.png")
    monkeypatch.setattr(fal, "download", download)

    def critique(stage, material, image_urls=None, **kw):
        assert stage == "keyframes" and len(image_urls) == 2
        good = '"id": "c2"' in material
        return whatsgood.CritiqueBatch(critiques=[whatsgood.Critique(
            item_id="x", top_fix="f",
            scores=[whatsgood.CriterionScore(criterion=c, score=5 if good else 2, evidence="e") for c in KF])])

    monkeypatch.setattr(whatsgood, "critique", critique)
    ctx = RunContext.create("x", "b", run_dir=tmp_path / "run")
    out = generate.run(boards, ctx)

    # shot 1 of each board first (c1-s1 from the product ref, c2-s1 text-to-image), then every
    # later shot is an edit of its board's shot 1
    ref_calls = [a for app, a in calls if app == generate.REF_IMAGE_MODEL]
    assert ref_calls[0]["image_urls"] == ["https://fal/uploaded-ref.png"]
    assert len(ref_calls) == 3 and sum(app == generate.IMAGE_MODEL for app, _ in calls) == 1
    chained = ref_calls[1:]
    assert all(c["image_urls"][0].startswith("https://fal/") and "opening frame" in c["prompt"] for c in chained)
    assert chained[0]["image_urls"] != ["https://fal/uploaded-ref.png"]
    assert out.storyboard.concept.id == "c2" and out.storyboard.scores["keyframes"] == 100
    videos = [a for app, a in calls if app == generate.VIDEO_MODEL]
    assert len(videos) == 1 and videos[0]["duration"] == 3  # c2-s1 only; s2 is a zoom
    assert [c.shot_id for c in out.clips] == ["c2-s1", "c2-s2"]


def test_prewarmed_keyframes_are_reused(tmp_path, monkeypatch):
    enhanced = EnhancedBrief(brief=Brief(slug="x", name="x", description="d", raw="r"),
                             brand_summary="s", brand_kit=BrandKit(), products=[], objective="o",
                             audience="a")
    board = _board("c1")
    image_calls = []

    def run(app, args):
        image_calls.append(app)
        return {"images": [{"url": "https://fal/k.jpg"}]}

    def download(url, dest):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"jpg")
        return dest

    monkeypatch.setattr(fal, "run", run)
    monkeypatch.setattr(fal, "download", download)
    ctx = RunContext.create("x", "b", run_dir=tmp_path / "run")
    generate.prewarm(board, enhanced, ctx)
    assert len(image_calls) == 2
    keyframes = generate._keyframes([board], generate._RefUploads(enhanced), ctx)
    assert len(image_calls) == 2 and set(keyframes) == {"c1-s1", "c1-s2"}  # all cache hits
    changed = board.model_copy(update={"shots": [board.shots[0].model_copy(update={"keyframe_prompt": "new"}),
                                                 board.shots[1]]})
    generate._keyframes([changed], generate._RefUploads(enhanced), ctx)
    assert len(image_calls) == 3  # only the changed shot re-renders


def test_remote_svg_reference_is_fetched_rasterised_and_uploaded(tmp_path, monkeypatch):
    import httpx
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><rect width="40" height="20" fill="#5b6f00"/></svg>'

    class R:
        content = svg
        def raise_for_status(self): pass

    monkeypatch.setattr(httpx, "get", lambda *a, **k: R())
    uploaded = []
    monkeypatch.setattr(fal, "upload", lambda p: uploaded.append(Path(p)) or "https://fal/u.png")
    enhanced = EnhancedBrief(brief=Brief(slug="x", name="x", description="d", raw="r"),
                             brand_summary="s", brand_kit=BrandKit(), products=[], objective="o",
                             audience="a", assets=[Asset(id="logo", kind="logo", uri="https://brand/logo.svg"),
                                                   Asset(id="loop", kind="video", uri="https://brand/l.mp4")])
    ctx = RunContext.create("x", "b", run_dir=tmp_path / "run")
    refs = generate._RefUploads(enhanced, ctx)
    assert refs.url("logo") == "https://fal/u.png"
    assert uploaded[0].suffix == ".png" and uploaded[0].stat().st_size > 0  # rendered SVG
    assert refs.url("loop") is None  # videos aren't image references


def test_composited_ui_and_endcard_logos_are_not_image_references(tmp_path, monkeypatch):
    shot = Shot(id="s5", duration_s=3, purpose="product", keyframe_prompt="k", motion_prompt="m",
                reference_asset_ids=["ui", "product"],
                finishing="Composite the real UI asset 'ui' as a floating window.")
    assert generate._composited(shot) == {"ui"}
    assert generate._composited(shot.model_copy(update={"finishing": "Check against 'ui'."})) == set()
