"""ClipSet → FinalVideo: trim each clip to its storyboard duration and cut together (ffmpeg).

Clips are normalised (size, fps, pixel format) because they can come from different
models. Audio is dropped for now.

TODO(owner): transitions, overlay text, music/SFX, end card, loudness.
"""

from __future__ import annotations

import subprocess

from ..context import RunContext
from ..contracts import ClipSet, FinalVideo

SIZES = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (720, 720)}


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
        return out
