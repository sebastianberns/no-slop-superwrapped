import json
import subprocess
from pathlib import Path

from typer.testing import CliRunner

from no_slop_superwrapped.cli import app
from no_slop_superwrapped.contracts import StoryboardSet

ROOT = Path(__file__).resolve().parents[1]
runner = CliRunner()


def test_dry_run_end_to_end(tmp_path):
    run_dir = tmp_path / "run"
    result = runner.invoke(app, ["run", str(ROOT / "briefs/01-ep-133.md"), "--dry-run",
                                 "--seed", "1", "--run-dir", str(run_dir)])
    assert result.exit_code == 0, result.output

    assert (run_dir / "final.mp4").stat().st_size > 0
    trace = json.loads((run_dir / "traces.json").read_text())
    assert trace["output_video"].endswith("final.mp4")
    assert trace["finished_at"]
    assert [s["name"] for s in trace["steps"]][0] == "enhance"

    boards = StoryboardSet.model_validate_json((run_dir / "02-storyboards.json").read_text())
    assert 15 <= boards.chosen.duration_s <= 20

    # sound: a music stream, and the cut into the payoff shot sits on the track's drop
    streams = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0",
                              str(run_dir / "final.mp4")], capture_output=True, text=True).stdout.split()
    assert streams == ["video", "audio"]
    final = json.loads((run_dir / "04-final.json").read_text())
    assert final["music"]["drop"] in final["music"]["cuts"]
    assert 15 <= final["duration_s"] <= 20


def test_resume_keeps_seed(tmp_path):
    run_dir = tmp_path / "run"
    brief = str(ROOT / "briefs/02-nike.md")
    runner.invoke(app, ["run", brief, "--dry-run", "--seed", "42", "--run-dir", str(run_dir)])
    result = runner.invoke(app, ["run", brief, "--dry-run", "--from", "generate",
                                 "--run-dir", str(run_dir)])
    assert result.exit_code == 0, result.output
    assert json.loads((run_dir / "traces.json").read_text())["seed"] == 42


def test_run_all_runs_briefs_in_parallel(tmp_path, monkeypatch):
    import shutil
    monkeypatch.chdir(tmp_path)
    for b in ("01-ep-133.md", "02-nike.md"):
        (tmp_path / "briefs").mkdir(exist_ok=True)
        shutil.copy(ROOT / "briefs" / b, tmp_path / "briefs" / b)
    result = runner.invoke(app, ["run-all", "briefs", "--dry-run"])
    assert result.exit_code == 0, result.output
    finals = list(tmp_path.glob("outputs/*/*/final.mp4"))
    assert {f.parts[-3] for f in finals} == {"01-ep-133", "02-nike"}
