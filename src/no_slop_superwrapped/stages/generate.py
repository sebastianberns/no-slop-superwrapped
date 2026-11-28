"""StoryboardSet → ClipSet: render each shot of the chosen storyboard with fal.

Per shot, in parallel:
  1. keyframe image from keyframe_prompt (IMAGE_MODEL)
  2. "i2v"/"t2v": image-to-video from the keyframe + motion_prompt (VIDEO_MODEL)
     "image_kenburns": slow ffmpeg push-in on the keyframe (no video model spend)

Video models render whole seconds (min 3s), so clips come back long; assemble trims
each to the storyboard's duration_s.

TODO: condition keyframes on brand reference images; pick models per shot.
"""

from __future__ import annotations

import math
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .. import fal
from ..context import RunContext
from ..contracts import Clip, ClipSet, Shot, Storyboard, StoryboardSet

IMAGE_MODEL = os.environ.get("NOSLOP_IMAGE_MODEL", "blackforestlabs/flux-3/text-to-image")
VIDEO_MODEL = os.environ.get("NOSLOP_VIDEO_MODEL", "kling/v4/flash/image-to-video")
VIDEO_MIN_S, VIDEO_MAX_S = 3, 20

PLACEHOLDER_COLOURS = ["0x1d3557", "0xe63946", "0x2a9d8f", "0xf4a261", "0x264653"]
SIZES = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (720, 720)}


def run(boards: StoryboardSet, ctx: RunContext) -> ClipSet:
    board = boards.chosen
    if ctx.dry_run:
        return _dummy(board, ctx)
    with ThreadPoolExecutor(max_workers=len(board.shots)) as pool:
        clips = list(pool.map(lambda s: _render_shot(s, board, ctx), board.shots))
    return ClipSet(storyboard=board, clips=clips)


def _render_shot(shot: Shot, board: Storyboard, ctx: RunContext) -> Clip:
    with ctx.tracer.step("generate.shot", inputs={"shot": shot.id, "render": shot.render}) as step:
        img = fal.run(IMAGE_MODEL, {
            "prompt": shot.keyframe_prompt,
            "aspect_ratio": board.aspect_ratio,
            "resolution": "1k",
        })
        image_url = img["images"][0]["url"]
        keyframe = fal.download(image_url, ctx.artifact(f"keyframes/{shot.id}.jpg"))
        out = ctx.artifact(f"clips/{shot.id}.mp4")

        if shot.render == "image_kenburns":
            _kenburns(keyframe, out, shot.duration_s, SIZES[board.aspect_ratio])
            model = f"{IMAGE_MODEL} + ffmpeg zoompan"
        else:
            duration = min(max(math.ceil(shot.duration_s), VIDEO_MIN_S), VIDEO_MAX_S)
            vid = fal.run(VIDEO_MODEL, {
                "start_image_url": image_url,
                "prompt": shot.motion_prompt,
                "duration": duration,
            })
            fal.download(vid["video"]["url"], out)
            model = f"{IMAGE_MODEL} → {VIDEO_MODEL}"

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
