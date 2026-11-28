"""The ideation steps. Each opens a trace step and makes one Claude call."""

from __future__ import annotations

import json

from pydantic import BaseModel

from ... import llm
from ...context import RunContext
from ...contracts import Concept, EnhancedBrief, Storyboard, Territory
from ...goodness import GoodnessStore, Principle
from . import checks, prompts
from .models import (
    ConceptBatch,
    ConceptJudgement,
    Critique,
    JudgeBatch,
    Strategy,
    StoryboardDraft,
)


def _j(obj) -> str:
    if isinstance(obj, BaseModel):
        return obj.model_dump_json(indent=2)
    if isinstance(obj, list):
        return json.dumps([o.model_dump() if isinstance(o, BaseModel) else o for o in obj], indent=2)
    return json.dumps(obj, indent=2)


def _rules(store: GoodnessStore, applies_to: set[str]) -> list[Principle]:
    return [p for p in store.principles() if applies_to & set(p.applies_to)]


def weighted(scores: list, rules: list[Principle]) -> float:
    """Weighted mean of rule scores on 0-10; unknown rule ids get weight 1."""
    w = {r.id: r.weight for r in rules}
    total = sum(w.get(s.rule_id, 1.0) for s in scores)
    return sum(s.score * w.get(s.rule_id, 1.0) for s in scores) / total if total else 0.0


# --------------------------------------------------------------------------- steps


def distill(enhanced: EnhancedBrief, ctx: RunContext) -> Strategy:
    with ctx.tracer.step("ideate.distill") as step:
        prompt = prompts.DISTILL.format(enhanced=_j(enhanced.model_dump(exclude={"brief": {"raw"}})))
        step.prompt = prompt
        strategy = llm.structured(prompt, Strategy, system=prompts.SYSTEM, effort="high")
        step.outputs = strategy.model_dump()
        return strategy


def diverge(strategy: Strategy, territories: list[Territory], store: GoodnessStore,
            ctx: RunContext) -> list[Concept]:
    with ctx.tracer.step("ideate.diverge", inputs={"n": len(territories)}) as step:
        cases = store.case_studies(strategy.proposition, k=5)
        prompt = prompts.DIVERGE.format(
            n=len(territories),
            strategy=_j(strategy),
            territories=_j([{"index": i, **t.model_dump()} for i, t in enumerate(territories)]),
            principles=_j(_rules(store, {"concept"})),
            case_studies=_j(cases) if cases else "None available yet.",
        )
        step.prompt = prompt
        batch = llm.structured(prompt, ConceptBatch, system=prompts.SYSTEM, effort="high",
                               max_tokens=32000)
        concepts = []
        for i, d in enumerate(batch.concepts):
            t = territories[d.territory_index] if 0 <= d.territory_index < len(territories) else territories[i % len(territories)]
            concepts.append(Concept(
                id=f"c{i + 1}", title=d.title, logline=d.logline, territory=t, hook=d.hook,
                rationale=f"{d.rationale}\nPayoff: {d.payoff}\nProduct role: {d.product_role}"
                          f"\nRisks: {'; '.join(d.risks)}",
            ))
        step.outputs = {"concepts": [c.model_dump() for c in concepts]}
        return concepts


def judge(concepts: list[Concept], strategy: Strategy, store: GoodnessStore,
          ctx: RunContext) -> list[tuple[Concept, float, ConceptJudgement | None]]:
    """Returns concepts ranked best first with their combined score (0-10)."""
    rules = _rules(store, {"concept"})
    with ctx.tracer.step("ideate.judge") as step:
        prompt = prompts.JUDGE.format(strategy=_j(strategy), principles=_j(rules),
                                      concepts=_j(concepts))
        step.prompt = prompt
        batch = llm.structured(prompt, JudgeBatch, system=prompts.SYSTEM, effort="medium")
        by_id = {j.concept_id: j for j in batch.judgements}
        ranked = []
        for c in concepts:
            j = by_id.get(c.id)
            score = (0.6 * weighted(j.rule_scores, rules) + 0.2 * j.feasibility
                     + 0.2 * j.distinctiveness) if j else 0.0
            ranked.append((c, round(score, 2), j))
        ranked.sort(key=lambda r: r[1], reverse=True)
        step.outputs = {"ranking": [{"id": c.id, "title": c.title, "score": s,
                                     "verdict": j.verdict if j else None} for c, s, j in ranked]}
        return ranked


def develop(concept: Concept, strategy: Strategy, enhanced: EnhancedBrief,
            ctx: RunContext) -> Storyboard:
    with ctx.tracer.step("ideate.develop", inputs={"concept": concept.id}) as step:
        brand = {
            "brand_kit": enhanced.brand_kit.model_dump(),
            "products": [p.model_dump() for p in enhanced.products],
            "assets": [{"id": a.id, "kind": a.kind, "description": a.description}
                       for a in enhanced.assets],
        }
        prompt = prompts.DEVELOP.format(aspect=strategy.aspect_ratio, concept=_j(concept),
                                        strategy=_j(strategy), brand=_j(brand))
        step.prompt = prompt
        draft = llm.structured(prompt, StoryboardDraft, system=prompts.SYSTEM, effort="high",
                               max_tokens=32000)
        board = _to_board(concept, draft)
        step.outputs = board.model_dump()
        return board


def critique(board: Storyboard, strategy: Strategy, store: GoodnessStore,
             ctx: RunContext, round_: int,
             asset_ids: set[str] = frozenset()) -> tuple[Critique, list[str], float]:
    rules = _rules(store, {"storyboard", "overlay_text"})
    with ctx.tracer.step("ideate.critique",
                         inputs={"concept": board.concept.id, "round": round_}) as step:
        findings = checks.check(board, set(asset_ids))
        prompt = prompts.CRITIQUE.format(
            strategy=_j(strategy), principles=_j(rules),
            findings="\n".join(findings) or "None.", storyboard=_j(board),
        )
        step.prompt = prompt
        crit = llm.structured(prompt, Critique, system=prompts.SYSTEM, effort="medium")
        score = round(0.5 * crit.overall + 0.5 * weighted(crit.rule_scores, rules), 2)
        step.outputs = {"score": score, "automated_findings": findings,
                        "fired_rules": sorted({i.rule_id for i in crit.issues if i.rule_id}),
                        "critique": crit.model_dump()}
        return crit, findings, score


def revise(board: Storyboard, crit: Critique, findings: list[str], ctx: RunContext,
           round_: int, asset_ids: set[str] = frozenset()) -> Storyboard:
    with ctx.tracer.step("ideate.revise",
                         inputs={"concept": board.concept.id, "round": round_}) as step:
        issues = [f"- [{i.shot_id or 'film'}] {i.problem} → {i.fix}" for i in crit.issues]
        issues += [f"- {f}" for f in findings]
        prompt = prompts.REVISE.format(
            strongest=crit.strongest_moment, issues="\n".join(issues),
            storyboard=_j(board.model_dump(exclude={"concept", "scores", "critique_notes"})),
            concept=_j(board.concept),
            asset_ids=sorted(asset_ids) or "none (leave reference_asset_ids empty)",
        )
        step.prompt = prompt
        draft = llm.structured(prompt, StoryboardDraft, system=prompts.SYSTEM, effort="high",
                               max_tokens=32000)
        revised = _to_board(board.concept, draft)
        step.outputs = revised.model_dump()
        return revised


def _to_board(concept: Concept, draft: StoryboardDraft) -> Storyboard:
    shots = [s.model_copy(update={"id": f"{concept.id}-s{i + 1}"}) for i, s in enumerate(draft.shots)]
    return Storyboard(concept=concept, aspect_ratio=draft.aspect_ratio,
                      music_brief=draft.music_brief, shots=shots)
