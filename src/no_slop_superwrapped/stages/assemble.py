"""ClipSet → FinalVideo: score the film with a real track, cut the clips to its beats (ffmpeg).

  1. music: the LLM names 5 real tracks for the concept's emotion and sound plan; sound.py fetches
     their 30s previews, picks the best 15-20s section (strong start, drop at the payoff, end on a
     hit), and snaps every shot boundary to a beat, with the cut into the payoff on the drop.
     If nothing fits, generated music (ElevenLabs on fal) goes through the same analysis.
     If even that fails, the film keeps its storyboard timing and goes out silent.
  2. picture: each clip is normalised (size, fps, pixel format) and trimmed to its snapped length.
  3. sound: music section, 0.5s of silence before the drop, short tail fade, two-pass loudnorm
     to -14 LUFS.

See docs/sound.md. TODO(owner): foley/SFX per key action, transitions, overlay text, end card.
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from .. import fal, llm, sound, whatsgood
from ..context import RunContext
from ..contracts import ClipSet, FinalVideo, Storyboard

SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}  # whats-good spec: 1080p
MUSIC_MODEL = "elevenlabs/music/v2.5"
MIN_TRACK_SCORE = 1.5  # ponytail: 2 real tracks scored 2.4-2.8; tune on more runs


class _Tracks(BaseModel):
    tracks: list[str] = Field(description='5 real, released songs, each as "Artist Title"')


def run(clipset: ClipSet, ctx: RunContext) -> FinalVideo:
    board = clipset.storyboard
    music = _music(board, ctx)
    durations = _durations(music, board)
    with ctx.tracer.step("assemble", inputs={"clips": [c.uri for c in clipset.clips],
                                             "durations": durations}) as step:
        w, h = SIZES[board.aspect_ratio]
        final = ctx.artifact("final.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        filters = []
        for i, (clip, d) in enumerate(zip(clipset.clips, durations)):
            cmd += ["-i", clip.uri]
            # ponytail: tpad freezes the last frame if a beat-snapped shot outruns its clip
            # (a few tenths of a second at most); render clips longer if it ever shows.
            filters.append(
                f"[{i}:v]tpad=stop_mode=clone:stop_duration=2,trim=duration={d},setpts=PTS-STARTPTS,"
                f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
                f"fps=30,format=yuv420p,setsar=1[v{i}]"
            )
        n = len(clipset.clips)
        graph = ";".join(filters) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[out]"
        audio = ["-i", str(_mix(music, ctx))] if music else []  # inputs before any output option
        cmd += [*audio, "-filter_complex", graph, "-map", "[out]"]
        if music:
            cmd += ["-map", f"{n}:a", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-c:v", "libx264", "-crf", "18", "-movflags", "+faststart", str(final)]
        subprocess.run(cmd, check=True)
        step.tool_calls.append({"tool": "ffmpeg", "arguments": {"cmd": cmd}, "result": str(final)})
        out = FinalVideo(path=str(final), duration_s=round(sum(durations), 3),
                         storyboard_title=board.concept.title, music=music)
        step.outputs = out.model_dump()
    if not ctx.dry_run:
        out = _critique(out, clipset, durations, ctx)
    return out


def _music(board: Storyboard, ctx: RunContext) -> dict[str, Any]:
    """Best real-track section for this storyboard, else generated music, else {} (silent)."""
    shots = [s.duration_s for s in board.shots]
    length = sum(shots)
    turn = next((sum(shots[:i]) for i, s in enumerate(board.shots) if s.purpose == "payoff"), 0.62 * length)
    music_dir = ctx.artifact("music")
    with ctx.tracer.step("assemble.music", inputs={"length": length, "turn": turn,
                                                   "music_brief": board.music_brief}) as step:
        try:
            if ctx.dry_run:
                path = sound.synth(music_dir / "dry-run.wav", length + 6, turn + 2)
                music = {"source": "dry-run synth", **sound.analyse(str(path), length, turn, shots)}
            else:
                queries = llm.structured(_track_prompt(board, length, turn), _Tracks,
                                         system=whatsgood.system_prompt(), effort="low").tracks
                ranked = sound.pick(queries, music_dir, length, turn, shots)
                summary = [{k: r.get(k) for k in ("query", "artist", "title", "score", "tempo_bpm",
                                                  "melodic", "error")} for r in ranked]
                step.tool_calls.append({"tool": "sound.pick", "arguments": {"queries": queries},
                                        "result": summary})
                if ranked and ranked[0].get("score", -1) >= MIN_TRACK_SCORE:
                    music = {"source": "itunes preview", **ranked[0], "candidates": summary}
                else:
                    music = {**_generated(board, length, turn, shots, music_dir), "candidates": summary}
        except Exception as ex:  # never lose the film over its soundtrack
            step.error = f"{type(ex).__name__}: {ex}"
            music = {}
        step.outputs = {k: v for k, v in music.items() if k not in ("beats", "bars")}
        return music


def _track_prompt(board: Storyboard, length: float, turn: float) -> str:
    d = board.concept.detail
    beats = [f"{b.get('t')}: {b.get('sound')}" for b in d.get("beats", [])]
    return (
        f"Pick music for this {length:.0f}s film. Name 5 real, released songs (artist and title, "
        f"as listed on iTunes) whose most recognisable 30 seconds would score it.\n\n"
        f"Emotion: {d.get('constraints', {}).get('emotion') or board.concept.territory.tone}\n"
        f"Sound plan: {d.get('sound_plan', '')}\nMusic brief: {board.music_brief}\n"
        f"Sound per beat: {'; '.join(beats)}\n\n"
        f"Each must be melodic, not a beat-only bed (rule 25), at a tempo that suits the edit, with an "
        f"audible lift, drop or change that can land on the turn at {turn:.1f}s. Five different "
        f"artists; avoid the obvious stock-ad picks."
    )


def _generated(board: Storyboard, length: float, turn: float, shots: list[float], music_dir: Path) -> dict:
    prompt = (f"{board.music_brief} {board.concept.detail.get('sound_plan', '')} "
              f"Melodic instrumental. A clear lift or drop at {turn:.0f} seconds; ends on one hard hit "
              f"at {length:.0f} seconds.")
    gen = fal.run(MUSIC_MODEL, {"prompt": prompt.strip(), "music_length_ms": int((length + 2) * 1000),
                                "force_instrumental": True})
    path = fal.download(gen["audio"]["url"], music_dir / "generated.mp3")
    return {"source": MUSIC_MODEL, "path": str(path), **sound.analyse(str(path), length, turn, shots)}


def _durations(music: dict[str, Any], board: Storyboard) -> list[float]:
    """Shot lengths between beat-snapped cuts; storyboard lengths when there's no music."""
    if not music:
        return [s.duration_s for s in board.shots]
    edges = [0.0, *music["cuts"], music["section"]["length"]]
    return [round(b - a, 3) for a, b in zip(edges, edges[1:])]


def _mix(music: dict[str, Any], ctx: RunContext) -> Path:
    """Music section with the pre-drop silence and tail fade, two-pass loudnorm to -14 LUFS."""
    s, e = music["section"]["start"], music["section"]["end"]
    a, b = music["silence_before_drop"]
    shape = (f"atrim={s}:{e},asetpts=PTS-STARTPTS,volume='if(between(t,{a},{b}),0,1)':eval=frame,"
             f"afade=t=out:st={max(0.0, e - s - 0.4):.3f}:d=0.4")
    target = "loudnorm=I=-14:TP=-1:LRA=11"
    probe = subprocess.run(["ffmpeg", "-hide_banner", "-i", music["path"], "-af",
                            f"{shape},{target}:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True, check=True).stderr
    m = json.loads(probe[probe.rindex("{"):probe.rindex("}") + 1])
    out = ctx.artifact("music_section.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", music["path"], "-af",
                    f"{shape},{target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
                    f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
                    f"offset={m['target_offset']}:linear=true", "-ar", "48000", str(out)], check=True)
    return out


def _audio_note(music: dict[str, Any]) -> str:
    if not music:
        return ("Audio as delivered: NONE (music selection failed). Overlay text and finishing-layer "
                "work are not applied yet. Judge the picture as delivered and score sound accordingly.")
    track = f"'{music.get('artist')} - {music.get('title')}'" if music.get("title") else "generated music"
    return (f"Audio as delivered: music only, {track} ({music['source']}), {music['tempo_bpm']} BPM. "
            f"Every cut is on a beat; the cut into the payoff lands on the track's drop at "
            f"{music['drop']}s with 0.5s of silence before it; the film ends on a beat with a 0.4s tail. "
            "No foley or SFX yet, and overlay text and finishing-layer work are not applied yet.")


def _critique(video: FinalVideo, clipset: ClipSet, durations: list[float], ctx: RunContext) -> FinalVideo:
    """whats-good "final" stage: contact sheet at 2fps + edit list + audio description."""
    with ctx.tracer.step("assemble.critique_final") as step:
        sheet = ctx.artifact("contact_sheet.jpg")
        cols = 8
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video.path, "-vf",
                        f"fps=2,scale=320:-1,tile={cols}x{math.ceil(video.duration_s * 2 / cols)}:padding=4",
                        "-frames:v", "1", str(sheet)], check=True)
        board = clipset.storyboard
        edit_list = [{"shot": s.id, "seconds": d, "purpose": s.purpose,
                      "overlay_text": s.overlay_text, "finishing": s.finishing,
                      "intended_audio": s.audio} for s, d in zip(board.shots, durations)]
        material = (
            f"Contact sheet attached: the final cut at 2 frames per second, read left to right, "
            f"top to bottom ({video.duration_s:.1f}s, 16:9, 1920x1080).\n\n"
            f"Edit decision list:\n{json.dumps(edit_list, indent=2)}\n\n"
            f"Music brief: {board.music_brief}\n\n{_audio_note(video.music)}"
        )
        step.prompt = whatsgood.critique_prompt("final", material)
        batch = whatsgood.critique("final", material, image_urls=[fal.upload(sheet)])
        cr = next((c for c in batch.critiques), None)
        result = whatsgood.score("final", cr) if cr else {"verdict": "reject",
                                                           "top_fix": "no critique returned"}
        step.outputs = result
        return video.model_copy(update={"contact_sheet": str(sheet), "critique": result})
