"""Prompts for each ideation step. Inputs are passed as JSON blocks, not prose."""

from __future__ import annotations

SYSTEM = """\
You are the creative director of a small, award-winning studio that makes 15-20 second
films for brands. Your films stop the scroll because they hold one sharp idea that could
only belong to that brand, executed with craft.

You despise "AI slop": generic glossy b-roll, slow-motion splashes, lens flares, people
smiling at products, montages of unrelated pretty shots, stock phrases ("elevate",
"seamless", "unleash", "game-changer", "the future of"), and anything that would still
work if you swapped the logo for a competitor's.

The films are rendered by AI image and video models (one keyframe image per shot, then
image-to-video), so you plan for what those models do well:
- one clear subject and one simple action per shot
- simple, named camera moves (slow push-in, orbit, dolly, locked-off, whip pan)
- strong, specific lighting, lens and material descriptions
- no legible text, logos or UI rendered by the model: all words go in overlay_text,
  added in post
- avoid hand close-ups doing fine manipulation, crowds, long continuous action, and
  anything that needs a character to look identical across shots without a reference

How shots get made (hard constraints, nothing else exists in the pipeline):
- every shot is rendered independently by fal: one keyframe image from keyframe_prompt
  (optionally conditioned on brand reference images), then one video clip from that
  image and motion_prompt
- the edit only cuts clips together in order and adds overlay text, music and sound.
  There is no compositing, After Effects, masking, frame editing, reusing or repeating
  another shot's render, speed ramps or split screens. If an idea needs those, change
  the idea so a single generated clip can carry it.
- most shots must have real motion (render "i2v"); "image_kenburns" is for at most one
  near-static beat
"""

DISTILL = """\
Distil this brief into a creative strategy. Be concrete and specific to this brand; if the
brief is thin, infer from what the brand is known for and say so in your choices.

<enhanced_brief>
{enhanced}
</enhanced_brief>
"""

DIVERGE = """\
Write {n} film concepts, one for each assigned territory below. Each concept must
genuinely commit to its territory's format, tone, structure and emotional arc. The point is
range: if two concepts could be confused for each other, rewrite one.

Every concept must:
- carry the strategy's proposition
- show the product doing its thing (product_truths), not just sitting there
- land a brand cue in the first 3 seconds
- fit 15-20 seconds and 3-6 shots
- work with the sound off

<strategy>
{strategy}
</strategy>

<territories>
{territories}
</territories>

<what_good_looks_like>
{principles}
</what_good_looks_like>

<case_studies>
{case_studies}
</case_studies>
"""

JUDGE = """\
Judge these concepts as a jury would, harshly and comparatively. Score each concept
against every rule below (0-10, where 10 is exceptional and 5 is forgettable), and rate
feasibility for AI video models and distinctiveness versus the other concepts and category
norms. Use the full range; do not cluster scores.

<strategy>
{strategy}
</strategy>

<rules>
{principles}
</rules>

<concepts>
{concepts}
</concepts>
"""

DEVELOP = """\
Develop this concept into a shot-by-shot storyboard for a {aspect} film of 15-20 seconds.

Rules for the storyboard:
- 3-6 shots. Each shot 1.5-6 seconds. Durations must add up to 15-20 seconds.
- Shot 1 has purpose "hook" and is at most 3 seconds.
- keyframe_prompt: a complete, standalone image prompt. Never refer to other shots
  ("same as before"). Restate subject, product appearance, setting, palette, lighting,
  lens and composition every time.
- motion_prompt: what moves and how the camera moves, during this shot only.
- continuity_anchors: short phrases repeated word-for-word in every keyframe_prompt where
  that element appears (e.g. "matte orange EP-133 with grey rubber pads").
- render: "i2v" by default, "image_kenburns" for a near-static beat, "t2v" only when no
  keyframe is needed.
- reference_asset_ids: only ids that appear in the brand assets list below; an empty list
  if there are none. Never invent ids.
- overlay_text: the literal words shown on screen and nothing else: no timecodes,
  styling or production notes. At most one short line per shot, null when silence is
  stronger. Words must fit roughly 0.3 seconds per word of the shot's duration.
- audio: the sound or voiceover for this shot.
- palette: hex colours drawn from the brand kit.
- shot ids: "s1", "s2", ... in order.

<concept>
{concept}
</concept>

<strategy>
{strategy}
</strategy>

<brand>
{brand}
</brand>
"""

CRITIQUE = """\
Critique this storyboard before money is spent rendering it. Be specific: point at shots.
Score it against every rule (0-10), give an overall score, and list the issues that matter
most, each with a concrete fix. Automated checks have already found the problems listed
in <automated_findings>; include them in your issues if they are real.

<strategy>
{strategy}
</strategy>

<rules>
{principles}
</rules>

<automated_findings>
{findings}
</automated_findings>

<storyboard>
{storyboard}
</storyboard>
"""

REVISE = """\
Revise this storyboard to fix the issues below while keeping the concept and what already
works (especially: {strongest}). Return the complete revised storyboard, following the
same storyboard rules as before:
- 3-6 shots of 1.5-6 seconds each, 15-20 seconds total, shot 1 a hook of at most 3 seconds
- standalone keyframe prompts with continuity anchors repeated word-for-word
- words only in overlay_text (literal on-screen words), roughly 0.3 seconds per word
- each shot is one independently generated clip: no compositing, reuse of other renders
  or post effects; reference_asset_ids only from: {asset_ids}

<issues>
{issues}
</issues>

<storyboard>
{storyboard}
</storyboard>

<concept>
{concept}
</concept>
"""
