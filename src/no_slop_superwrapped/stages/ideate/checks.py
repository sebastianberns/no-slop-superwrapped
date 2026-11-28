"""Deterministic storyboard checks. Cheap, run before every critique.

Each finding names the rule it enforces so traces show why a revision happened.
"""

from __future__ import annotations

import re

from ...contracts import Storyboard

MIN_TOTAL, MAX_TOTAL = 15.0, 20.0
MIN_SHOT, MAX_SHOT = 1.5, 6.0
MAX_HOOK = 3.0
SECONDS_PER_WORD = 0.3

# Our own list, informed by the idea behind cvt:copy_lint (see prior-art/REGISTER.md)
STOCK_PHRASES = re.compile(
    r"\b(elevate[sd]?|unleash|seamless(ly)?|game[- ]?chang(er|ing)|revolutioni[sz]e|"
    r"next[- ]level|cutting[- ]edge|empower(s|ing)?|effortless(ly)?|reimagin(e|ed)|"
    r"the future of|like never before|delve|unlock (your|the)|supercharge)\b",
    re.I,
)
POST_PRODUCTION = re.compile(
    r"\b(composit(e|ed|ing)|after effects|in post|reuse|re-use|mask(ed|ing)?|split[- ]screen|"
    r"speed[- ]ramp|frame [ab]\b|image edit)", re.I,
)
OVERLAY_NOTES = re.compile(r"\d+(\.\d+)?s\b|\||\(.*\)")
BACK_REFERENCE = re.compile(r"\b(same as (before|above|shot)|previous shot|as before|last shot)\b", re.I)


def check(board: Storyboard, asset_ids: set[str] | None = None) -> list[str]:
    findings: list[str] = []
    asset_ids = asset_ids or set()
    kenburns = [s.id for s in board.shots if s.render == "image_kenburns"]
    if len(kenburns) > 1:
        findings.append(f"[every-frame-postable] {len(kenburns)} near-static shots ({', '.join(kenburns)}); at most 1, the rest need real motion (i2v)")
    total = board.duration_s
    if not MIN_TOTAL <= total <= MAX_TOTAL:
        findings.append(f"[duration] total is {total:.1f}s; must be {MIN_TOTAL:.0f}-{MAX_TOTAL:.0f}s")
    if not 3 <= len(board.shots) <= 6:
        findings.append(f"[structure] {len(board.shots)} shots; use 3-6")
    if board.shots:
        first = board.shots[0]
        if first.purpose != "hook":
            findings.append(f"[hook-first] {first.id} is '{first.purpose}', not a hook")
        if first.duration_s > MAX_HOOK:
            findings.append(f"[hook-first] {first.id} hook is {first.duration_s}s; max {MAX_HOOK}s")
    for s in board.shots:
        if not MIN_SHOT <= s.duration_s <= MAX_SHOT:
            findings.append(f"[duration] {s.id} is {s.duration_s}s; keep shots {MIN_SHOT}-{MAX_SHOT}s")
        if s.overlay_text:
            words = len(s.overlay_text.split())
            if words * SECONDS_PER_WORD > s.duration_s - 0.5:
                findings.append(
                    f"[reading-time] {s.id} overlay has {words} words for {s.duration_s}s; cut copy"
                )
        for field, text in (("overlay_text", s.overlay_text), ("audio", s.audio)):
            if text and (m := STOCK_PHRASES.search(text)):
                findings.append(f"[no-stock-phrasing] {s.id} {field} uses '{m.group(0)}'")
        if s.overlay_text and OVERLAY_NOTES.search(s.overlay_text):
            findings.append(f"[reading-time] {s.id} overlay_text has timecodes or notes; literal on-screen words only")
        if m := POST_PRODUCTION.search(f"{s.keyframe_prompt} {s.motion_prompt}"):
            findings.append(f"[model-feasible] {s.id} needs '{m.group(0)}', which the pipeline can't do; one generated clip per shot")
        if unknown := sorted(set(s.reference_asset_ids) - asset_ids):
            findings.append(f"[model-feasible] {s.id} references unknown assets {unknown}; use only provided ids")
        if BACK_REFERENCE.search(s.keyframe_prompt):
            findings.append(f"[model-feasible] {s.id} keyframe_prompt refers to another shot; make it standalone")
    return findings


def autofix(board: Storyboard, asset_ids: set[str] | None = None) -> Storyboard:
    """Fix the mechanical problems in code so they don't cost an LLM revision round:
    unknown asset ids, extra near-static shots, shot/hook/total durations, hook purpose.
    Judgement problems (copy, stock phrases, infeasible prompts, shot count) are left for
    check() to report."""
    asset_ids = asset_ids or set()
    shots = []
    kenburns_seen = False
    for i, s in enumerate(board.shots):
        update = {"reference_asset_ids": [a for a in s.reference_asset_ids if a in asset_ids]}
        if s.render == "image_kenburns":
            if kenburns_seen:
                update["render"] = "i2v"
            kenburns_seen = True
        if i == 0:
            update["purpose"] = "hook"
        shots.append(s.model_copy(update=update))
    if not shots:
        return board
    shots = _fit_durations(shots)
    return board.model_copy(update={"shots": shots})


def _fit_durations(shots):
    """Clamp each shot to its bounds (hook ≤ MAX_HOOK), then scale the rest so the total
    lands in MIN_TOTAL..MAX_TOTAL, keeping the storyboard's relative rhythm."""
    def bounds(i):
        return MIN_SHOT, (MAX_HOOK if i == 0 else MAX_SHOT)

    d = [min(max(s.duration_s, bounds(i)[0]), bounds(i)[1]) for i, s in enumerate(shots)]
    total = sum(d)
    if not MIN_TOTAL <= total <= MAX_TOTAL:
        target = MIN_TOTAL if total < MIN_TOTAL else MAX_TOTAL
        for _ in range(10):  # scale the shots that still have room; re-clamp
            free = [i for i in range(len(d)) if (d[i] < bounds(i)[1] if total < target else d[i] > bounds(i)[0])]
            room = sum(d[i] for i in free)
            if not free or room == 0:
                break
            k = 1 + (target - total) / room
            for i in free:
                d[i] = min(max(d[i] * k, bounds(i)[0]), bounds(i)[1])
            total = sum(d)
            if abs(total - target) < 0.05:
                break
    return [s.model_copy(update={"duration_s": round(x, 2)}) for s, x in zip(shots, d)]
