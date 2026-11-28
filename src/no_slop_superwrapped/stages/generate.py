"""StoryboardSet → ClipSet, with the whats-good "keyframes" gate.

  1. keyframes for every shot of the top CANDIDATES storyboards, in parallel:
     - shots with reference_asset_ids: FLUX 3 Klein edit, conditioned on the real brand
       images from enhancement (product fidelity, whats-good rule 17)
     - otherwise: FLUX 3 text-to-image
     Shot 1 renders first; every later shot is then an edit of shot 1's keyframe (plus its
     brand references), so world, style, grade and recurring subjects carry across the film.
     Assets the finishing layer composites (a UI screenshot) are not sent to the image model.
  2. whats-good keyframe critique (vision, on fal) per storyboard → score.py → pick one
  3. video for the chosen storyboard only: Kling 4.0 Flash image-to-video per shot, or a
     slow ffmpeg zoom for "image_kenburns" shots

Video models render whole seconds (min 3s); assemble trims each clip to duration_s.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

from .. import fal, whatsgood
from ..context import RunContext
from ..contracts import Clip, ClipSet, EnhancedBrief, Shot, Storyboard, StoryboardSet

IMAGE_MODEL = os.environ.get("NOSLOP_IMAGE_MODEL", "blackforestlabs/flux-3/text-to-image")
REF_IMAGE_MODEL = os.environ.get("NOSLOP_REF_IMAGE_MODEL", "blackforestlabs/flux-3/klein/edit-image")
VIDEO_MODEL = os.environ.get("NOSLOP_VIDEO_MODEL", "kling/v4/flash/image-to-video")
CANDIDATES = int(os.environ.get("NOSLOP_KEYFRAME_CANDIDATES", 2))
CHAIN = os.environ.get("NOSLOP_CHAIN_KEYFRAMES", "1") != "0"
CHAIN_NOTE = ("The first reference image is the opening frame of this same film. Keep its world "
              "consistent: the same visual style, medium, palette, grade, grain, lighting direction, "
              "set, props and recurring characters, drawn the same way. Framing, action and anything "
              "new come from the description above.")
VIDEO_MIN_S, VIDEO_MAX_S = 3, 20

PLACEHOLDER_COLOURS = ["0x1d3557", "0xe63946", "0x2a9d8f", "0xf4a261", "0x264653"]
SIZES = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (720, 720)}
KLEIN_SIZES = {"16:9": "landscape_16_9", "9:16": "portrait_16_9", "1:1": "square_hd"}


class _RefUploads:
    """Upload each brand reference image to fal once, on first use."""

    RASTER = {".png", ".jpg", ".jpeg"}

    def __init__(self, enhanced: EnhancedBrief, ctx: RunContext | None = None):
        self.assets = {a.id: a for a in enhanced.assets if a.kind != "video"}
        self.ctx = ctx
        self.urls: dict[str, str] = {}
        self.lock = threading.Lock()

    def _fetch(self, asset_id: str, url: str) -> Path | None:
        import httpx

        suffix = Path(url.split("?")[0]).suffix.lower() or ".img"
        dest = (self.ctx.artifact("refs") if self.ctx else Path("refs")) / f"{asset_id}-src{suffix}"
        try:
            r = httpx.get(url, headers={"User-Agent": "Mozilla/5.0"}, follow_redirects=True, timeout=30)
            r.raise_for_status()
        except httpx.HTTPError:
            return None
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(r.content)
        return dest

    def _raster(self, asset_id: str, path: Path) -> Path | None:
        if path.suffix.lower() in self.RASTER:
            return path
        base = self.ctx.artifact("refs") if self.ctx else path.parent / "_raster"
        return _to_png(path, base / f"{asset_id}.png")

    def url(self, asset_id: str) -> str | None:
        a = self.assets.get(asset_id)
        if a is None:
            return None
        with self.lock:
            if asset_id not in self.urls:
                if a.fal_url and Path(urlparse(a.fal_url).path).suffix.lower() in self.RASTER:
                    self.urls[asset_id] = a.fal_url  # already in fal storage, model-readable
                    return a.fal_url
                if a.local_path and Path(a.local_path).is_file():
                    src = Path(a.local_path)
                elif a.uri.startswith("http"):
                    # brand-extract keeps media remote; fetch once (brand sites often block
                    # hotlinking from model servers), then rasterise and upload like a file
                    src = self._fetch(asset_id, a.uri)
                else:
                    src = None
                path = self._raster(asset_id, src) if src else None
                if path is None:
                    return None
                self.urls[asset_id] = fal.upload(path)
            return self.urls[asset_id]


def prewarm(board: Storyboard, enhanced: EnhancedBrief, ctx: RunContext) -> None:
    """Render a storyboard's keyframes as soon as ideation finishes it (called from the CLI
    while the other storyboard is still being written). run() reuses them from the cache."""
    _keyframes([board], _RefUploads(enhanced, ctx), ctx)


def _to_png(src: Path, dest: Path) -> Path | None:
    """Image models only take raster images: render SVG (ffmpeg's librsvg decoder) and
    convert WebP/AVIF/GIF to PNG. Returns None if ffmpeg can't read it."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    vf = "scale='if(gt(iw,1536),1536,iw)':-2"
    if src.suffix.lower() == ".svg":
        vf = "scale=1024:-2"  # vector: render at a usable size
    proc = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-frames:v", "1",
                           "-vf", vf, str(dest)], capture_output=True, text=True)
    return dest if proc.returncode == 0 and dest.exists() else None


def run(boards: StoryboardSet, ctx: RunContext) -> ClipSet:
    if ctx.dry_run:
        return _dummy(boards.chosen, ctx).model_copy(update={"enhanced": boards.enhanced})

    candidates = boards.storyboards[:CANDIDATES]
    keyframes = _keyframes(candidates, _RefUploads(boards.enhanced, ctx), ctx)

    board = _pick(candidates, keyframes, ctx)
    with ThreadPoolExecutor(max_workers=len(board.shots)) as pool:
        clips = list(pool.map(lambda s: _clip(s, board, keyframes[s.id], ctx), board.shots))
    return ClipSet(storyboard=board, clips=clips, enhanced=boards.enhanced)


def _keyframes(boards: list[Storyboard], refs: _RefUploads, ctx: RunContext) -> dict[str, str]:
    """Keyframe URL per shot id, rendering in parallel only what isn't cached already.
    Two waves: every board's first shot, then the rest of each board chained from it."""
    done: dict[str, str] = {}

    def wave(jobs: list[tuple[Storyboard, Shot, str | None]]) -> None:
        todo = []
        for b, s, anchor in jobs:
            if u := _cache_get(ctx, s, b, anchor):
                done[s.id] = u
            else:
                todo.append((b, s, anchor))
        if todo:
            with ThreadPoolExecutor(max_workers=min(len(todo), 12)) as pool:
                urls = list(pool.map(lambda j: _keyframe(j[1], j[0], refs, ctx, j[2]), todo))
            done.update({s.id: u for (_, s, _), u in zip(todo, urls)})

    if not CHAIN:
        wave([(b, s, None) for b in boards for s in b.shots])
        return done
    wave([(b, b.shots[0], None) for b in boards])
    wave([(b, s, done[b.shots[0].id]) for b in boards for s in b.shots[1:]])
    return done


def _composited(shot: Shot) -> set[str]:
    """Asset ids the finishing layer composites into this shot (they aren't image references)."""
    f = shot.finishing or ""
    return {a for a in shot.reference_asset_ids if a in f} if "composit" in f.lower() else set()


_cache_lock = threading.Lock()


def _cache_key(shot: Shot, board: Storyboard, anchor: str | None = None) -> str:
    raw = json.dumps([shot.keyframe_prompt, shot.reference_asset_ids, board.aspect_ratio,
                      IMAGE_MODEL, REF_IMAGE_MODEL, anchor])
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _cache_get(ctx: RunContext, shot: Shot, board: Storyboard, anchor: str | None = None) -> str | None:
    index = ctx.artifact("keyframes/index.json")
    with _cache_lock:
        data = json.loads(index.read_text()) if index.exists() else {}
    hit = data.get(shot.id)
    if hit and hit["key"] == _cache_key(shot, board, anchor) and ctx.artifact(f"keyframes/{shot.id}.jpg").exists():
        return hit["url"]
    return None


def _cache_put(ctx: RunContext, shot: Shot, board: Storyboard, url: str, anchor: str | None = None) -> None:
    index = ctx.artifact("keyframes/index.json")
    with _cache_lock:
        data = json.loads(index.read_text()) if index.exists() else {}
        data[shot.id] = {"key": _cache_key(shot, board, anchor), "url": url}
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text(json.dumps(data, indent=2))


def _keyframe(shot: Shot, board: Storyboard, refs: _RefUploads, ctx: RunContext,
              anchor: str | None = None) -> str:
    skip = _composited(shot) | {a for a in shot.reference_asset_ids  # end-card logos go on in post
                                if shot.purpose == "endcard" and getattr(refs.assets.get(a), "kind", "") == "logo"}
    with ctx.tracer.step("generate.keyframe", inputs={"shot": shot.id, "refs": shot.reference_asset_ids,
                                                      "chained_from": anchor,
                                                      "composited_not_ref": sorted(skip)}) as step:
        brand = [u for a in shot.reference_asset_ids[:9] if a not in skip and (u := refs.url(a))]
        ref_urls = ([anchor] if anchor else []) + brand
        img = None
        if ref_urls:
            notes = [CHAIN_NOTE] if anchor else []
            if brand:
                notes.append(("The other reference images" if anchor else "The reference images")
                             + " show the real brand product/logo: reproduce its shape, controls, "
                               "colours and markings exactly.")
            prompt = f"{shot.keyframe_prompt}\n\n" + " ".join(notes)
            try:
                img = fal.run(REF_IMAGE_MODEL, {"prompt": prompt, "image_urls": ref_urls,
                                                "image_size": KLEIN_SIZES[board.aspect_ratio]})
            except Exception as e:  # a bad reference shouldn't kill the run: render without
                step.error = f"reference render failed, fell back to text-to-image: {e}"[:500]
                ref_urls = []
        if img is None:
            img = fal.run(IMAGE_MODEL, {"prompt": shot.keyframe_prompt,
                                        "aspect_ratio": board.aspect_ratio, "resolution": "1k"})
        url = img["images"][0]["url"]
        fal.download(url, ctx.artifact(f"keyframes/{shot.id}.jpg"))
        _cache_put(ctx, shot, board, url, anchor)
        step.outputs = {"url": url, "model": REF_IMAGE_MODEL if ref_urls else IMAGE_MODEL}
        return url


def _pick(candidates: list[Storyboard], keyframes: dict[str, str], ctx: RunContext) -> Storyboard:
    """whats-good keyframes stage: critique each candidate's keyframes, render the best."""
    def critique_one(b: Storyboard) -> dict:
        with ctx.tracer.step("generate.critique_keyframes", inputs={"concept": b.concept.id}) as step:
            material = (
                "Keyframes are attached in shot order: "
                + ", ".join(s.id for s in b.shots)
                + ". Reference images of the real product were used where reference_asset_ids is set."
                + "\n\n" + b.model_dump_json(include={"concept", "shots"}, indent=2)
            )
            step.prompt = whatsgood.critique_prompt("keyframes", material)
            batch = whatsgood.critique("keyframes", material,
                                       image_urls=[keyframes[s.id] for s in b.shots])
            cr = next((c for c in batch.critiques), None)
            result = whatsgood.score("keyframes", cr) if cr else {
                "weighted_total": 0.0, "verdict": "reject", "top_fix": "no critique returned"}
            result["concept_id"] = b.concept.id
            step.outputs = result
            return result

    with ThreadPoolExecutor(max_workers=len(candidates)) as pool:
        results = list(pool.map(critique_one, candidates))
    best = whatsgood.rank(results)[0]
    board = next(b for b in candidates if b.concept.id == best["concept_id"])
    return board.model_copy(update={
        "scores": {**board.scores, "keyframes": best["weighted_total"]},
        "critique_notes": [*board.critique_notes, f"keyframes verdict: {best['verdict']}",
                           f"keyframes top fix: {best.get('top_fix')}"],
    })


def _clip(shot: Shot, board: Storyboard, keyframe_url: str, ctx: RunContext) -> Clip:
    with ctx.tracer.step("generate.clip", inputs={"shot": shot.id, "render": shot.render}) as step:
        keyframe = ctx.artifact(f"keyframes/{shot.id}.jpg")
        out = ctx.artifact(f"clips/{shot.id}.mp4")
        if shot.render == "image_kenburns":
            _kenburns(keyframe, out, shot.duration_s, SIZES[board.aspect_ratio])
            model = "ffmpeg zoompan"
        else:
            duration = min(max(math.ceil(shot.duration_s), VIDEO_MIN_S), VIDEO_MAX_S)
            vid = fal.run(VIDEO_MODEL, {"start_image_url": keyframe_url,
                                        "prompt": shot.motion_prompt, "duration": duration})
            fal.download(vid["video"]["url"], out)
            model = VIDEO_MODEL
        clip = Clip(shot_id=shot.id, uri=str(out), model=model, keyframe_uri=str(keyframe),
                    duration_s=shot.duration_s)
        step.outputs = clip.model_dump()
        return clip


def _kenburns(image: Path, out: Path, duration: float, size: tuple[int, int]) -> None:
    w, h = size
    frames = int(duration * 30)
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(image),
         "-vf", f"scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2},"
                f"zoompan=z='1+0.0008*on':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":s={w}x{h}:fps=30",
         "-t", f"{duration}", "-pix_fmt", "yuv420p", str(out)],
        check=True,
    )


def _dummy(board: Storyboard, ctx: RunContext) -> ClipSet:
    with ctx.tracer.step("generate", inputs={"storyboard": board.concept.title}) as step:
        w, h = SIZES[board.aspect_ratio]
        clips = []
        for i, shot in enumerate(board.shots):
            path = ctx.artifact(f"clips/{shot.id}.mp4")
            path.parent.mkdir(parents=True, exist_ok=True)
            colour = PLACEHOLDER_COLOURS[i % len(PLACEHOLDER_COLOURS)]
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                 "-i", f"color=c={colour}:s={w}x{h}:d={shot.duration_s}:r=30",
                 "-pix_fmt", "yuv420p", str(path)],
                check=True,
            )
            clips.append(Clip(shot_id=shot.id, uri=str(path), model="dry-run:ffmpeg-color",
                              duration_s=shot.duration_s))
        step.outputs = {"clips": [c.uri for c in clips]}
        return ClipSet(storyboard=board, clips=clips)
