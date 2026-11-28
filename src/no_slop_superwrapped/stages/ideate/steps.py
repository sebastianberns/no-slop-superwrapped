"""Ideation steps, driven by the whats-good skill. Each opens a trace step."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from pydantic import BaseModel

from ... import llm, whatsgood
from ...context import RunContext
from ...contracts import Concept, EnhancedBrief, Storyboard, Territory
from . import checks, prompts
from .models import StoryboardDraft, WGConcept


def _j(obj) -> str:
    if isinstance(obj, BaseModel):
        return obj.model_dump_json(indent=2)
    if isinstance(obj, list):
        return json.dumps([o.model_dump() if isinstance(o, BaseModel) else o for o in obj], indent=2)
    return json.dumps(obj, indent=2, default=str)


def _assets(enhanced: EnhancedBrief) -> list[dict[str, Any]]:
    return [{"id": a.id, "kind": a.kind, "owner": a.owner, "description": a.description,
             "has_reference_image": bool(a.local_path or a.fal_url)} for a in enhanced.assets]


def sample(enhanced: EnhancedBrief, n: int, ctx: RunContext) -> list[dict[str, Any]]:
    with ctx.tracer.step("ideate.sample_constraints",
                         inputs={"brief_id": enhanced.brief.slug, "n": n, "seed": ctx.seed}) as step:
        picks = whatsgood.sample_constraints(enhanced.brief.slug, n, ctx.seed)
        step.outputs = {"constraints": picks}
        return picks


def concepts(enhanced: EnhancedBrief, picks: list[dict[str, Any]], ctx: RunContext) -> list[Concept]:
    """One LLM call per sampled constraint set, all in parallel. The sampler already
    guarantees the sets differ, so the calls don't need to see each other."""
    shared = {
        "pipeline": prompts.PIPELINE_CONSTRAINTS,
        "enhanced": _j(enhanced.model_dump(exclude={"brief": {"raw"}, "assets": True})),
        "assets": _j(_assets(enhanced)),
    }

    def one(i: int, pick: dict[str, Any]) -> Concept | None:
        cid = f"c{i + 1}"
        with ctx.tracer.step("ideate.concept", inputs={"concept_id": cid, "constraints": pick}) as step:
            prompt = prompts.CONCEPT.format(concept_id=cid, constraints=_j(pick), **shared)
            step.prompt = prompt
            c = llm.structured(prompt, WGConcept, system=whatsgood.system_prompt(),
                               effort="high", max_tokens=16000)
            concept = _to_concept(c.model_copy(update={"concept_id": cid}), pick)
            step.outputs = concept.detail
            return concept

    with ThreadPoolExecutor(max_workers=len(picks)) as pool:
        futures = [pool.submit(one, i, p) for i, p in enumerate(picks)]
    out = []
    for f in futures:
        try:
            out.append(f.result())
        except Exception:  # traced on its step; the other concepts carry on
            pass
    if not out:
        raise RuntimeError("ideate: every concept call failed (see trace)")
    return out


def _to_concept(c: WGConcept, pick: dict[str, Any] | None) -> Concept:
    desc = (pick or {}).get("style_desc", "")
    return Concept(
        id=c.concept_id, title=c.idea, logline=c.logline,
        territory=Territory(format=f"{c.constraints.style}: {desc}".rstrip(": "),
                            tone=c.constraints.emotion, structure=c.constraints.narrative_shape),
        hook=c.beats[0].visual if c.beats else "",
        rationale=f"Brand device: {c.brand_device}",
        detail=c.model_dump(),
    )


def critique_concepts(found: list[Concept], ctx: RunContext) -> list[Concept]:
    """whats-good concept critique + score.py; returns concepts best first."""
    with ctx.tracer.step("ideate.critique_concepts", inputs={"ids": [c.id for c in found]}) as step:
        material = _j([c.detail for c in found])
        step.prompt = whatsgood.critique_prompt("concept", material)
        batch = whatsgood.critique("concept", material)
        by_id = {cr.item_id: whatsgood.score("concept", cr) for cr in batch.critiques}
        missing = {"weighted_total": 0.0, "verdict": "reject", "top_fix": "",
                   "warnings": ["critic returned no critique for this concept"]}
        scored = [c.model_copy(update={"critique": by_id.get(c.id, missing)}) for c in found]
        ranked_results = whatsgood.rank([c.critique for c in scored])
        order = {id(r): i for i, r in enumerate(ranked_results)}
        scored.sort(key=lambda c: order[id(c.critique)])
        step.outputs = {"ranking": [{"id": c.id, "idea": c.title,
                                     "weighted_total": c.critique["weighted_total"],
                                     "verdict": c.critique["verdict"],
                                     "top_fix": c.critique.get("top_fix")} for c in scored]}
        return scored


def select(ranked: list[Concept], keep: int) -> list[Concept]:
    """whats-good rule: keep the top `keep` that differ in at least two of style, emotion, shape."""
    fields = lambda c: (c.detail["constraints"]["style"], c.detail["constraints"]["emotion"],
                        c.detail["constraints"]["narrative_shape"])
    chosen: list[Concept] = []
    for c in ranked:
        if all(sum(a != b for a, b in zip(fields(c), fields(k))) >= 2 for k in chosen):
            chosen.append(c)
        if len(chosen) == keep:
            break
    return chosen


def develop(concept: Concept, enhanced: EnhancedBrief, ctx: RunContext) -> Storyboard:
    with ctx.tracer.step("ideate.develop", inputs={"concept": concept.id}) as step:
        brand = {"brand_kit": enhanced.brand_kit.model_dump(),
                 "product_truth": enhanced.product_truth,
                 "products": [p.model_dump() for p in enhanced.products],
                 "assets": _assets(enhanced)}
        prompt = prompts.DEVELOP.format(pipeline=prompts.PIPELINE_CONSTRAINTS,
                                        concept=_j(concept.detail),
                                        top_fix=concept.critique.get("top_fix") or "none",
                                        brand=_j(brand))
        step.prompt = prompt
        draft = llm.structured(prompt, StoryboardDraft, system=whatsgood.system_prompt(),
                               effort="high", max_tokens=32000)
        board = _to_board(concept, draft)
        step.outputs = board.model_dump(exclude={"concept"})
        return board


def revise(board: Storyboard, problems: list[str], asset_ids: set[str], ctx: RunContext) -> Storyboard:
    with ctx.tracer.step("ideate.revise", inputs={"concept": board.concept.id,
                                                  "problems": problems}) as step:
        prompt = prompts.REVISE.format(
            pipeline=prompts.PIPELINE_CONSTRAINTS, problems="\n".join(f"- {p}" for p in problems),
            storyboard=_j(board.model_dump(exclude={"concept", "scores", "critique_notes"})),
            concept=_j(board.concept.detail),
            asset_ids=sorted(asset_ids) or "none (leave reference_asset_ids empty)",
        )
        step.prompt = prompt
        draft = llm.structured(prompt, StoryboardDraft, system=whatsgood.system_prompt(),
                               effort="high", max_tokens=32000)
        revised = _to_board(board.concept, draft)
        step.outputs = {**revised.model_dump(exclude={"concept"}),
                        "remaining_findings": checks.check(revised, asset_ids)}
        return revised


def _to_board(concept: Concept, draft: StoryboardDraft) -> Storyboard:
    shots = [s.model_copy(update={"id": f"{concept.id}-s{i + 1}"}) for i, s in enumerate(draft.shots)]
    return Storyboard(concept=concept, aspect_ratio="16:9", music_brief=draft.music_brief,
                      shots=shots)
