"""StoryboardSet → ClipSet: render each shot of the chosen storyboard with fal.

TODO(owner): live implementation via `..fal.run(...)` — keyframe image model, then
image-to-video; clamp shot durations to what the chosen model supports.
"""

from __future__ import annotations

import subprocess

from ..context import RunContext
from ..contracts import Clip, ClipSet, StoryboardSet

PLACEHOLDER_COLOURS = ["0x1d3557", "0xe63946", "0x2a9d8f", "0xf4a261", "0x264653"]


def run(boards: StoryboardSet, ctx: RunContext) -> ClipSet:
    board = boards.chosen
    with ctx.tracer.step("generate", inputs={"storyboard": board.concept.title}) as step:
        if not ctx.dry_run:
            raise NotImplementedError("generate: live mode not built yet; use --dry-run")
        w, h = _size(board.aspect_ratio)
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
        out = ClipSet(storyboard=board, clips=clips)
        step.outputs = {"clips": [c.uri for c in clips]}
        return out


def _size(aspect: str) -> tuple[int, int]:
    return {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (720, 720)}[aspect]
