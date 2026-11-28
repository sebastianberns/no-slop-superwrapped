#!/usr/bin/env python3
"""Sample {style, emotion, narrative_shape} constraints per concept.

- Weighted toward styles current models render reliably (ai_risk low > medium > high).
- Excludes combinations already used for this brief (run log).
- Within one call, every pair of samples differs in at least two of the three fields.
- Appends the samples to the run log.

Usage:
  python sample_constraints.py --brief-id ep-133 --n 5 --log runs/style_log.json [--seed 42]
Prints a JSON list of constraint objects.
"""
import argparse
import json
import random
from pathlib import Path

PALETTE = Path(__file__).resolve().parent.parent / "references" / "style_palette.json"
RISK_WEIGHT = {"low": 3.0, "medium": 2.0, "high": 0.5}
FIELDS = ("style", "emotion", "narrative_shape")


def differs_enough(a, b, min_diff=2):
    return sum(a[f] != b[f] for f in FIELDS) >= min_diff


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief-id", required=True)
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--log", default="runs/style_log.json")
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    palette = json.loads(PALETTE.read_text())
    styles = palette["styles"]
    weights = [RISK_WEIGHT.get(s.get("ai_risk", "medium"), 1.0) for s in styles]

    log_path = Path(args.log)
    log = json.loads(log_path.read_text()) if log_path.exists() else {}
    used = log.get(args.brief_id, [])
    used_keys = {(u["style"], u["emotion"], u["narrative_shape"]) for u in used}
    used_styles = {u["style"] for u in used}

    picks = []
    attempts = 0
    while len(picks) < args.n and attempts < 5000:
        attempts += 1
        style = rng.choices(styles, weights=weights, k=1)[0]
        # Prefer styles not yet used for this brief; allow reuse only after many attempts.
        if style["id"] in used_styles and attempts < 2000:
            continue
        cand = {
            "style": style["id"],
            "style_desc": style["desc"],
            "ai_risk": style.get("ai_risk", "medium"),
            "emotion": rng.choice(palette["emotions"]),
            "narrative_shape": rng.choice(palette["narrative_shapes"]),
        }
        key = tuple(cand[f] for f in FIELDS)
        if key in used_keys:
            continue
        if all(differs_enough(cand, p) for p in picks) and all(cand["style"] != p["style"] for p in picks):
            picks.append(cand)

    log.setdefault(args.brief_id, []).extend(
        {f: p[f] for f in FIELDS} for p in picks
    )
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(log, indent=2))

    print(json.dumps(picks, indent=2))


if __name__ == "__main__":
    main()
