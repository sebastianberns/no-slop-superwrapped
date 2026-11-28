"""Ideation orchestration with a fake Claude: control flow, ranking, tracing."""

import json
from pathlib import Path

import pytest

from no_slop_superwrapped import llm
from no_slop_superwrapped.context import RunContext
from no_slop_superwrapped.contracts import Shot
from no_slop_superwrapped.stages import ideate
from no_slop_superwrapped.stages.enhance import load_brief
from no_slop_superwrapped.stages.ideate import checks
from no_slop_superwrapped.stages.ideate.models import (
    ConceptBatch, ConceptDraft, ConceptJudgement, Critique, Issue, JudgeBatch, RuleScore,
    Strategy, StoryboardDraft,
)

ROOT = Path(__file__).resolve().parents[1]


def _shots(durations, overlay=None):
    return [Shot(id=f"s{i + 1}", duration_s=d, purpose="hook" if i == 0 else "build",
                 keyframe_prompt="matte orange sampler on concrete, hard light",
                 motion_prompt="slow push-in", overlay_text=overlay if i == 1 else None)
            for i, d in enumerate(durations)]


class FakeClaude:
    def __init__(self):
        self.calls = []
        self.develops = 0

    def __call__(self, prompt, schema, **kw):
        self.calls.append(schema.__name__)
        if schema is Strategy:
            return Strategy(proposition="p", insight="i", tension="t", product_truths=["pt"],
                            brand_cues=["orange"], audience_moment="feed", avoid=["x"],
                            aspect_ratio="9:16")
        if schema is ConceptBatch:
            return ConceptBatch(concepts=[
                ConceptDraft(territory_index=i, title=f"T{i}", logline="l", hook="h", payoff="p",
                             product_role="r", rationale="w", risks=[]) for i in range(6)])
        if schema is JudgeBatch:  # c3 best, then c5
            best = {"c3": 9.0, "c5": 8.0}
            return JudgeBatch(judgements=[
                ConceptJudgement(concept_id=f"c{i}", rule_scores=[RuleScore(
                    rule_id="hook-first", score=best.get(f"c{i}", 4.0), note="n")],
                    feasibility=7, distinctiveness=7, verdict="v") for i in range(1, 7)])
        if schema is StoryboardDraft:
            self.develops += 1
            # first draft of each concept breaks duration + uses a stock phrase; revisions are clean
            bad = "develop" in prompt.lower() and "revise this storyboard" not in prompt.lower()
            if bad:
                return StoryboardDraft(aspect_ratio="9:16", music_brief="m",
                                       shots=_shots([3, 4, 4], overlay="Elevate your sound"))
            return StoryboardDraft(aspect_ratio="9:16", music_brief="m", shots=_shots([2.5, 5, 5, 5]))
        if schema is Critique:
            has_findings = "None." not in prompt
            return Critique(rule_scores=[RuleScore(rule_id="hook-first", score=5 if has_findings else 9, note="n")],
                            overall=5 if has_findings else 9,
                            issues=[Issue(shot_id="s2", rule_id="no-stock-phrasing", problem="p", fix="f")]
                            if has_findings else [],
                            strongest_moment="the hook")
        raise AssertionError(schema)


@pytest.fixture
def ctx(tmp_path):
    return RunContext.create("01-ep-133", "briefs/01-ep-133.md", run_dir=tmp_path, seed=3)


@pytest.fixture
def enhanced(ctx):
    from no_slop_superwrapped.stages import enhance
    dry = RunContext.create("x", "x", run_dir=ctx.run_dir / "dry", dry_run=True)
    return enhance.run(load_brief(ROOT / "briefs/01-ep-133.md"), dry)


def test_live_flow_ranks_revises_and_traces(monkeypatch, ctx, enhanced):
    fake = FakeClaude()
    monkeypatch.setattr(llm, "structured", fake)
    out = ideate.run(enhanced, ctx)

    assert [b.concept.id for b in out.storyboards] and len(out.storyboards) == 2
    assert {b.concept.id for b in out.storyboards} == {"c3", "c5"}  # judge kept top 2
    assert len(out.rejected) == 4
    for b in out.storyboards:
        assert checks.check(b) == []  # the kept version is the clean revision
        assert b.scores["critique"] >= ideate.PASS_SCORE
        assert all(s.id.startswith(b.concept.id) for s in b.shots)
    assert fake.calls.count("Strategy") == 1 and fake.calls.count("JudgeBatch") == 1
    assert fake.develops == 4  # 2 develops + 1 revision each

    trace = json.loads((ctx.run_dir / "traces.json").read_text())
    names = [s["name"] for s in trace["steps"]]
    for n in ["ideate.distill", "ideate.diverge", "ideate.judge", "ideate.develop",
              "ideate.critique", "ideate.revise"]:
        assert n in names
    crit = next(s for s in trace["steps"] if s["name"] == "ideate.critique"
                and s["outputs"]["automated_findings"])
    assert "no-stock-phrasing" in crit["outputs"]["fired_rules"]


def test_one_failed_concept_does_not_sink_run(monkeypatch, ctx, enhanced):
    fake = FakeClaude()

    def flaky(prompt, schema, **kw):
        if schema is StoryboardDraft and '"id": "c5"' in prompt:
            raise RuntimeError("boom")
        return fake(prompt, schema, **kw)

    monkeypatch.setattr(llm, "structured", flaky)
    out = ideate.run(enhanced, ctx)
    assert [b.concept.id for b in out.storyboards] == ["c3"]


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
