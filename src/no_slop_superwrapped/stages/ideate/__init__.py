"""EnhancedBrief → StoryboardSet.

    sample territories → distill → diverge (N concepts) → judge (keep top K)
        → for each kept concept, in parallel: develop → [critique → revise] ⟲

The critique loop stops when a storyboard passes (score ≥ PASS_SCORE and no automated
findings) or after MAX_REVISIONS (default 1); the best-scoring version is kept, not the last one.
Final storyboards are ranked by critique score; generate renders the first.
"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

from ...context import RunContext
from ...contracts import Concept, EnhancedBrief, Shot, Storyboard, StoryboardSet
from ...goodness import GoodnessStore, load_store
from . import steps, territories
from .models import Strategy

N_CONCEPTS = int(os.environ.get("NOSLOP_N_CONCEPTS", 6))
KEEP = int(os.environ.get("NOSLOP_KEEP", 2))
MAX_REVISIONS = int(os.environ.get("NOSLOP_MAX_REVISIONS", 1))
PASS_SCORE = 8.0


def run(enhanced: EnhancedBrief, ctx: RunContext) -> StoryboardSet:
    with ctx.tracer.step("ideate.sample_territories", inputs={"seed": ctx.seed}) as step:
        terrs = territories.sample(ctx.rng, N_CONCEPTS)
        step.outputs = {"territories": [t.model_dump() for t in terrs]}

    if ctx.dry_run:
        return _dummy(enhanced, terrs, load_store(), ctx)

    # the "what's good" skill and distill don't depend on each other: run them together
    with ThreadPoolExecutor(max_workers=2) as pool:
        store_f = pool.submit(load_store, enhanced, ctx)
        strategy_f = pool.submit(steps.distill, enhanced, ctx)
        store, strategy = store_f.result(), strategy_f.result()
    concepts = steps.diverge(strategy, terrs, store, ctx)
    ranked = steps.judge(concepts, strategy, store, ctx)
    kept = ranked[:KEEP]

    with ThreadPoolExecutor(max_workers=len(kept)) as pool:
        futures = [pool.submit(_develop_and_refine, c, s, strategy, enhanced, store, ctx)
                   for c, s, _ in kept]
        boards, errors = [], []
        for f in futures:
            try:
                boards.append(f.result())
            except Exception as e:  # one failed concept shouldn't sink the run
                errors.append(f"{type(e).__name__}: {e}")
    if not boards:
        raise RuntimeError(f"ideate: every storyboard failed: {errors}")

    boards.sort(key=lambda b: (b.scores.get("critique", 0), b.scores.get("judge", 0)), reverse=True)
    return StoryboardSet(enhanced=enhanced, storyboards=boards,
                         rejected=[c for c, _, _ in ranked[KEEP:]])


def _develop_and_refine(concept: Concept, judge_score: float, strategy: Strategy,
                        enhanced: EnhancedBrief, store: GoodnessStore,
                        ctx: RunContext) -> Storyboard:
    board = steps.develop(concept, strategy, enhanced, ctx)
    asset_ids = {a.id for a in enhanced.assets}
    best: tuple[float, Storyboard, list[str]] | None = None
    for round_ in range(MAX_REVISIONS + 1):
        crit, findings, score = steps.critique(board, strategy, store, ctx, round_, asset_ids)
        notes = [f"[{i.shot_id or 'film'}] {i.problem}" for i in crit.issues] + findings
        if best is None or score > best[0]:
            best = (score, board, notes)
        if (score >= PASS_SCORE and not findings) or round_ == MAX_REVISIONS:
            break
        board = steps.revise(board, crit, findings, ctx, round_ + 1, asset_ids)
    score, board, notes = best
    return board.model_copy(update={
        "scores": {"judge": judge_score, "critique": score},
        "critique_notes": notes,
    })


def _dummy(enhanced: EnhancedBrief, terrs, store: GoodnessStore, ctx: RunContext) -> StoryboardSet:
    with ctx.tracer.step("ideate.dummy", inputs={"rules": [r.id for r in store.principles()]}) as step:
        concepts = [
            Concept(id=f"c{i + 1}", title=f"{enhanced.brief.name}: {t.format}, {t.tone}",
                    logline=f"Placeholder {t.structure} concept", territory=t,
                    hook="Placeholder hook", rationale="dry-run")
            for i, t in enumerate(terrs)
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
