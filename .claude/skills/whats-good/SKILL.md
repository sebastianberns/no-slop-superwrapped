---
name: whats-good
description: Creative judgement for short branded video. Use this whenever a pipeline or user needs to generate concepts/storyboards for a 15-20s promo or brand film from a brief, or needs to critique, score, rank or pick between video concepts, keyframes or rendered cuts. Covers ideation with sampled style/emotion/story constraints, a craft library (hooks, structure, sound, edit, AI-slop tells) and a weighted critic rubric. Use it even if the request just says "make an ad", "storyboard this", "is this any good", "pick the best one" or "no slop".
---

# What's Good: craft judgement for 15-20s branded film

This skill gives a video pipeline taste. It has two jobs: **ideate** (turn an enhanced brief into distinct, crafted concepts) and **critique** (score concepts, keyframes and final cuts and say what to fix).

**The target is award-worthy craft that ordinary people would also rewatch, not performance marketing.** That's why the rules ignore CTAs, urgency, captions and "logo in the first 5 seconds". Generating video is easy; knowing what to make and whether it works is the hard part, and that's what this skill is for.

## Files

- `references/whats_good_library.md`: the craft rules (numbered 1-34, sections 0-13), each tagged by how strong the evidence is. Read it before ideating or critiquing. The rules are what the critic scores against, so the ideator should know them too.
- `references/critic_rubric.json`: weighted criteria, pass thresholds and hard fails for the three stages: `concept`, `keyframes` and `final`.
- `references/style_palette.json`: 35 visual styles, 15 emotions and 11 narrative shapes, used for variety.
- `scripts/sample_constraints.py`: samples style, emotion and shape per concept, avoiding combinations used in earlier runs.
- `scripts/score.py`: computes the weighted total and verdict from a critic's per-criterion scores, so no mental arithmetic is needed.

## Fixed output spec

15-20 seconds, 16:9 landscape, 1080p, sound on. The briefs don't state this, so always apply it.

## Mode 1: Ideate

Input: an enhanced brief covering the brand, product, product truth, the brand's distinctive assets (colours, type, shapes, sounds) and real product reference images.

1. Sample constraints. Don't choose them yourself: models settle on the same few looks, and code-driven sampling is what keeps runs creatively diverse.
   ```bash
   python scripts/sample_constraints.py --brief-id <slug> --n 5 --log runs/style_log.json
   ```
2. For each sampled `{style, emotion, narrative_shape}`, write one concept using the schema below. You may reject a sample only if it clashes with the brand's assets; give the reason and resample with `--n 1`.
3. Apply the library while writing. The rules most often missed are:
   - One idea, one emotion, fully committed to (rule 7).
   - An opening that could only belong to this brand (rule 6).
   - A turn at roughly 60-75% of the running time, and ending on an image (rules 11-12).
   - Right-brain features: sense of place, agency, unfolding story, implicit meaning (section 3).
   - Humour only when the joke is visible in the storyboard without performance (section 3).
   - AI visuals for the main imagery; code only for type, the end frame and real UI screenshots (section 10).
   - Product shots generated from the reference images, never invented (rule 17).
   - Design sound together with the picture (section 6).
4. Avoid AI's weak spots: close-up faces and hands, readable text in generated frames, complex physics, and generated UI.

### Concept schema

```json
{
  "concept_id": "c1",
  "constraints": {"style": "", "emotion": "", "narrative_shape": ""},
  "idea": "one sentence a stranger could retell",
  "logline": "",
  "brand_device": "the one ownable sound/gesture/colour moment",
  "beats": [
    {"t": "0-2s", "visual": "", "camera": "", "sound": "", "type": "none", "needs_product_ref": true}
  ],
  "sound_plan": "music character (melodic), key foley, silence moments",
  "end_frame": "",
  "risks": ["where generation could break and the fallback"]
}
```

## Mode 2: Critique

Input: the stage name plus that stage's material (see `input` for each stage in the rubric). For video, review a contact sheet at about 2 frames per second along with the edit list and an audio description, because you can't watch video directly.

1. Read the stage's criteria and hard fails in `critic_rubric.json`, and the relevant library sections.
2. Score each criterion from 1 to 5. **Start at 3** and move only when you can point at a specific beat, frame or shot. Unearned 4s and 5s make the critic useless.
3. List any hard fails. One hard fail means reject, however strong the scores.
4. Treat the AI-slop opening patterns in section 1 as `soft_penalties` (lower the hook score), not hard fails. They are judgement calls, not research findings.
5. Humour: you are a weak judge of what's funny, so score only whether the joke is visible in the structure.
6. Give one `top_fix`, the single change with the most impact, specific enough to act on.
7. Compute the verdict:
   ```bash
   python scripts/score.py --stage concept --input critique.json
   ```

Output this JSON, which `score.py` fills in with `weighted_total` and `verdict`:

```json
{
  "stage": "concept",
  "item_id": "c1",
  "scores": {"idea": 3},
  "evidence": {"idea": "beat 3 reveals..."},
  "hard_fails": [],
  "soft_penalties": [],
  "top_fix": ""
}
```

### Selecting

- **Concepts:** rank all of them and keep the top 2 that differ in at least two of style, emotion and shape.
- **Keyframes:** pick one concept to render.
- **Final:** if it's below the threshold, apply `top_fix` once, re-score, and ship the best version.

## Traces

Log every sample, concept, critique (with scores, evidence and verdict) and selection to the run's `traces.json`. Judges want to see the judgement, not just the output.
