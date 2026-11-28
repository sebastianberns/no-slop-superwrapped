# Agent Instructions

Guidance for coding agents working in this repository.

## Requirements

- Python 3.12
- `uv` project manager

Install uv (https://docs.astral.sh/uv/getting-started/installation/).

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Github

This repo is a fork. Only work on this repo, not the upstream repo.

- Open pull requests against this fork’s main, not the upstream.

## Pipeline

One CLI, one stage per module, typed contracts between stages:

```
Brief ──enhance──▶ EnhancedBrief ──ideate──▶ StoryboardSet ──generate──▶ ClipSet ──assemble──▶ final.mp4
```

- `src/no_slop_superwrapped/contracts.py` is the shared interface. Change it deliberately and tell the team.
- Every stage is `run(input_model, ctx) -> output_model` and writes `outputs/<brief>/<run-id>/NN-<stage>.json`.
- Every Claude/fal call goes through `llm.py` / `fal.py` / `assets.py`, so it is logged to `traces.json` automatically.
- Use `--dry-run` for dummy output with no API calls.

```sh
uv run no-slop-superwrapped run briefs/02-nike.md --dry-run            # end to end
uv run no-slop-superwrapped ideate <run-dir>/01-enhanced.json --dry-run # one stage
uv run no-slop-superwrapped run briefs/02-nike.md --from generate --run-dir <run-dir>  # resume
uv run pytest
```

Env (`.env`, loaded automatically): `FAL_KEY` (all models, Claude included, go through fal by default). Optional: `NOSLOP_FAL_LLM_MODEL` (default `anthropic/claude-opus-5.5`), or `NOSLOP_LLM_PROVIDER=anthropic` + `ANTHROPIC_API_KEY` to call Anthropic directly.
