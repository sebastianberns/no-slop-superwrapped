"""assemble: foley per shot, voice-over only where asked, finishing overlays, one mixed track."""

import subprocess
from pathlib import Path

from PIL import Image

from no_slop_superwrapped import fal, finishing, sound, vo
from no_slop_superwrapped.context import RunContext
from no_slop_superwrapped.contracts import (Asset, BrandKit, Brief, Clip, ClipSet, Concept, EnhancedBrief,
                                            Shot, Storyboard, Territory)
from no_slop_superwrapped.stages import assemble


def _ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)


def _fixture(tmp_path):
    ui = tmp_path / "ui.png"
    Image.new("RGB", (800, 500), (250, 250, 245)).save(ui)
    logo = tmp_path / "logo.png"
    im = Image.new("RGBA", (300, 80), (0, 0, 0, 0))
    im.paste((30, 30, 30, 255), (10, 10, 290, 70))
    im.save(logo)
    enhanced = EnhancedBrief(
        brief=Brief(slug="x", name="x", description="d", raw="r"), brand_summary="s",
        brand_kit=BrandKit(palette=["#d1e043", "#292929", "#fcfcf8"]), products=[], objective="o", audience="a",
        assets=[Asset(id="ui-shot", kind="product_image", uri="u", local_path=str(ui)),
                Asset(id="logo-wordmark", kind="logo", uri="u", local_path=str(logo))])
    c = Concept(id="c1", title="t", logline="", hook="", rationale="",
                territory=Territory(format="f", tone="t", structure="s"))
    shots = [Shot(id="s1", duration_s=3, purpose="hook", keyframe_prompt="k", motion_prompt="m",
                  audio="a wet tick as a fly lands"),
             Shot(id="s2", duration_s=3, purpose="product", keyframe_prompt="k", motion_prompt="m",
                  audio="paper whisper", overlay_text="Without a meeting bot.",
                  finishing="Composite the real UI asset 'ui-shot' as a window.", voiceover="Humans only."),
             Shot(id="s3", duration_s=3, purpose="endcard", keyframe_prompt="k", motion_prompt="m",
                  overlay_text="Notes, actions and memory.")]
    clips = []
    for i, s in enumerate(shots):
        p = tmp_path / f"{s.id}.mp4"
        _ff("-f", "lavfi", "-i", f"color=c={['0xd1e043', '0x292929', '0x292929'][i]}:s=640x360:d=3:r=30",
            "-pix_fmt", "yuv420p", str(p))
        clips.append(Clip(shot_id=s.id, uri=str(p), duration_s=3))
    return ClipSet(storyboard=Storyboard(concept=c, shots=shots), clips=clips, enhanced=enhanced)


def test_overlay_places_super_ui_and_endcard_logo(tmp_path):
    cs = _fixture(tmp_path)
    s2 = finishing.overlay(cs.storyboard.shots[1], cs.enhanced, (1920, 1080), None, tmp_path / "o2.png")
    assert s2 and set(s2[1]) == {"ui:ui-shot", "super"}
    s3 = finishing.overlay(cs.storyboard.shots[2], cs.enhanced, (1920, 1080), None, tmp_path / "o3.png")
    assert s3 and set(s3[1]) == {"super", "logo:logo-wordmark"}
    assert finishing.overlay(cs.storyboard.shots[0], cs.enhanced, (1920, 1080), None, tmp_path / "o1.png") is None
    # type on dark graphite picks the light palette colour, not lime-on-graphite or graphite
    bg = tmp_path / "dark.png"
    Image.new("RGB", (1920, 1080), (41, 41, 41)).save(bg)
    assert finishing._readable(["#d1e043", "#292929", "#fcfcf8"], Image.open(bg))[:3] == (252, 252, 248)


def test_assemble_lays_foley_voice_and_finishing(tmp_path, monkeypatch):
    cs = _fixture(tmp_path)
    calls = []

    def run(app, args):
        calls.append((app, args))
        return {"audio": {"url": f"https://fal/{app.split('/')[-1]}-{len(calls)}.mp3"}}

    def download(url, dest):
        dest.parent.mkdir(parents=True, exist_ok=True)
        _ff("-f", "lavfi", "-i", "sine=f=440:duration=1", str(dest))
        return dest

    monkeypatch.setattr(fal, "run", run)
    monkeypatch.setattr(fal, "download", download)
    ctx = RunContext.create("x", "b", run_dir=tmp_path / "run")
    monkeypatch.setattr(assemble, "_music", lambda board, ctx: {
        "source": "synth", **sound.analyse(str(sound.synth(tmp_path / "m.wav", 15, 8)), 9, 6, [3, 3, 3])})
    monkeypatch.setattr(assemble, "_critique", lambda out, *a: out)
    out = assemble.run(cs, ctx)

    sfx = [a for app, a in calls if app == assemble.SFX_MODEL]
    assert len(sfx) == 2 and "wet tick" in sfx[0]["text"]  # s3 has no audio note
    assert [a["text"] for app, a in calls if app == vo.MODEL] == ["Humans only."]
    assert out.layers["foley"] == ["s1", "s2"] and out.layers["voiceover"] == ["Humans only."]
    assert set(out.layers["finishing"]) == {"s2", "s3"}
    streams = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0",
                              out.path], capture_output=True, text=True).stdout.split()
    assert streams == ["video", "audio"] and abs(vo.probe(out.path)[0] - out.duration_s) < 0.2
