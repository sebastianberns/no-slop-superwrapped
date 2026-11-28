"""Ideation driven by the whats-good skill: real sampler + score.py, fake LLM."""

import json
from pathlib import Path

import pytest

from no_slop_superwrapped import llm, whatsgood
from no_slop_superwrapped.context import RunContext
from no_slop_superwrapped.contracts import Asset, Shot
from no_slop_superwrapped.stages import ideate
from no_slop_superwrapped.stages.enhance import load_brief
from no_slop_superwrapped.stages.ideate import checks
from no_slop_superwrapped.stages.ideate.models import StoryboardDraft, WGConceptBatch

ROOT = Path(__file__).resolve().parents[1]
CONCEPT_CRITERIA = [c["id"] for c in whatsgood.rubric()["stages"]["concept"]["criteria"]]


def _shots(durations, overlay=None, refs=()):
    return [Shot(id=f"s{i + 1}", duration_s=d, purpose="hook" if i == 0 else "build",
                 keyframe_prompt="matte product on concrete, hard light",
                 motion_prompt="slow push-in", overlay_text=overlay if i == 1 else None,
                 reference_asset_ids=list(refs))
            for i, d in enumerate(durations)]


class FakeLLM:
    """Concept scores: c2 > c4 > others; c4 hard-fails. First storyboard draft is broken."""

    def __init__(self):
        self.calls = []

    def __call__(self, prompt, schema, **kw):
        self.calls.append(schema.__name__)
        if schema is WGConceptBatch:
            picks = json.loads(prompt.split("<sampled_constraints>")[1].split("</sampled_constraints>")[0])
            return WGConceptBatch(concepts=[{
                "concept_id": f"c{i + 1}", "constraints": {k: p[k] for k in ("style", "emotion", "narrative_shape")},
                "idea": f"idea {i + 1}", "logline": "l", "brand_device": "d",
                "beats": [{"t": "0-2s", "visual": "v", "camera": "c", "sound": "s", "type": "none",
                           "needs_product_ref": True}],
                "sound_plan": "s", "end_frame": "e", "risks": []} for i, p in enumerate(picks)])
        if schema is whatsgood.CritiqueBatch:
            out = []
            for i in range(1, 6):
                score = {2: 5, 4: 5}.get(i, 3)
                out.append(whatsgood.Critique(
                    item_id=f"c{i}", top_fix=f"fix c{i}",
                    hard_fails=["generic_montage_with_no_rule"] if i == 4 else [],
                    scores=[whatsgood.CriterionScore(criterion=c, score=score, evidence="e")
                            for c in CONCEPT_CRITERIA]))
            return whatsgood.CritiqueBatch(critiques=out)
        if schema is StoryboardDraft:
            if "Revise this storyboard" in prompt:
                return StoryboardDraft(music_brief="m", shots=_shots([2.5, 5, 5, 5], refs=["logo"]))
            return StoryboardDraft(music_brief="m", shots=_shots([3, 4, 4], overlay="Elevate it",
                                                                 refs=["made-up"]))
        raise AssertionError(schema)


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    monkeypatch.setattr(whatsgood, "STYLE_LOG", tmp_path / "style_log.json")
    return RunContext.create("01-ep-133", "briefs/01-ep-133.md", run_dir=tmp_path / "run", seed=3)


@pytest.fixture
def enhanced(tmp_path):
    from no_slop_superwrapped.stages import enhance
    dry = RunContext.create("x", "x", run_dir=tmp_path / "dry", dry_run=True)
    e = enhance.run(load_brief(ROOT / "briefs/01-ep-133.md"), dry)
    return e.model_copy(update={"assets": [Asset(id="logo", kind="logo", uri="https://x/l.png")]})


def test_whats_good_flow(monkeypatch, ctx, enhanced):
    fake = FakeLLM()
    monkeypatch.setattr(llm, "structured", fake)
    out = ideate.run(enhanced, ctx)

    # c2 is best; c4 scores as high but hard-fails → rejected verdict ranks below every pass/revise
    assert out.storyboards[0].concept.id == "c2"
    assert out.storyboards[0].concept.critique["verdict"] == "pass"
    assert all(b.concept.id != "c4" for b in out.storyboards)
    assert len(out.storyboards) == 2 and len(out.rejected) == 3
    for b in out.storyboards:
        assert b.aspect_ratio == "16:9"
        assert checks.check(b, {"logo"}) == []  # the clean revision was kept
        assert b.scores["concept"] > 0
    # sampler ran for real and logged constraints for this brief
    log = json.loads(whatsgood.STYLE_LOG.read_text())
    assert len(log["01-ep-133"]) == 5
    trace = json.loads((ctx.run_dir / "traces.json").read_text())
    names = [s["name"] for s in trace["steps"]]
    for n in ["ideate.sample_constraints", "ideate.concepts", "ideate.critique_concepts",
              "ideate.develop", "ideate.revise"]:
        assert n in names
    tools = {c["tool"] for s in trace["steps"] for c in s["tool_calls"]}
    assert {"whats-good:sample_constraints.py", "whats-good:score.py"} <= tools


def test_selection_requires_two_differences():
    from no_slop_superwrapped.contracts import Concept, Territory
    from no_slop_superwrapped.stages.ideate.steps import select
    mk = lambda i, st, em, sh: Concept(id=i, title=i, logline="", hook="", rationale="",
                                       territory=Territory(format=st, tone=em, structure=sh),
                                       detail={"constraints": {"style": st, "emotion": em,
                                                               "narrative_shape": sh}})
    ranked = [mk("a", "clay", "joy", "loop"), mk("b", "clay", "joy", "reveal"),
              mk("c", "riso", "awe", "loop")]
    assert [c.id for c in select(ranked, 2)] == ["a", "c"]


def test_score_uses_skill_rubric():
    cr = whatsgood.Critique(item_id="c1", top_fix="f", scores=[
        whatsgood.CriterionScore(criterion=c, score=5, evidence="e") for c in CONCEPT_CRITERIA])
    r = whatsgood.score("concept", cr)
    assert r["weighted_total"] == 100 and r["verdict"] == "pass"


def test_checks_catch_common_problems():
    from no_slop_superwrapped.contracts import Concept, Storyboard, Territory
    c = Concept(id="c1", title="t", logline="l", hook="h", rationale="r",
                territory=Territory(format="f", tone="t", structure="s"))
    board = Storyboard(concept=c, shots=[
        Shot(id="s1", duration_s=2.5, purpose="build", keyframe_prompt="same as before",
             motion_prompt="m", overlay_text="a seamless experience for every single person here"),
        Shot(id="s2", duration_s=8, purpose="payoff", keyframe_prompt="k", motion_prompt="m"),
    ])
    text = "\n".join(checks.check(board))
    for tag in ["[duration] total", "[structure]", "[hook-first]", "[reading-time]",
                "[no-stock-phrasing]", "standalone", "s2 is 8"]:
        assert tag in text, tag


def test_checks_catch_pipeline_infeasible_shots():
    from no_slop_superwrapped.contracts import Concept, Storyboard, Territory
    c = Concept(id="c1", title="t", logline="l", hook="h", rationale="r",
                territory=Territory(format="f", tone="t", structure="s"))
    mk = lambda i, **kw: Shot(**{"id": f"s{i}", "duration_s": 4, "keyframe_prompt": "k",
                                 "purpose": "hook" if i == 1 else "build",
                                 "motion_prompt": "m", **kw})
    board = Storyboard(concept=c, shots=[
        mk(1, render="image_kenburns", reference_asset_ids=["made-up"]),
        mk(2, render="image_kenburns", overlay_text="14.0s: hi"),
        mk(3, motion_prompt="composite the real product in After Effects"),
        mk(4),
    ])
    text = "\n".join(checks.check(board, {"logo"}))
    for tag in ["near-static", "unknown assets", "timecodes", "composite"]:
        assert tag in text, tag
