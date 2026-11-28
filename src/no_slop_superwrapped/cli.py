"""CLI: run the whole pipeline, or any single stage from a JSON file.

    no-slop-superwrapped run briefs/02-nike.md --dry-run
    no-slop-superwrapped ideate outputs/02-nike/<run>/01-enhanced.json --dry-run
    no-slop-superwrapped run briefs/02-nike.md --from generate --run-dir outputs/02-nike/<run>
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Optional

import typer
from dotenv import load_dotenv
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
    for name in stages.ORDER[stages.ORDER.index(start):]:
        current = getattr(stages, name).run(current, ctx)
        _save(ctx, ARTIFACTS[name][2], current)
        typer.echo(f"✓ {name:<9} → {ctx.artifact(ARTIFACTS[name][2])}")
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
    load_dotenv()
    app()
