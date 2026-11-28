"""EnhancedBrief → StoryboardSet, driven by the whats-good skill (Sam).

    sample constraints (skill's sample_constraints.py, logged to outputs/style_log.json)
      → concepts (skill's concept schema + craft library, on fal)
      → concept critique (skill's rubric, "concept" stage) → score.py → rank
      → keep top KEEP that differ in ≥2 of style/emotion/shape
      → for each, in parallel: develop storyboard → automated checks → one revision if needed

Storyboards come out ranked by concept score. generate's keyframe critique (the skill's
"keyframes" stage) makes the final pick of which one to render.
"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

from ...context import RunContext
from ...contracts import Concept, EnhancedBrief, Shot, Storyboard, StoryboardSet, Territory
from . import checks, steps

N_CONCEPTS = int(os.environ.get("NOSLOP_N_CONCEPTS", 5))
KEEP = int(os.environ.get("NOSLOP_KEEP", 2))


def run(enhanced: EnhancedBrief, ctx: RunContext) -> StoryboardSet:
    if ctx.dry_run:
        return _dummy(enhanced, ctx)

    picks = steps.sample(enhanced, N_CONCEPTS, ctx)
    found = steps.concepts(enhanced, picks, ctx)
    ranked = steps.critique_concepts(found, ctx)
    kept = steps.select(ranked, KEEP)
    asset_ids = {a.id for a in enhanced.assets}

    with ThreadPoolExecutor(max_workers=len(kept)) as pool:
        futures = [pool.submit(_develop, c, enhanced, asset_ids, ctx) for c in kept]
        boards, errors = [], []
        for f in futures:
            try:
                boards.append(f.result())
            except Exception as e:  # one failed concept shouldn't sink the run
                errors.append(f"{type(e).__name__}: {e}")
    if not boards:
        raise RuntimeError(f"ideate: every storyboard failed: {errors}")
    kept_ids = {b.concept.id for b in boards}
    return StoryboardSet(enhanced=enhanced, storyboards=boards,
                         rejected=[c for c in ranked if c.id not in kept_ids])


def _develop(concept: Concept, enhanced: EnhancedBrief, asset_ids: set[str],
             ctx: RunContext) -> Storyboard:
    board = checks.autofix(steps.develop(concept, enhanced, ctx), asset_ids)
    findings = checks.check(board, asset_ids)
    if findings:  # only judgement problems are left after autofix
        revised = checks.autofix(steps.revise(board, findings, asset_ids, ctx), asset_ids)
        if len(checks.check(revised, asset_ids)) <= len(findings):
            board = revised
    if ctx.on_storyboard:
        ctx.on_storyboard(board, enhanced)
    return board.model_copy(update={
        "scores": {"concept": concept.critique.get("weighted_total", 0.0)},
        "critique_notes": [f"concept verdict: {concept.critique.get('verdict')}",
                           f"top fix: {concept.critique.get('top_fix')}",
                           *checks.check(board, asset_ids)],
    })


def _dummy(enhanced: EnhancedBrief, ctx: RunContext) -> StoryboardSet:
    with ctx.tracer.step("ideate.dummy") as step:
        concepts = [
            Concept(id=f"c{i + 1}", title=f"{enhanced.brief.name}: placeholder {i + 1}",
                    logline="Placeholder concept", hook="Placeholder hook", rationale="dry-run",
                    territory=Territory(format="placeholder", tone="placeholder",
                                        structure="placeholder"))
            for i in range(N_CONCEPTS)
        ]
        purposes = ["hook", "build", "product", "payoff", "endcard"]
        durations = [3.0, 4.0, 4.0, 4.0, 3.0]
        boards = [
            Storyboard(concept=c, shots=[
                Shot(id=f"{c.id}-s{i + 1}", duration_s=d, purpose=p,
                     keyframe_prompt=f"[{p}] placeholder keyframe",
                     motion_prompt=f"[{p}] placeholder motion")
                for i, (p, d) in enumerate(zip(purposes, durations))
            ])
            for c in concepts[:KEEP]
        ]
        step.outputs = {"chosen": boards[0].concept.title, "n_storyboards": len(boards)}
        return StoryboardSet(enhanced=enhanced, storyboards=boards, rejected=concepts[KEEP:])
