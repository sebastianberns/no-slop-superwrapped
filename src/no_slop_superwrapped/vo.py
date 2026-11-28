"""Voice-over: timed lines → TTS on fal → placed on the film's timeline.

assemble uses tts() and fit() for storyboards whose shots carry a `voiceover` line. As a hand tool:

    uv run python -m no_slop_superwrapped.vo script.json film.mp4 -o film_vo.mp4
    uv run python -m no_slop_superwrapped.vo --demo      # self-check, no fal calls

Script JSON: {"voice": "Brian", "lines": [{"t": 0.4, "text": "[whispers] ..."}]}. `t` is when the line
starts in film time. Lines that run long are sped up (max 1.15x); anything still too long is reported
as overflow so the copy can be cut. The film's own audio is ducked under the voice.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import fal

MODEL = os.environ.get("NOSLOP_VO_MODEL", "fal-ai/elevenlabs/tts/eleven-v3")
VOICE = os.environ.get("NOSLOP_VO_VOICE", "Brian")
GAP, TAIL, MAX_RATE = 0.15, 0.3, 1.15


def probe(path) -> tuple[float, bool]:
    """(duration, has_audio)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    return float(d["format"]["duration"]), any(s["codec_type"] == "audio" for s in d["streams"])


def fit(starts: list[float], durs: list[float], end: float) -> list[dict]:
    """Per line: playback rate so it ends before the next line (or the film end)."""
    plan = []
    for i, (t, d) in enumerate(zip(starts, durs)):
        slot = (starts[i + 1] - GAP if i + 1 < len(starts) else end - TAIL) - t
        need = d / slot if slot > 0 else float("inf")
        rate = min(max(need, 1.0), MAX_RATE)
        plan.append(dict(t=t, dur=round(d, 2), slot=round(slot, 2), rate=round(rate, 3), overflow=need > MAX_RATE))
    return plan


def tts(text: str, dest: Path, voice: str = VOICE, model: str = MODEL) -> Path:
    out = fal.run(model, {"text": text, "voice": voice})
    return fal.download(out["audio"]["url"], dest)


def mix(video, line_files, starts, out, duck_db=-14) -> list[dict]:
    """Hand-tool mix: voice lines over a finished film, its own audio ducked under them."""
    end, has_audio = probe(video)
    plan = fit(starts, [probe(f)[0] for f in line_files], end)
    inputs, f = ["-i", str(video)], []
    for p in line_files:
        inputs += ["-i", str(p)]
    n = len(line_files)
    for i, p in enumerate(plan):
        ms = int(p["t"] * 1000)
        f.append(f"[{i + 1}:a]aresample=48000,aformat=channel_layouts=stereo,atempo={p['rate']},adelay={ms}|{ms}[l{i}]")
    f.append("".join(f"[l{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,volume=1.6,asplit[vo][key]")
    if has_audio:
        ratio = round(10 ** (-duck_db / 20), 1)
        f.append("[0:a]aresample=48000,aformat=channel_layouts=stereo[bed]")
        f.append(f"[bed][key]sidechaincompress=threshold=0.02:ratio={ratio}:attack=30:release=350[ducked]")
        f.append("[ducked][vo]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]")
    else:
        f += ["[key]anullsink", "[vo]alimiter=limit=0.95[a]"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(f),
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-t", str(end), str(out)], check=True)
    return plan


def demo():
    """Self-check: timing maths, then a real ffmpeg mix of tone 'lines' over a test video."""
    p = fit([0.0, 2.0, 5.0], [1.0, 3.3, 3.0], end=8.0)
    assert p[0]["rate"] == 1.0, p                                    # fits
    assert p[1]["rate"] == MAX_RATE and p[1]["overflow"], p          # too long even at 1.15x
    assert 1.0 < p[2]["rate"] <= MAX_RATE and not p[2]["overflow"], p  # sped up
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        sh = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
        sh("-f", "lavfi", "-i", "testsrc=size=320x180:rate=24:duration=6", "-f", "lavfi", "-i",
           "sine=f=110:duration=6", "-shortest", "-c:v", "libx264", d / "v.mp4")
        for i, hz in enumerate((440, 660)):
            sh("-f", "lavfi", "-i", f"sine=f={hz}:duration=1", d / f"l{i}.mp3")
        mix(d / "v.mp4", [d / "l0.mp3", d / "l1.mp3"], [0.5, 3.0], d / "o.mp4")
        dur, has_audio = probe(d / "o.mp4")
        assert has_audio and abs(dur - 6) < 0.15, dur
    print("demo ok")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("script", nargs="?")
    p.add_argument("video", nargs="?")
    p.add_argument("-o", "--out")
    p.add_argument("--demo", action="store_true")
    a = p.parse_args(argv)
    if a.demo:
        return demo()
    s = json.loads(Path(a.script).read_text())
    lines = sorted(s["lines"], key=lambda l: l["t"])
    out = Path(a.out or Path(a.video).with_name(Path(a.video).stem + "_vo.mp4"))
    work = out.with_suffix("")
    voice = s.get("voice", VOICE)
    with ThreadPoolExecutor(8) as ex:
        files = list(ex.map(lambda il: tts(il[1]["text"], work / f"vo_{il[0]}.mp3", voice),
                            enumerate(lines)))
    plan = mix(a.video, files, [l["t"] for l in lines], out)
    overflow = [l["text"] for l, p in zip(lines, plan) if p["overflow"]]
    print(json.dumps({"out": str(out), "plan": plan, "overflow": overflow}, indent=2))
    sys.exit(1 if overflow else 0)


if __name__ == "__main__":
    main()
