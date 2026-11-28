"""CLI: run the whole pipeline, or any single stage from a JSON file.

    no-slop-superwrapped run briefs/02-nike.md --dry-run
    no-slop-superwrapped ideate outputs/02-nike/<run>/01-enhanced.json --dry-run
    no-slop-superwrapped run briefs/02-nike.md --from generate --run-dir outputs/02-nike/<run>
"""

from __future__ import annotations

import subprocess
import sys
import time
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Annotated, Optional

import typer
from pydantic import BaseModel

from . import stages
from .context import RunContext
from .contracts import ClipSet, EnhancedBrief, StoryboardSet

app = typer.Typer(no_args_is_help=True, add_completion=False)

# stage name → (input artifact, input model, output artifact)
ARTIFACTS = {
    "enhance": ("00-brief.json", None, "01-enhanced.json"),
    "ideate": ("01-enhanced.json", EnhancedBrief, "02-storyboards.json"),
    "generate": ("02-storyboards.json", StoryboardSet, "03-clips.json"),
    "assemble": ("03-clips.json", ClipSet, "04-final.json"),
}

DryRun = Annotated[bool, typer.Option("--dry-run", help="Dummy outputs, no API calls")]
Seed = Annotated[Optional[int], typer.Option(help="Seed for territory sampling (random if unset)")]
RunDir = Annotated[Optional[Path], typer.Option("--run-dir", help="Existing run dir to write into")]


def _save(ctx: RunContext, name: str, model: BaseModel) -> None:
    ctx.artifact(name).write_text(model.model_dump_json(indent=2))


def _run_stages(ctx: RunContext, current: BaseModel, start: str) -> BaseModel:
    # Start each storyboard's keyframes as soon as ideation finishes it, in the background;
    # generate then reuses them from the keyframe cache.
    prewarm = ThreadPoolExecutor(max_workers=2)
    pending: list[Future] = []
    if not ctx.dry_run:
        ctx.on_storyboard = lambda board, enhanced: pending.append(
            prewarm.submit(stages.generate.prewarm, board, enhanced, ctx))
    try:
        for name in stages.ORDER[stages.ORDER.index(start):]:
            if name == "generate":
                for f in pending:
                    try:
                        f.result()
                    except Exception as e:  # generate renders whatever is missing
                        typer.echo(f"  prewarm failed ({type(e).__name__}: {e}); generate will retry")
            current = getattr(stages, name).run(current, ctx)
            _save(ctx, ARTIFACTS[name][2], current)
            typer.echo(f"✓ {name:<9} → {ctx.artifact(ARTIFACTS[name][2])}")
    finally:
        prewarm.shutdown(wait=False, cancel_futures=True)
    return current


@app.command()
def run(
    brief: Path,
    dry_run: DryRun = False,
    seed: Seed = None,
    from_stage: Annotated[str, typer.Option("--from", help=f"One of {stages.ORDER}")] = "enhance",
    run_dir: RunDir = None,
) -> None:
    """Brief → final video, end to end (or resume from a stage)."""
    if from_stage not in stages.ORDER:
        raise typer.BadParameter(f"--from must be one of {stages.ORDER}")
    if from_stage != "enhance" and run_dir is None:
        raise typer.BadParameter("--from needs --run-dir pointing at an earlier run")
    b = stages.enhance.load_brief(brief)
    ctx = RunContext.create(b.slug, str(brief), run_dir=run_dir, dry_run=dry_run, seed=seed)
    ctx.tracer.set(seed=ctx.seed, dry_run=dry_run)
    if from_stage == "enhance":
        _save(ctx, "00-brief.json", b)
        current: BaseModel = b
    else:
        in_name, in_model, _ = ARTIFACTS[from_stage]
        current = in_model.model_validate_json(ctx.artifact(in_name).read_text())
    final = _run_stages(ctx, current, from_stage)
    ctx.tracer.finish(output_video=getattr(final, "path", None))
    typer.echo(f"\nfinal: {getattr(final, 'path', None)}\ntrace: {ctx.tracer.path}")


@app.command("run-all")
def run_all(
    briefs: Annotated[list[Path], typer.Argument(help="Brief files or folders of briefs")],
    dry_run: DryRun = False,
    parallel: Annotated[int, typer.Option(help="Briefs to run at once")] = 8,
) -> None:
    """Run several briefs end to end at the same time (each in its own process)."""
    files = sorted({f for b in briefs for f in ([b] if b.is_file() else b.glob("*.md"))})
    if not files:
        raise typer.BadParameter("no brief files found")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    jobs: dict[Path, tuple[subprocess.Popen, Path, float]] = {}
    queue, results = list(files), {}
    while queue or jobs:
        while queue and len(jobs) < parallel:
            f = queue.pop(0)
            run_dir = Path("outputs") / f.stem / stamp
            run_dir.mkdir(parents=True, exist_ok=True)
            log = (run_dir / "run.log").open("w")
            cmd = [sys.executable, "-m", "no_slop_superwrapped", "run", str(f), "--run-dir", str(run_dir)]
            if dry_run:
                cmd.append("--dry-run")
            jobs[f] = (subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT), run_dir, time.time())
            typer.echo(f"▶ {f.stem} → {run_dir}")
        for f, (proc, run_dir, t0) in list(jobs.items()):
            if proc.poll() is not None:
                results[f] = (proc.returncode, run_dir, time.time() - t0)
                del jobs[f]
                typer.echo(f"{'✓' if proc.returncode == 0 else '✗'} {f.stem} ({time.time() - t0:.0f}s)")
        time.sleep(2)
    typer.echo("\nbrief | status | time | final video")
    for f, (code, run_dir, secs) in results.items():
        video = run_dir / "final.mp4"
        typer.echo(f"{f.stem} | {'ok' if code == 0 else f'failed (see {run_dir}/run.log)'} | "
                   f"{secs:.0f}s | {video if video.exists() else '-'}")
    if any(code for code, _, _ in results.values()):
        raise typer.Exit(1)


def _single(stage: str, input_json: Path, dry_run: bool, seed: int | None, run_dir: Path | None) -> None:
    _, in_model, out_name = ARTIFACTS[stage]
    data = in_model.model_validate_json(input_json.read_text())
    slug = _slug_of(data)
    ctx = RunContext.create(slug, str(input_json), run_dir=run_dir, dry_run=dry_run, seed=seed)
    out = getattr(stages, stage).run(data, ctx)
    _save(ctx, out_name, out)
    ctx.tracer.set(seed=ctx.seed, dry_run=dry_run)
    typer.echo(f"✓ {stage} → {ctx.artifact(out_name)}")


def _slug_of(data: BaseModel) -> str:
    if isinstance(data, EnhancedBrief):
        return data.brief.slug
    if isinstance(data, StoryboardSet):
        return data.enhanced.brief.slug
    return "adhoc"


@app.command()
def enhance(brief: Path, dry_run: DryRun = False, run_dir: RunDir = None) -> None:
    """Brief (.md) → EnhancedBrief."""
    b = stages.enhance.load_brief(brief)
    ctx = RunContext.create(b.slug, str(brief), run_dir=run_dir, dry_run=dry_run)
    out = stages.enhance.run(b, ctx)
    _save(ctx, "01-enhanced.json", out)
    typer.echo(f"✓ enhance → {ctx.artifact('01-enhanced.json')}")


@app.command()
def ideate(enhanced_json: Path, dry_run: DryRun = False, seed: Seed = None, run_dir: RunDir = None) -> None:
    """EnhancedBrief JSON → StoryboardSet."""
    _single("ideate", enhanced_json, dry_run, seed, run_dir)


@app.command()
def generate(storyboards_json: Path, dry_run: DryRun = False, run_dir: RunDir = None) -> None:
    """StoryboardSet JSON → ClipSet (renders the top-ranked storyboard)."""
    _single("generate", storyboards_json, dry_run, None, run_dir)


@app.command()
def assemble(clips_json: Path, dry_run: DryRun = False, run_dir: RunDir = None) -> None:
    """ClipSet JSON → final.mp4."""
    _single("assemble", clips_json, dry_run, None, run_dir)


def main() -> None:
    app()
