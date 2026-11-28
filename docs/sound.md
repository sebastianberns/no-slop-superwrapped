# Sound: real tracks, cut to the music

Decisions for how the harness scores a film with existing tracks. Rights are out of scope for now.
Code: `src/no_slop_superwrapped/sound.py` (analysis), wired in at `stages/assemble.py`.

## 1. Where tracks come from: 30s previews from the iTunes Search API

| Option | Verdict |
|---|---|
| Pre-curated local library | **No.** Ruled out: tracks can't be local. |
| `yt-dlp` full tracks | **No.** 5–20s per track, and fails on rate limits, extractor breakage and lyric-video or live versions. Too many failure points for an unattended run. |
| Spotify previews | **No.** `preview_url` is gone for new apps, and it needs OAuth. |
| **iTunes Search API preview** | **Yes.** No key, about 1s per track, a 30s AAC (~1 MB) from Apple's CDN, usually the hook or chorus. |
| Deezer API preview (`api.deezer.com/search?q=`) | Backup if iTunes has no hit. Same shape: 30s MP3, no key. Not built yet. |

A 30s window is enough for an 18s film, and the hook is usually where the lift is. The cost is that we pick a
section from 30s, not from the whole song.

## 2. Matching a track to a concept: the LLM names tracks, code checks them

No offline tag database. At the concept stage, the model reads `constraints.emotion`, `sound_plan` and the
per-beat `sound` notes and names **5 real tracks** as `"artist title"`, briefed to want a melodic track
(rule 25), a tempo that fits the edit pace, and an audible lift or drop.
Code then fetches all 5 (in parallel, about 2s total) and measures each one:

- `tempo_bpm`: strongest tempogram peak in 70–180 BPM
- `melodic`: harmonic share of energy (HPSS). This is a weak proxy, so calibrate its threshold on a few runs. D.A.N.C.E. scores 0.46 and Midnight City 0.76.
- `score`: how strong the turn is near the target, plus strength at the start and the end (see §3)

The best score wins, and every candidate goes into `traces.json`, analysis included.
If nothing clears a threshold (to calibrate; around 2.0 so far), use the fallback in §6.

## 3. Choosing the 15–20s section (librosa only)

Implemented in `analyse()`. We use librosa only: madmom is unmaintained on 3.12, and essentia is a heavy install for little gain.

1. Beats come from `beat_track`, seeded with the tempogram tempo. librosa's 120 BPM prior read Midnight City as 136 instead of 103. The beat grid is then extended to both ends of the clip, because the tracker drops the quiet beats of a build-up.
2. Per-beat features are MFCC + chroma (structure), RMS (energy) and peak onset (hits).
3. Drop score per beat = Foote novelty (2-bar checkerboard on the self-similarity matrix) + energy lift (next bar minus previous bar) + 0.5 × onset.
4. Every beat is tried as a start. The end is the strongest-hit beat within ±1s of the target length. The turn is the best drop beat within ±1.5s of the target turn (default 11s of 18s, about 61%), with a penalty for distance from the target. Scoring also favours a loud start on a bar line and an end on a hit.

Checked by a synthetic self-test (`--demo`: drop at 12s, found at 12.05s) and two previews:

| Track | BPM | Section (track time) | Drop (film time) | Checked |
|---|---|---|---|---|
| M83, *Midnight City* | 103.4 | 5.22–22.38s (17.2s) | 10.87s | Lift from −10 to −2 dB starts at 15.9s in the track; found at 16.09s |
| Justice, *D.A.N.C.E.* | 112.3 | 8.66–27.26s (18.6s) | 11.17s | Energy comes back at about 19.8s in the track |

Both runs took about 5s together. Through `assemble`, the whole music step (fetch, analyse, mix) adds about 10s plus one LLM call.

## 4. Beat times drive the edit

- Music is picked in `assemble`, after the clips are rendered. `generate` already renders each clip to whole seconds (at least 3s), and `assemble` trims it, so the snapped lengths fit almost always. If a snapped shot runs past its clip (by a few tenths at most), `tpad` freezes the last frame.
- The turn is the start of the storyboard's `payoff` shot, or 62% of the running time if there isn't one.
- Storyboard shot durations are scaled to the section length, and each boundary snaps to a beat, left to right, so no two shots ever merge. The boundary nearest the turn is **moved onto the drop**. This is the `cuts` output. With no `--shots`, it cuts every 2 bars plus the drop.
- The end frame lands on the section's last beat (a hit), and music stops there with a 0.4s tail fade.

## 5. Foley, the pre-drop silence and the final mix

- **Foley per key action:** run `mirelo-ai/sfx2.0/video-to-audio` on each rendered shot that has a physical action. It syncs to the picture, which beats placing SFX by hand.
- **Designed hits** (the reveal impact, the brand sting): use `elevenlabs/sound-effects/v3` from the beat's `sound` note, placed on the drop or the end beat.
- **Silence before the reveal:** music goes to 0 for 0.5s, `silence_before_drop`, right before the drop. Foley may carry through it, for example a breath or a click. Rule 26.
- **Mix** (no `drawtext` needed):

```sh
ffmpeg -i music.m4a -i foley.wav -i hits.wav -filter_complex \
 "[0:a]atrim=START:END,asetpts=PTS-STARTPTS,volume='if(between(t,A,B),0,1)':eval=frame,afade=t=out:st=L-0.4:d=0.4[m];\
  [1:a][2:a]amix=inputs=2:normalize=0,asplit[fx1][fx2];\
  [m][fx1]sidechaincompress=threshold=0.05:ratio=4:release=200[mduck];\
  [mduck][fx2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1:LRA=11" -ar 48000 mix.wav
```

Use **two-pass** loudnorm on the final mix. Single pass landed at −12.3 LUFS instead of −14 on an 18s clip.

## 6. Fallback: generated music

Trigger: all fetches fail, no candidate clears the threshold, or the time budget is gone. Call
`elevenlabs/music/v2.5` with a prompt built from `sound_plan` (melodic, BPM, "lift at 11s, stop on a hit at 18s"),
at `music_length_ms` of about 20000. Run the **same `analyse()`** on the result to get beats, the drop and cuts, so the edit code never changes.

## In the pipeline (`stages/assemble.py`)

1. `assemble.music` (one traced step): the LLM (whats-good system prompt, low effort) names 5 tracks from emotion, `sound_plan`, `music_brief` and the per-beat sound notes. Then `sound.pick()` fetches and analyses them in parallel, and the best goes ahead if its score is at least `MIN_TRACK_SCORE` (1.5). Otherwise ElevenLabs music runs through the same `analyse()`. If everything fails, the film keeps its storyboard timing and goes out silent; the run never fails over sound.
2. Clips are trimmed to the beat-snapped durations.
3. `_mix`: section, pre-drop silence, tail fade, two-pass loudnorm. Muxed as AAC; the final file measured −14.5 LUFS.
4. `FinalVideo.music` holds the full analysis, and the final critic is told which track was used and where the drop is.
5. Dry runs use `sound.synth()`, an offline click track with a drop, so tests exercise the whole path with no network.

## Not done yet

- Foley and SFX per key action (§5).
- Deezer backup source.
- Calibrate the score and `melodic` thresholds on more tracks.
- Bar phase assumes bar = 4 beats from beat 0. Use real downbeat detection if cuts feel off the bar.
