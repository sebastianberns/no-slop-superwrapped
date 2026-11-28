"""Adapter for Sam's whats-good skill (.claude/skills/whats-good): taste for the pipeline.

The skill stays the source of truth; this module only runs it:
- its scripts run locally as-is (sample_constraints.py, score.py)
- its SKILL.md + craft library become the system prompt for fal LLM calls
- its critic_rubric.json defines the critique prompts and schemas for each stage
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from functools import cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from . import llm, skills
from .trace import record_call

ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = ROOT / ".claude" / "skills" / "whats-good"
STYLE_LOG = ROOT / "outputs" / "style_log.json"  # committed, so variety holds across runs

PIPELINE_NOTE = """

---
Pipeline notes (override any instruction above about running scripts):
- Constraints have already been sampled with scripts/sample_constraints.py and are given
  to you; do not choose your own.
- Weighted totals and verdicts are computed by the pipeline with scripts/score.py; you only
  give per-criterion scores, evidence, hard fails, soft penalties and the top fix.
- Fixed spec: 15-20 seconds, 16:9 landscape, 1080p, sound on.
"""


@cache
def skill() -> skills.Skill:
    s = skills.find("whats-good")
    if s is None:
        raise FileNotFoundError(f"whats-good skill not found at {SKILL_DIR}")
    return s


def system_prompt() -> str:
    return skill().system_prompt() + PIPELINE_NOTE


@cache
def rubric() -> dict[str, Any]:
    return json.loads((SKILL_DIR / "references" / "critic_rubric.json").read_text())


# --------------------------------------------------------------------------- sampling


def sample_constraints(brief_id: str, n: int, seed: int | None) -> list[dict[str, Any]]:
    """Run the skill's sampler (it also appends to the style log)."""
    cmd = [sys.executable, str(SKILL_DIR / "scripts" / "sample_constraints.py"),
           "--brief-id", brief_id, "--n", str(n), "--log", str(STYLE_LOG)]
    if seed is not None:
        cmd += ["--seed", str(seed)]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    picks = json.loads(proc.stdout)
    record_call("whats-good:sample_constraints.py", {"cmd": cmd[1:]}, picks)
    return picks


# --------------------------------------------------------------------------- critique


class CriterionScore(BaseModel):
    criterion: str
    score: int = Field(description="1-5; start at 3 and move only with specific evidence")
    evidence: str = Field(description="One sentence pointing at a specific beat, frame or shot")


class Critique(BaseModel):
    item_id: str
    scores: list[CriterionScore]
    hard_fails: list[str] = Field(default_factory=list)
    soft_penalties: list[str] = Field(default_factory=list)
    top_fix: str


class CritiqueBatch(BaseModel):
    critiques: list[Critique]


@cache
def _score_module():
    path = SKILL_DIR / "scripts" / "score.py"
    spec = importlib.util.spec_from_file_location("whats_good_score", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def score(stage: str, critique: Critique) -> dict[str, Any]:
    """The skill's score.py: weighted total (0-100) and verdict pass/revise/reject."""
    as_skill_json = {
        "stage": stage,
        "item_id": critique.item_id,
        "scores": {s.criterion: s.score for s in critique.scores},
        "evidence": {s.criterion: s.evidence for s in critique.scores},
        "hard_fails": critique.hard_fails,
        "soft_penalties": critique.soft_penalties,
        "top_fix": critique.top_fix,
    }
    result = _score_module().score(stage, as_skill_json, rubric())
    record_call("whats-good:score.py", {"stage": stage, "item_id": critique.item_id},
                {k: result.get(k) for k in ("weighted_total", "verdict", "warnings")})
    return result


def critique_prompt(stage: str, material: str) -> str:
    r = rubric()
    st = r["stages"][stage]
    return f"""\
Critique as the whats-good critic, stage "{stage}".

{r["critic_instructions"]}

Do not reward: {", ".join(r["do_not_reward"])}.

<criteria>
{json.dumps(st["criteria"], indent=2)}
</criteria>

<hard_fails_allowed>
{json.dumps({h: r["hard_fail_definitions"][h] for h in st["hard_fails"]}, indent=2)}
</hard_fails_allowed>

Score every criterion by its id (1-5) with evidence. Only use hard-fail ids from the list.
Give one top_fix.

<material>
{material}
</material>
"""


def critique(stage: str, material: str, schema=CritiqueBatch, *, image_urls: list[str] | None = None,
             effort: llm.Effort = "medium"):
    prompt = critique_prompt(stage, material)
    if image_urls:
        return llm.structured_vision(prompt, schema, image_urls=image_urls, system=system_prompt())
    return llm.structured(prompt, schema, system=system_prompt(), effort=effort)


def rank(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Best first: anything not rejected beats a reject, then by weighted total."""
    return sorted(results, key=lambda r: (r["verdict"] != "reject", r["weighted_total"]),
                  reverse=True)
