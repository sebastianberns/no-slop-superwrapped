"""StoryboardSet → ClipSet, with the whats-good "keyframes" gate.

  1. keyframes for every shot of the top CANDIDATES storyboards, in parallel:
     - shots with reference_asset_ids: FLUX 3 Klein edit, conditioned on the real brand
       images from enhancement (product fidelity, whats-good rule 17)
     - otherwise: FLUX 3 text-to-image
  2. whats-good keyframe critique (vision, on fal) per storyboard → score.py → pick one
  3. video for the chosen storyboard only: Kling 4.0 Flash image-to-video per shot, or a
     slow ffmpeg zoom for "image_kenburns" shots

Video models render whole seconds (min 3s); assemble trims each clip to duration_s.
"""

from __future__ import annotations

import math
import os
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .. import fal, whatsgood
from ..context import RunContext
from ..contracts import Clip, ClipSet, EnhancedBrief, Shot, Storyboard, StoryboardSet

IMAGE_MODEL = os.environ.get("NOSLOP_IMAGE_MODEL", "blackforestlabs/flux-3/text-to-image")
REF_IMAGE_MODEL = os.environ.get("NOSLOP_REF_IMAGE_MODEL", "blackforestlabs/flux-3/klein/edit-image")
VIDEO_MODEL = os.environ.get("NOSLOP_VIDEO_MODEL", "kling/v4/flash/image-to-video")
CANDIDATES = int(os.environ.get("NOSLOP_KEYFRAME_CANDIDATES", 2))
VIDEO_MIN_S, VIDEO_MAX_S = 3, 20

PLACEHOLDER_COLOURS = ["0x1d3557", "0xe63946", "0x2a9d8f", "0xf4a261", "0x264653"]
SIZES = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (720, 720)}
KLEIN_SIZES = {"16:9": "landscape_16_9", "9:16": "portrait_16_9", "1:1": "square_hd"}


class _RefUploads:
    """Upload each brand reference image to fal once, on first use."""

    def __init__(self, enhanced: EnhancedBrief):
        self.assets = {a.id: a for a in enhanced.assets}
        self.urls: dict[str, str] = {}
        self.lock = threading.Lock()

    def url(self, asset_id: str) -> str | None:
        a = self.assets.get(asset_id)
        if a is None:
            return None
        with self.lock:
            if asset_id not in self.urls:
                if a.fal_url:
                    self.urls[asset_id] = a.fal_url
                elif a.local_path and Path(a.local_path).is_file():
                    self.urls[asset_id] = fal.upload(a.local_path)
                elif a.uri.startswith("http"):
                    self.urls[asset_id] = a.uri
                else:
                    return None
            return self.urls[asset_id]


def run(boards: StoryboardSet, ctx: RunContext) -> ClipSet:
    if ctx.dry_run:
        return _dummy(boards.chosen, ctx)

    refs = _RefUploads(boards.enhanced)
    candidates = boards.storyboards[:CANDIDATES]
    jobs = [(b, s) for b in candidates for s in b.shots]
    with ThreadPoolExecutor(max_workers=min(len(jobs), 12)) as pool:
        urls = list(pool.map(lambda bs: _keyframe(bs[1], bs[0], refs, ctx), jobs))
    keyframes = {s.id: u for (_, s), u in zip(jobs, urls)}

    board = _pick(candidates, keyframes, ctx)
    with ThreadPoolExecutor(max_workers=len(board.shots)) as pool:
        clips = list(pool.map(lambda s: _clip(s, board, keyframes[s.id], ctx), board.shots))
    return ClipSet(storyboard=board, clips=clips)


def _keyframe(shot: Shot, board: Storyboard, refs: _RefUploads, ctx: RunContext) -> str:
    with ctx.tracer.step("generate.keyframe", inputs={"shot": shot.id,
                                                      "refs": shot.reference_asset_ids}) as step:
        ref_urls = [u for a in shot.reference_asset_ids[:10] if (u := refs.url(a))]
        if ref_urls:
            prompt = (f"{shot.keyframe_prompt}\n\nThe reference images show the real brand "
                      f"product/logo: reproduce its shape, controls, colours and markings exactly.")
            img = fal.run(REF_IMAGE_MODEL, {"prompt": prompt, "image_urls": ref_urls,
                                            "image_size": KLEIN_SIZES[board.aspect_ratio]})
        else:
            img = fal.run(IMAGE_MODEL, {"prompt": shot.keyframe_prompt,
                                        "aspect_ratio": board.aspect_ratio, "resolution": "1k"})
        url = img["images"][0]["url"]
        fal.download(url, ctx.artifact(f"keyframes/{shot.id}.jpg"))
        step.outputs = {"url": url, "model": REF_IMAGE_MODEL if ref_urls else IMAGE_MODEL}
        return url


def _pick(candidates: list[Storyboard], keyframes: dict[str, str], ctx: RunContext) -> Storyboard:
    """whats-good keyframes stage: critique each candidate's keyframes, render the best."""
    results = []
    for b in candidates:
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
            results.append(result)
            step.outputs = result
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
