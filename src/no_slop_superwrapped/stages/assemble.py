"""ClipSet → FinalVideo: score the film with a real track, cut the clips to its beats (ffmpeg).

  1. music: the LLM names 5 real tracks for the concept's emotion and sound plan; sound.py fetches
     their 30s previews, picks the best 15-20s section (strong start, drop at the payoff, end on a
     hit), and snaps every shot boundary to a beat, with the cut into the payoff on the drop.
     If nothing fits, generated music (ElevenLabs on fal) goes through the same analysis.
     If even that fails, the film keeps its storyboard timing and goes out silent.
  2. picture: each clip is normalised (size, fps, pixel format) and trimmed to its snapped length.
  3. sound: music section, 0.5s of silence before the drop, short tail fade, two-pass loudnorm
     to -14 LUFS; foley per shot from its `audio` note (ElevenLabs sound effects) laid at the shot's
     cut; a voice-over only for shots with a `voiceover` line, with music and foley ducked under it.
  4. finishing (finishing.py): supers, composited real UI screenshots and the end-card logo, as one
     transparent overlay per shot.

See docs/sound.md. TODO(owner): transitions.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from .. import fal, finishing, llm, sound, vo, whatsgood
from ..context import RunContext
from ..contracts import ClipSet, FinalVideo, Storyboard

SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}  # whats-good spec: 1080p
MUSIC_MODEL = "elevenlabs/music/v2.5"
SFX_MODEL = os.environ.get("NOSLOP_SFX_MODEL", "elevenlabs/sound-effects/v3")
MIN_TRACK_SCORE = 1.5  # ponytail: 2 real tracks scored 2.4-2.8; tune on more runs


class _Tracks(BaseModel):
    tracks: list[str] = Field(description='5 real, released songs, each as "Artist Title"')


def run(clipset: ClipSet, ctx: RunContext) -> FinalVideo:
    board = clipset.storyboard
    music = _music(board, ctx)
    durations = _durations(music, board)
    starts = [round(sum(durations[:i]), 3) for i in range(len(durations))]
    total = round(sum(durations), 3)
    with ThreadPoolExecutor(max_workers=2) as pool:  # foley and voice in parallel, ~1 min
        sfx_job = pool.submit(_foley, board, starts, durations, ctx)
        vo_job = pool.submit(_voiceover, board, starts, total, ctx)
        overlays = _finishing(clipset, ctx)
        sfx, vo_lines = sfx_job.result(), vo_job.result()
    with ctx.tracer.step("assemble", inputs={"clips": [c.uri for c in clipset.clips],
                                             "durations": durations}) as step:
        w, h = SIZES[board.aspect_ratio]
        final = ctx.artifact("final.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        filters = []
        n = len(clipset.clips)
        for i, (clip, d) in enumerate(zip(clipset.clips, durations)):
            cmd += ["-i", clip.uri]
            # ponytail: tpad freezes the last frame if a beat-snapped shot outruns its clip
            # (a few tenths of a second at most); render clips longer if it ever shows.
            filters.append(
                f"[{i}:v]tpad=stop_mode=clone:stop_duration=2,trim=duration={d},setpts=PTS-STARTPTS,"
                f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
                f"fps=30,format=yuv420p,setsar=1[b{i}]"
            )
        k = n
        for i, d in enumerate(durations):
            png = overlays.get(clipset.clips[i].shot_id, (None,))[0]
            if png is None:
                filters.append(f"[b{i}]null[v{i}]")
                continue
            cmd += ["-loop", "1", "-framerate", "30", "-t", f"{d}", "-i", str(png)]
            fade = 0.0 if board.shots[i].purpose == "endcard" else min(0.3, d / 4)
            filters.append(f"[{k}:v]format=rgba,fade=t=in:st={fade}:d=0.25:alpha=1[o{i}];"
                           f"[b{i}][o{i}]overlay=0:0:format=auto,format=yuv420p[v{i}]")
            k += 1
        graph = ";".join(filters) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[out]"
        bed = _mix(music, ctx) if music else None
        track = _soundtrack(bed, sfx, vo_lines, total, ctx)
        audio = ["-i", str(track)] if track else []  # inputs before any output option
        cmd += [*audio, "-filter_complex", graph, "-map", "[out]"]
        if track:
            cmd += ["-map", f"{k}:a", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-c:v", "libx264", "-crf", "18", "-movflags", "+faststart", str(final)]
        subprocess.run(cmd, check=True)
        step.tool_calls.append({"tool": "ffmpeg", "arguments": {"cmd": cmd}, "result": str(final)})
        layers = {"foley": [sid for sid, _, _ in sfx], "voiceover": [v[1] for v in vo_lines],
                  "finishing": {sid: placed for sid, (_, placed) in overlays.items()}}
        out = FinalVideo(path=str(final), duration_s=total, storyboard_title=board.concept.title,
                         music=music, layers=layers)
        step.outputs = out.model_dump()
    if not ctx.dry_run:
        out = _critique(out, clipset, durations, ctx)
    return out


def _finishing(clipset: ClipSet, ctx: RunContext) -> dict[str, tuple[Path, list[str]]]:
    """Overlay PNG per shot that has a super, a composited UI screenshot or an end-card logo."""
    size = SIZES[clipset.storyboard.aspect_ratio]
    out = {}
    with ctx.tracer.step("assemble.finishing") as step:
        for shot, clip in zip(clipset.storyboard.shots, clipset.clips):
            bg = Path(clip.keyframe_uri) if clip.keyframe_uri else _frame(clip.uri, ctx.artifact(f"finishing/{shot.id}-bg.png"))
            try:
                if r := finishing.overlay(shot, clipset.enhanced, size, bg, ctx.artifact(f"finishing/{shot.id}.png")):
                    out[shot.id] = r
            except Exception as ex:  # a bad font or asset shouldn't lose the film
                step.error = f"{shot.id}: {type(ex).__name__}: {ex}"[:500]
        step.outputs = {sid: placed for sid, (_, placed) in out.items()}
    return out


def _frame(video: str, dest: Path) -> Path | None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    ok = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-frames:v", "1", str(dest)],
                        capture_output=True).returncode == 0
    return dest if ok else None


def _foley(board: Storyboard, starts: list[float], durations: list[float],
           ctx: RunContext) -> list[tuple[str, float, Path]]:
    """One sound-effects clip per shot from its `audio` note: (shot id, start, path)."""
    if ctx.dry_run:
        return []
    jobs = [(s, t, d) for s, t, d in zip(board.shots, starts, durations) if s.audio.strip()]

    def one(job):
        shot, t, d = job
        with ctx.tracer.step("assemble.foley", inputs={"shot": shot.id, "audio": shot.audio}) as step:
            try:
                prompt = ("Foley and sound effects only, no music and no speech unless described. "
                          f"{shot.audio}")[:450]  # ponytail: model takes short prompts; trim, don't summarise
                r = fal.run(SFX_MODEL, {"text": prompt, "duration_seconds": max(0.5, min(d + 0.3, 22.0)),
                                        "prompt_influence": 0.5})
                return shot.id, t, fal.download(r["audio"]["url"], ctx.artifact(f"foley/{shot.id}.mp3"))
            except Exception as ex:  # one missing effect is better than no film
                step.error = f"{type(ex).__name__}: {ex}"[:500]
                return None

    with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as pool:
        return [r for r in pool.map(one, jobs) if r]


def _voiceover(board: Storyboard, starts: list[float], total: float,
               ctx: RunContext) -> list[tuple[float, str, Path, float]]:
    """TTS for shots with a `voiceover` line, timed with vo.fit: (start, line, path, playback rate)."""
    lines = [(t + 0.15, s.voiceover.strip()) for s, t in zip(board.shots, starts) if (s.voiceover or "").strip()]
    if ctx.dry_run or not lines:
        return []
    with ctx.tracer.step("assemble.voiceover", inputs={"lines": [l for _, l in lines], "voice": vo.VOICE}) as step:
        try:
            with ThreadPoolExecutor(max_workers=len(lines)) as pool:
                files = list(pool.map(lambda il: vo.tts(il[1][1], ctx.artifact(f"vo/{il[0]}.mp3")),
                                      enumerate(lines)))
        except Exception as ex:
            step.error = f"{type(ex).__name__}: {ex}"[:500]
            return []
        plan = vo.fit([t for t, _ in lines], [vo.probe(f)[0] for f in files], total)
        step.outputs = {"plan": plan, "overflow": [l for (_, l), p in zip(lines, plan) if p["overflow"]]}
        return [(t, line, f, p["rate"]) for (t, line), f, p in zip(lines, files, plan)]


def _soundtrack(bed: Path | None, sfx: list, vo_lines: list, total: float, ctx: RunContext) -> Path | None:
    """Music + foley, ducked under the voice, limited and loudnormed to -14 LUFS."""
    if not (bed or sfx or vo_lines):
        return None
    inputs, f, parts = [], [], []
    fmt = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"

    def add(path) -> int:
        inputs.extend(["-i", str(path)])
        return len(inputs) // 2 - 1

    if bed:
        f.append(f"[{add(bed)}:a]{fmt},volume={0.75 if sfx else 1}[m]")
        parts.append("[m]")
    for j, (_, t, path) in enumerate(sfx):
        ms = int(t * 1000)
        f.append(f"[{add(path)}:a]{fmt},afade=t=out:st={max(0.0, vo.probe(path)[0] - 0.2):.2f}:d=0.2,"
                 f"adelay={ms}|{ms}[f{j}]")
        parts.append(f"[f{j}]")
    f.append("".join(parts) + f"amix=inputs={len(parts)}:normalize=0,apad[bed]" if parts else
             "anullsrc=r=48000:cl=stereo[bed]")
    if vo_lines:
        for j, (t, _, path, rate) in enumerate(vo_lines):
            ms = int(t * 1000)
            f.append(f"[{add(path)}:a]{fmt},atempo={rate},adelay={ms}|{ms}[l{j}]")
        f.append("".join(f"[l{j}]" for j in range(len(vo_lines))) +
                 f"amix=inputs={len(vo_lines)}:normalize=0,volume=1.6,apad,asplit[vo][key]")
        f.append("[bed][key]sidechaincompress=threshold=0.02:ratio=5:attack=30:release=350[ducked]")
        f.append("[ducked][vo]amix=inputs=2:normalize=0[mixed]")
    else:
        f.append("[bed]anull[mixed]")
    f.append(f"[mixed]atrim=0:{total},alimiter=limit=0.95,loudnorm=I=-14:TP=-1:LRA=11,"
             f"aresample=48000[a]")
    out = ctx.artifact("soundtrack.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(f),
                    "-map", "[a]", "-t", str(total), str(out)], check=True)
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
        return "Music: NONE (music selection failed)."
    track = f"'{music.get('artist')} - {music.get('title')}'" if music.get("title") else "generated music"
    return (f"Music: {track} ({music['source']}), {music['tempo_bpm']} BPM. "
            f"Every cut is on a beat; the cut into the payoff lands on the track's drop at "
            f"{music['drop']}s with 0.5s of silence before it; the film ends on a beat with a 0.4s tail.")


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
            f"Music brief: {board.music_brief}\n\nAs delivered: {_audio_note(video.music)} {_layers_note(video.layers)}"
        )
        step.prompt = whatsgood.critique_prompt("final", material)
        batch = whatsgood.critique("final", material, image_urls=[fal.upload(sheet)])
        cr = next((c for c in batch.critiques), None)
        result = whatsgood.score("final", cr) if cr else {"verdict": "reject",
                                                           "top_fix": "no critique returned"}
        step.outputs = result
        return video.model_copy(update={"contact_sheet": str(sheet), "critique": result})


def _layers_note(layers: dict[str, Any]) -> str:
    fx = ", ".join(layers.get("foley", [])) or "none"
    voice = " / ".join(f'"{l}"' for l in layers.get("voiceover", [])) or "none"
    fin = "; ".join(f"{sid}: {', '.join(p)}" for sid, p in layers.get("finishing", {}).items()) or "none"
    return (f"Foley laid per shot from each shot's intended_audio (ElevenLabs sound effects): {fx}. "
            f"Voice-over: {voice}. Finishing applied (supers, composited real UI, end-card logo): {fin}. "
            "Anything in the edit list's overlay_text or finishing that isn't listed here did not land.")
