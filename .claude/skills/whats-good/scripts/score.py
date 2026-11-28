#!/usr/bin/env python3
"""Compute weighted total and verdict for a critic output.

Reads a critique JSON ({"scores": {criterion_id: 1-5}, "hard_fails": [...], ...}),
applies the stage's weights and threshold from critic_rubric.json, and prints the
critique with weighted_total, verdict and any validation warnings added.

verdict: reject if any hard fail; pass if total >= threshold; otherwise revise.

Usage:
  python score.py --stage concept --input critique.json [--write]
"""
import argparse
import json
from pathlib import Path

RUBRIC = Path(__file__).resolve().parent.parent / "references" / "critic_rubric.json"


def score(stage, critique, rubric):
    st = rubric["stages"][stage]
    warnings = []
    total = 0.0
    for c in st["criteria"]:
        s = critique.get("scores", {}).get(c["id"])
        if s is None:
            warnings.append(f"missing score: {c['id']} (counted as 1)")
            s = 1
        s = max(1, min(5, int(s)))
        total += c["weight"] * (s - 1) / 4  # 1 -> 0%, 5 -> 100% of weight
    allowed = set(st["hard_fails"])
    hard = critique.get("hard_fails", []) or []
    unknown = [h for h in hard if h not in allowed and h not in rubric["hard_fail_definitions"]]
    if unknown:
        warnings.append(f"unknown hard_fail ids: {unknown}")
    if hard:
        verdict = "reject"
    elif total >= st["pass_threshold"]:
        verdict = "pass"
    else:
        verdict = "revise"
    out = dict(critique)
    out["stage"] = stage
    out["weighted_total"] = round(total, 1)
    out["pass_threshold"] = st["pass_threshold"]
    out["verdict"] = verdict
    if warnings:
        out["warnings"] = warnings
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["concept", "keyframes", "final"])
    ap.add_argument("--input", required=True)
    ap.add_argument("--write", action="store_true", help="overwrite input file with result")
    args = ap.parse_args()
    rubric = json.loads(RUBRIC.read_text())
    critique = json.loads(Path(args.input).read_text())
    result = score(args.stage, critique, rubric)
    text = json.dumps(result, indent=2)
    if args.write:
        Path(args.input).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
