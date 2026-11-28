"""ClipSet → FinalVideo: cut clips together (ffmpeg).

TODO(owner): transitions, overlay text, music/SFX, end card, loudness.
"""

from __future__ import annotations

import subprocess

from ..context import RunContext
from ..contracts import ClipSet, FinalVideo


def run(clipset: ClipSet, ctx: RunContext) -> FinalVideo:
    with ctx.tracer.step("assemble", inputs={"clips": [c.uri for c in clipset.clips]}) as step:
        listing = ctx.artifact("clips/concat.txt")
        listing.write_text("".join(f"file '{c.uri.split('/')[-1]}'\n" for c in clipset.clips))
        final = ctx.artifact("final.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
               "-i", str(listing), "-c", "copy", str(final)]
        subprocess.run(cmd, check=True)
        step.tool_calls.append({"tool": "ffmpeg", "arguments": {"cmd": cmd}, "result": str(final)})
        out = FinalVideo(
            path=str(final),
            duration_s=sum(c.duration_s for c in clipset.clips),
            storyboard_title=clipset.storyboard.concept.title,
        )
        step.outputs = out.model_dump()
        return out
