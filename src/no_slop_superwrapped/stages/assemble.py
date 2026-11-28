"""ClipSet → FinalVideo: trim each clip to its storyboard duration and cut together (ffmpeg).

Clips are normalised (size, fps, pixel format) because they can come from different
models. Audio is dropped for now.

TODO(owner): transitions, overlay text, music/SFX, end card, loudness.
"""

from __future__ import annotations

import json
import math
import subprocess

from .. import fal, whatsgood
from ..context import RunContext
from ..contracts import ClipSet, FinalVideo

SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}  # whats-good spec: 1080p


def run(clipset: ClipSet, ctx: RunContext) -> FinalVideo:
    with ctx.tracer.step("assemble", inputs={"clips": [c.uri for c in clipset.clips]}) as step:
        w, h = SIZES[clipset.storyboard.aspect_ratio]
        final = ctx.artifact("final.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        filters = []
        for i, clip in enumerate(clipset.clips):
            cmd += ["-i", clip.uri]
            filters.append(
                f"[{i}:v]trim=duration={clip.duration_s},setpts=PTS-STARTPTS,"
                f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
                f"fps=30,format=yuv420p,setsar=1[v{i}]"
            )
        n = len(clipset.clips)
        graph = ";".join(filters) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[out]"
        cmd += ["-filter_complex", graph, "-map", "[out]", "-c:v", "libx264", "-crf", "18",
                "-movflags", "+faststart", str(final)]
        subprocess.run(cmd, check=True)
        step.tool_calls.append({"tool": "ffmpeg", "arguments": {"cmd": cmd}, "result": str(final)})
        out = FinalVideo(
            path=str(final),
            duration_s=sum(c.duration_s for c in clipset.clips),
            storyboard_title=clipset.storyboard.concept.title,
        )
        step.outputs = out.model_dump()
    if not ctx.dry_run:
        out = _critique(out, clipset, ctx)
    return out


def _critique(video: FinalVideo, clipset: ClipSet, ctx: RunContext) -> FinalVideo:
    """whats-good "final" stage: contact sheet at 2fps + edit list + audio description."""
    with ctx.tracer.step("assemble.critique_final") as step:
        sheet = ctx.artifact("contact_sheet.jpg")
        cols = 8
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video.path, "-vf",
                        f"fps=2,scale=320:-1,tile={cols}x{math.ceil(video.duration_s * 2 / cols)}:padding=4",
                        "-frames:v", "1", str(sheet)], check=True)
        board = clipset.storyboard
        edit_list = [{"shot": s.id, "seconds": s.duration_s, "purpose": s.purpose,
                      "overlay_text": s.overlay_text, "finishing": s.finishing,
                      "intended_audio": s.audio} for s in board.shots]
        material = (
            f"Contact sheet attached: the final cut at 2 frames per second, read left to right, "
            f"top to bottom ({video.duration_s:.1f}s, 16:9, 1920x1080).\n\n"
            f"Edit decision list:\n{json.dumps(edit_list, indent=2)}\n\n"
            f"Music brief: {board.music_brief}\n\n"
            "Audio as delivered: NONE. This cut has no music or sound yet, and overlay text and "
            "finishing-layer work are not applied yet. Judge the picture as delivered and "
            "score sound and type accordingly."
        )
        step.prompt = whatsgood.critique_prompt("final", material)
        batch = whatsgood.critique("final", material, image_urls=[fal.upload(sheet)])
        cr = next((c for c in batch.critiques), None)
        result = whatsgood.score("final", cr) if cr else {"verdict": "reject",
                                                           "top_fix": "no critique returned"}
        step.outputs = result
        return video.model_copy(update={"contact_sheet": str(sheet), "critique": result})
