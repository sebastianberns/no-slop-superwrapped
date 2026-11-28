# No Slop Allowed

**36 Labs × fal**
Ramen Space, Saturday 28 November 2026

## Our system

A Python CLI that turns a brief into a finished 15-20 second video in four stages. Each
stage reads the previous stage's JSON and writes its own, and every model call is logged to
`traces.json`.

```
briefs/x.md
   │
   ▼  enhance    LOCAL · Claude Code + brand-extract skill (Sebastian) → outputs/<slug>/brandkit/
   │             + fal understanding call → product truth, objective, audience, sounds
   │             → 01-enhanced.json
   ▼  ideate     fal · Claude Opus 5.5 + whats-good skill (Sam)
   │             sample_constraints.py → concepts → concept gate (score.py) → storyboards
   │             → 02-storyboards.json
   ▼  generate   fal · keyframes (FLUX 3 / Klein + brand refs) → keyframe gate → Kling 4.0 Flash
   │             → 03-clips.json, keyframes/, clips/
   ▼  assemble   real track (iTunes preview, beat/drop analysis) → beat-cut ffmpeg trim + concat (1080p) + mix → final gate (fal vision)
                 → final.mp4, 04-final.json        (+ traces.json throughout)
```

| Stage | Module | Who | What it does |
|---|---|---|---|
| enhance | `stages/enhance.py`, `brandkit.py` | Sebastian (brand-extract skill) | Measures the brand from its live site into a validated kit (tokens, `BRAND.md`, logos, imagery). A fal call then adds product truth, objective, audience and brand sounds. |
| ideate | `stages/ideate/` | ideation engine + Sam (whats-good skill) | Samples creative constraints, writes concepts, critiques and ranks them, then develops the best into shot-by-shot storyboards with automated checks. |
| generate | `stages/generate.py` | open | Makes keyframes for both storyboards in parallel. Shots that show the product or logo are conditioned on the real reference images (FLUX 3 Klein edit). The whats-good keyframe gate picks one storyboard, and each of its shots becomes a clip by image-to-video (or a slow zoom for a near-static shot). |
| assemble | `stages/assemble.py` | open | Scores the film with a real track: the LLM names 5 songs, `sound.py` fetches 30s iTunes previews and picks the best section. Each clip is trimmed to a beat-snapped length with the payoff cut on the drop, then cut together at 1920×1080, mixed (silence before the drop, −14 LUFS) and run through the whats-good final gate. See `docs/sound.md`. Still to do: foley/SFX, overlay text, end frame, composited UI (`Shot.finishing`). |

### Where things run, and why

- **Enhancement runs locally in headless Claude Code** (`claude -p`), because it needs real
  tools: fetching pages, searching, downloading images. It bills to your Claude Code login or
  `ANTHROPIC_API_KEY`. It may only use web fetch and search, `curl`, `mkdir`, `file`, `ls`,
  and file reads and writes.
- **Everything else runs on fal**, so it uses our fal credits:
  - Claude Opus 5.5 through `openrouter/router` (`openrouter/router/vision` when the model
    needs to see images)
  - images and video through fal models
- fal's LLM endpoint has no structured-output option. So `llm.py` puts the JSON schema in
  the prompt, validates the reply with Pydantic, and retries with the error.

### Skills

Skills live in `.claude/skills/<name>/` and are the source of truth for their part of the
pipeline. `skills.py` runs them in one of two ways:

- **Locally** (`skills.run_local`): headless Claude Code in the repo, with tools, returning
  JSON that matches a Pydantic schema. Used for enhancement.
- **On fal** (`skills.run`): `SKILL.md` plus the reference `.md` files become the system
  prompt. No tools are available, so anything the skill needs is passed in as data.

**brand-extract (Sebastian)** is the enhancement step (`brandkit.py`, default
`NOSLOP_ENHANCE_MODE=brandkit`):

1. It runs locally through `claude -p` and writes a measured kit to `outputs/<slug>/brandkit/`:
   `brand.json` (tokens plus an `assets` list of source URLs, registered in fal Assets by the
   skill's `register.py`) and `BRAND.md`. Media isn't downloaded, apart from inline-SVG logos. If
   a kit already there passes the skill's `validate.py`, it's reused and costs nothing.
2. The prompt adapts the skill to run without a person: write to the exact path, don't ask
   questions, don't delete files, use single shell commands only, keep running
   `validate.py` until it prints OK, then run `register.py`. The tool allowlist is `python3`, `agent-browser`,
   `curl`, `mkdir`, `cp`, `mv`, `ls`, `file`, `ffprobe`, plus file reads, writes and web fetch.
3. The pipeline validates the kit itself, then maps the measured values straight into
   `BrandKit`. Each kit asset becomes a reference asset (source URL, fal asset id, a local path
   for inline SVGs). When a shot needs one, generation downloads it once, converts it to PNG if
   it isn't one (SVG via ffmpeg's librsvg, WebP), uploads it to fal storage, and conditions the
   keyframe on it. Brand sites often block hotlinking, so the source URL isn't passed to the
   model directly.
4. One fal call then reads the brief, `BRAND.md` and `brand.json` to fill in what the kit
   doesn't state: product truth, products, objective, audience, brand sounds, dos and don'ts.
   `BRAND.md` itself is passed on to ideation as `brand_guide`.

The older modes are still there: `NOSLOP_ENHANCE_MODE=local` runs any enhancement skill
(`NOSLOP_ENHANCE_SKILL`) in Claude Code and saves to `<run>/assets/`, and `fal` runs it on fal
with no tools.

**whats-good (Sam)** supplies the pipeline's taste. Its scripts run locally as-is: `sample_constraints.py`
picks the creative constraints, and `score.py` turns rubric scores into a verdict. Its `SKILL.md` and craft library are
the system prompt for the concept, storyboard and critique calls (`whatsgood.py`). It
judges at three gates, using its `critic_rubric.json` and scoring each with `score.py`:

| Gate | Where | Material | Decides |
|---|---|---|---|
| `concept` | ideate | the concepts as text | which 2 concepts become storyboards (they must differ in at least 2 of style, emotion and story shape) |
| `keyframes` | generate | keyframes for both storyboards, shown to the model as images | which storyboard gets rendered as video |
| `final` | assemble | a contact sheet of the cut at 2 frames per second, plus the edit list | the verdict and top fix, recorded in `04-final.json` |

Sampled constraints are logged to `outputs/style_log.json`, so later runs avoid repeating
them.

### Setup

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh     # uv; Python 3.12 comes with it
uv sync
cp .env.example .env                                  # add FAL_KEY
claude                                                # log in once, used by local enhancement
```

| Variable | Needed for | Default |
|---|---|---|
| `FAL_KEY` | everything on fal | required |
| `NOSLOP_ENHANCE_MODE` | `brandkit` (brand-extract), `local` (any skill in Claude Code) or `fal` (no tools) | `brandkit` |
| `NOSLOP_ENHANCE_SKILL` | enhancement skill folder name | `brief-enhancement` |
| `NOSLOP_FAL_LLM_MODEL` | LLM on fal | `anthropic/claude-opus-5.5` |
| `NOSLOP_IMAGE_MODEL` / `NOSLOP_REF_IMAGE_MODEL` / `NOSLOP_VIDEO_MODEL` | fal models: keyframes / keyframes with brand references / video | `blackforestlabs/flux-3/text-to-image` / `blackforestlabs/flux-3/klein/edit-image` / `kling/v4/flash/image-to-video` |
| `NOSLOP_N_CONCEPTS`, `NOSLOP_KEEP`, `NOSLOP_KEYFRAME_CANDIDATES` | concepts sampled / storyboards developed / storyboards given keyframes | 5 / 2 / 2 |
| `NOSLOP_LLM_PROVIDER` | `anthropic` to call the Anthropic API directly (needs `ANTHROPIC_API_KEY`) | `fal` |
| `NOSLOP_LOCAL_MODEL`, `NOSLOP_LOCAL_TIMEOUT_S` | Claude Code model and timeout for local skills | Claude Code default, 900s |

### Running it

```sh
uv run no-slop-superwrapped run briefs/04-granola.md                  # end to end
uv run no-slop-superwrapped run-all briefs/hidden/                     # many briefs in parallel, summary table
uv run no-slop-superwrapped run briefs/04-granola.md --dry-run        # placeholders, no API calls
uv run no-slop-superwrapped enhance briefs/04-granola.md --run-dir outputs/04-granola/test
uv run no-slop-superwrapped ideate outputs/04-granola/test/01-enhanced.json --run-dir outputs/04-granola/test
uv run no-slop-superwrapped run briefs/04-granola.md --from generate --run-dir outputs/04-granola/test  # resume
uv run pytest
```

Each run writes to `outputs/<brief>/<run-id>/`:

- `00-brief.json` … `04-final.json`: each stage's output
- `assets/`: reference images from enhancement
- `keyframes/`
- `clips/`: not committed
- `final.mp4`
- `traces.json`: every step, with its prompts, model and tool calls, outputs, cost and timing

### Code map

```
src/no_slop_superwrapped/
├── cli.py          # typer CLI: run / enhance / ideate / generate / assemble
├── contracts.py    # Pydantic models passed between stages: the shared interface
├── trace.py        # traces.json writer; llm/fal/skill calls attach to the open step
├── llm.py          # structured LLM calls: fal (default) or Anthropic
├── fal.py          # fal-client wrapper (run / upload / download), traced
├── skills.py       # run a .claude/skills skill on fal, or locally via Claude Code
├── site.py         # plain-HTTP site fetch (used by enhance in fal mode)
├── assets.py       # fal Assets library client (not used by the pipeline yet)
├── whatsgood.py    # adapter for Sam's whats-good skill: sampler, rubric, score.py, critique
├── goodness/       # old base rubric (rules.yaml), no longer used by ideation
└── stages/         # enhance, ideate/, generate, assemble
```

See `prior-art/REGISTER.md` for what inspired us, and `AGENTS.md` for coding-agent rules.

---

# The challenge brief

## Why we are here

Generating a video from a prompt takes thirty seconds. Knowing what to make, how to compose it and whether it actually engages the viewer is the unsolved problem.

36 Labs works on creative judgment and reasoning, teaching models what captures human attention. fal gives you one API for frontier image, video and audio models. Today is about pushing past default AI output.

## The challenge

Build a system that takes a brief describing what to promote and produces a finished video worth watching.

What shape it takes is up to you. It can be a set of agent skills, a TypeScript or Python loop, a multi-agent workflow, a Remotion or Blender pipeline, or anything else that fits the problem. How you get from brief to final video is yours to figure out.

## Input and scope

Each input describes what is being promoted and the objective, without creative direction. What kind of piece you make and how your system gets there is up to you.

- **Passable input**: your system must accept a passed-in brief and run end to end without interactive Q&A
- **Hidden briefs**: 20 minutes before the submission deadline we will release hidden briefs. You run your system on them locally and include those outputs in your submission
- **Starter briefs**: sample briefs live in [`briefs/`](briefs/) so you can test while you build
- **Open format**: think across different video modalities and what frontier capabilities can actually do (images, AI-generated video, code-driven visuals and anything else)
- **Open stack**: any language, framework, skill setup or agent architecture is fair game

## What makes a strong harness

- **Reusable**: it should run multiple times and produce fresh, creative results rather than the same output with minor variations
- **Adaptable**: it should respond effectively to different inputs, including the hidden briefs used during judging
- **High quality**: each output should be polished, engaging and clearly tailored to the brief
- **Creatively diverse**: it should demonstrate range by producing visually distinct content across different briefs and runs
- **Reliable but flexible**: the process should work consistently while leaving room for varied and original results

## Repo layout

```text
.
├── README.md            # This brief
├── SUBMISSION.md        # Fill this in before the submission deadline
├── traces.example.json  # Example trace structure
├── briefs/              # Starter briefs
└── outputs/             # Put rendered videos and traces.json here
```

## What you submit

1. Fork this repository and add your fork on the Your team page of the [hackathon portal](https://hack.36labs.ai/team) straight away
2. Build everything today in your fork. Commit as often as you can and push to GitHub as you go: it helps judges see what you're working on
3. 20 minutes before the deadline, run your system on the hidden briefs we release without manually editing the outputs
4. Fill in [`SUBMISSION.md`](SUBMISSION.md) with your hidden-brief outputs and how your system works
5. Check your fork URL on the hackathon portal is up to date before the deadline

Every hidden-brief run must produce two artifacts:
1. **Video output**: the final rendered video chosen by your system
2. **`traces.json`**: a structured JSON log of how the video was made, covering steps, inputs and outputs, prompts and tool calls

See [`traces.example.json`](traces.example.json) for a minimal shape. Add any extra fields that show how your system works.

If a video file is too large for GitHub (>100 MB), keep `traces.json` in the repo and link the video in `SUBMISSION.md`.

## Finalist presentations

The top eight teams will be invited to present their work. Please prepare a two-minute presentation in advance so you are ready if your team is selected.

Schedule, judging criteria, prizes, team setup and fal credits are on the hackathon portal.
