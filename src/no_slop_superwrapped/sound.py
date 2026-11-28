"""Real tracks for the film: fetch 30s previews and pick the best section to cut to.

Used by stages/assemble.py. Also a CLI for trying tracks by hand:

    uv run python -m no_slop_superwrapped.sound --search "M83 Midnight City" --length 18 --turn 11 --shots 3,4,4,4,3
    uv run python -m no_slop_superwrapped.sound --demo     # offline self-check

`analyse()` returns the section start/end (track time), and beats, bars, drop and cuts in film
time (0 = section start). Decisions and the reasons behind them are in docs/sound.md.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import librosa
import numpy as np

SR = 22050


def fetch_preview(query: str, out_dir: Path) -> dict | None:
    """iTunes Search API: no key, ~1s, a 30s AAC preview (usually the hook). None if no hit."""
    url = "https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": query, "media": "music", "entity": "song", "limit": 1})
    hits = json.load(urllib.request.urlopen(url, timeout=10))["results"]
    if not hits or not hits[0].get("previewUrl"):
        return None
    h = hits[0]
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{h['trackId']}.m4a"
    urllib.request.urlretrieve(h["previewUrl"], path)
    return {"query": query, "artist": h["artistName"], "title": h["trackName"], "path": str(path)}


def load(path: str) -> np.ndarray:
    # ffmpeg decode: handles m4a/mp3/wav without audioread
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def _norm(x):
    x = np.asarray(x, float)
    return (x - x.min()) / (np.ptp(x) or 1.0)


def analyse(path: str, length=18.0, turn=11.0, shots=None) -> dict:
    y = load(path)
    # beat_track's 120-BPM prior picked 136 over the true 103 on Midnight City; take the strongest
    # tempogram peak in a sane range instead. ponytail: can still pick half/double time on some tracks.
    oenv = librosa.onset.onset_strength(y=y, sr=SR)
    tg = librosa.feature.tempogram(onset_envelope=oenv, sr=SR).mean(1)
    bpms = librosa.tempo_frequencies(len(tg), sr=SR)
    ok = (bpms >= 70) & (bpms <= 180)
    tempo, beat_frames = librosa.beat.beat_track(onset_envelope=oenv, sr=SR, bpm=float(bpms[ok][tg[ok].argmax()]))
    beats = librosa.frames_to_time(beat_frames, sr=SR)
    if len(beats) < 8:
        raise ValueError(f"{path}: too few beats to cut to")
    period = float(np.median(np.diff(beats)))
    # The tracker drops quiet beats before a loud section (i.e. the build-up we want), so extend
    # the grid at the tracked tempo to both ends of the clip.
    # ponytail: assumes steady tempo; internal gaps/tempo changes stay as tracked.
    dur = len(y) / SR
    beats = np.r_[np.arange(beats[0] - period, 0, -period)[::-1], beats,
                  np.arange(beats[-1] + period, dur - 0.05, period)]
    beat_frames = librosa.time_to_frames(beats, sr=SR)

    # Per-beat features: timbre + harmony for structure, loudness for energy.
    mfcc = librosa.feature.mfcc(y=y, sr=SR, n_mfcc=13)
    chroma = librosa.feature.chroma_cqt(y=y, sr=SR)
    rms = librosa.feature.rms(y=y)[0]
    # sync() column 0 is the stretch before the first beat; drop it so column i = [beat i, beat i+1).
    f = librosa.util.sync(np.vstack([_norm(mfcc), chroma]), beat_frames)[:, 1:]
    e = librosa.util.sync(rms[None], beat_frames)[0][1:]
    hit = librosa.util.sync(oenv[None], beat_frames, aggregate=np.max)[0][1:]

    # Foote novelty on the beat self-similarity matrix (2-bar checkerboard) = "something changes here".
    f = f / (np.linalg.norm(f, axis=0, keepdims=True) + 1e-9)
    ssm, k = f.T @ f, 8
    g = np.outer(np.r_[-np.ones(k), np.ones(k)], np.r_[-np.ones(k), np.ones(k)])
    pad = np.pad(ssm, k, mode="edge")
    novelty = np.array([(pad[i:i + 2 * k, i:i + 2 * k] * g).sum() for i in range(len(beats))])
    # Energy lift: next bar louder than the previous bar = drop, not just a change.
    lift = np.array([e[i:i + 4].mean() - e[max(0, i - 4):i].mean() if i >= 1 else 0 for i in range(len(beats))])
    drop_score = _norm(novelty) + _norm(np.maximum(lift, 0)) + 0.5 * _norm(hit)

    # Every beat is a candidate start; the end is the strongest-hit beat within +-1s of the target length.
    # ponytail: bars assumed = 4 beats from beat 0; use real downbeat detection if cuts feel off the bar.
    best = None
    for s in range(len(beats)):
        ends = [j for j in range(s + 1, len(beats)) if abs(beats[j] - beats[s] - length) <= 1.0]
        if not ends:
            continue
        j = max(ends, key=lambda j: hit[j] - abs(beats[j] - beats[s] - length) * 0.2)
        win = [i for i in range(s, j) if abs(beats[i] - beats[s] - turn) <= 1.5]
        if not win:
            continue
        d = max(win, key=lambda i: drop_score[i])
        score = (drop_score[d] - 0.2 * abs(beats[d] - beats[s] - turn)  # a real turn, near the target
                 + 0.5 * _norm(e)[s] + 0.5 * _norm(hit)[s]   # strong start, not a fade-in
                 + 0.3 * _norm(hit)[j]             # end on a hit
                 + 0.3 * (s % 4 == 0))             # start on a bar line
        if best is None or score > best[0]:
            best = (score, s, j, d)
    if best is None:
        raise ValueError(f"{path}: no {length}s section with a turn at {turn}s fits")
    score, s, j, d = best
    t0, t1, drop = float(beats[s]), float(beats[j]), float(beats[d])
    rel = [round(float(b) - t0, 3) for b in beats[s:j + 1]]
    drop_rel = round(drop - t0, 3)

    harm, perc = librosa.effects.hpss(y[int(t0 * SR):int(t1 * SR)])
    return {
        "path": path,
        "score": round(float(score), 3),
        "tempo_bpm": round(float(np.atleast_1d(tempo)[0]), 1),
        "melodic": round(float(np.sum(harm ** 2) / (np.sum(harm ** 2) + np.sum(perc ** 2) + 1e-9)), 2),
        "section": {"start": round(t0, 3), "end": round(t1, 3), "length": round(t1 - t0, 3)},
        "drop": drop_rel,
        "silence_before_drop": [round(max(0.0, drop_rel - 0.5), 3), drop_rel],
        "beats": rel,
        "bars": rel[::4],
        "cuts": snap_cuts(shots, rel, drop_rel) if shots else sorted(set(rel[8:-1:8] + [drop_rel])),
        "beat_period": round(period, 3),
    }


def snap_cuts(shots: list[float], beats: list[float], drop: float) -> list[float]:
    """Storyboard shot boundaries, scaled to the section, each on a beat; the one nearest the drop
    goes on the drop. Left to right and strictly increasing, so no shot is ever snapped away."""
    length = beats[-1]
    bounds = np.cumsum(shots)[:-1] * (length / sum(shots))
    k_turn = int(np.argmin(np.abs(bounds - drop)))
    cuts, prev = [], 0.0
    for i, x in enumerate(bounds):
        left = len(bounds) - i - 1  # boundaries still to place after this one
        ok = [b for b in beats if prev < b < length and sum(c > b for c in beats[:-1]) >= left]
        c = drop if i == k_turn and drop > prev else min(ok, key=lambda b: abs(b - x))
        cuts.append(c)
        prev = c
    return cuts


def pick(queries: list[str], out_dir: Path, length=18.0, turn=11.0, shots=None) -> list[dict]:
    """Fetch every query's preview in parallel, analyse each, best first. Bad queries are skipped."""
    def get(q):
        try:
            return fetch_preview(q, out_dir)
        except Exception as ex:  # one bad search must not kill the run
            print(f"search failed: {q}: {ex}", file=sys.stderr)
    with ThreadPoolExecutor(max(1, len(queries))) as pool:
        tracks = [t for t in pool.map(get, queries) if t]
    results = []
    for t in tracks:
        try:
            results.append({**t, **analyse(t["path"], length, turn, shots)})
        except Exception as ex:
            results.append({**t, "error": str(ex)})
    return sorted(results, key=lambda r: -r.get("score", -1))


def synth(path: Path, duration=24.0, drop_at=12.0, bpm=120) -> Path:
    """Offline stand-in track: quiet 4/4 kicks, then a loud kick + tone drop at drop_at."""
    t = np.arange(int(SR * duration)) / SR
    y = np.zeros_like(t)
    for b in np.arange(0, duration, 60 / bpm):
        n = int(b * SR)
        env = np.sin(2 * np.pi * (80 if b < drop_at else 60) * t[:800]) * np.exp(-t[:800] * 40)
        y[n:n + 800] += (0.2 if b < drop_at else 0.9) * env[: len(y) - n]
    y += np.where(t >= drop_at, 0.3 * np.sin(2 * np.pi * 440 * t) * np.sin(2 * np.pi * 2 * t) ** 2, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", str(path)],
                   input=y.astype(np.float32).tobytes(), check=True)
    return path


def demo():
    with tempfile.TemporaryDirectory() as d:
        r = analyse(str(synth(Path(d) / "synth.wav")), length=18, turn=11, shots=[3, 4, 4, 4, 3])
    assert abs(r["section"]["start"] + r["drop"] - 12) <= 0.3, r
    assert 17 <= r["section"]["length"] <= 19, r
    assert len(r["cuts"]) == 4 and r["cuts"] == sorted(set(r["cuts"])) and r["drop"] in r["cuts"], r
    # many short shots on a slow grid: every shot must survive snapping
    cuts = snap_cuts([1.5] * 12, [round(i * 0.8, 3) for i in range(24)], 11.2)
    assert len(cuts) == 11 and cuts == sorted(set(cuts)) and 11.2 in cuts, cuts
    print("demo ok:", r["section"], "drop", r["drop"], "cuts", r["cuts"])


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("files", nargs="*")
    p.add_argument("--search", action="append", default=[], help='"artist title", repeatable')
    p.add_argument("--length", type=float, default=18.0)
    p.add_argument("--turn", type=float, default=11.0)
    p.add_argument("--shots", help="storyboard shot durations, e.g. 3,4,4,4,3")
    p.add_argument("--out-dir", default=tempfile.mkdtemp(prefix="tracks-"))
    p.add_argument("--demo", action="store_true")
    a = p.parse_args(argv)
    if a.demo:
        return demo()
    shots = [float(x) for x in a.shots.split(",")] if a.shots else None
    results = pick(a.search, Path(a.out_dir), a.length, a.turn, shots)
    results += [{"path": f, **analyse(f, a.length, a.turn, shots)} for f in a.files]
    print(json.dumps(sorted(results, key=lambda r: -r.get("score", -1)), indent=1))


if __name__ == "__main__":
    main()
