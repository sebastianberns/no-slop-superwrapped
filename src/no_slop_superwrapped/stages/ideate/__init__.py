"""EnhancedBrief → StoryboardSet.

    distill → diverge (N concepts across sampled territories) → judge (keep top K)
            → develop (shot-level storyboards) → critique ⟲ (revise until score/rounds)

Dry-run produces placeholder storyboards from the sampled territories so downstream
stages have something to consume. Live steps are the next piece of work.
"""

from __future__ import annotations

from ...context import RunContext
from ...contracts import Concept, EnhancedBrief, Shot, Storyboard, StoryboardSet
from ...goodness import load_store
from . import territories

N_CONCEPTS = 6
KEEP = 2


def run(enhanced: EnhancedBrief, ctx: RunContext) -> StoryboardSet:
    store = load_store()
    with ctx.tracer.step("ideate.sample_territories", inputs={"seed": ctx.seed}) as step:
        terrs = territories.sample(ctx.rng, N_CONCEPTS)
        step.outputs = {"territories": [t.model_dump() for t in terrs]}

    if not ctx.dry_run:
        raise NotImplementedError("ideate: live mode not built yet; use --dry-run")

    with ctx.tracer.step("ideate.dummy", inputs={"rules": [r.id for r in store.principles()]}) as step:
        concepts = [
            Concept(
                id=f"c{i + 1}",
                title=f"{enhanced.brief.name}: {t.format}, {t.tone}",
                logline=f"Placeholder {t.structure} concept",
                territory=t,
                hook="Placeholder hook",
                rationale="dry-run",
            )
            for i, t in enumerate(terrs)
        ]
        boards = [_dummy_board(c) for c in concepts[:KEEP]]
        out = StoryboardSet(enhanced=enhanced, storyboards=boards, rejected=concepts[KEEP:])
        step.outputs = {"chosen": boards[0].concept.title, "n_storyboards": len(boards)}
        return out


def _dummy_board(concept: Concept) -> Storyboard:
    purposes = ["hook", "build", "product", "payoff", "endcard"]
    durations = [3.0, 4.0, 4.0, 4.0, 3.0]
    return Storyboard(
        concept=concept,
        shots=[
            Shot(
                id=f"{concept.id}-s{i + 1}",
                duration_s=d,
                purpose=p,
                keyframe_prompt=f"[{p}] placeholder keyframe",
                motion_prompt=f"[{p}] placeholder motion",
            )
            for i, (p, d) in enumerate(zip(purposes, durations))
        ],
    )
