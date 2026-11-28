"""Prompts for ideation. The system prompt is always the whats-good skill
(whatsgood.system_prompt()); these are the task prompts."""

from __future__ import annotations

PIPELINE_CONSTRAINTS = """\
How shots get made (hard constraints; nothing else exists in this pipeline):
- every shot is generated independently on fal: one keyframe image from keyframe_prompt
  (conditioned on brand reference images where reference_asset_ids is set), then one video
  clip from that image and motion_prompt
- keyframe_prompt and motion_prompt describe only what the image/video model renders: no
  readable text, logos, UI, compositing or edit instructions in them
- the finishing layer (post) may add, per shot: on-screen type (overlay_text), the end
  frame, and a composited real UI screenshot from the brand assets. Put any such work in
  `finishing`, naming the asset id. Never ask the models to generate UI or text.
- most shots need real motion (render "i2v"); "image_kenburns" is for at most one
  near-static beat
"""

CONCEPT = """\
Mode 1: Ideate. Write one concept for a 15-20 second brand film, in the concept schema,
with concept_id "{concept_id}", for the sampled constraint set below. Other concepts are
being written in parallel for other constraint sets, so commit fully to this one. You may
reject the set only if it clashes with the brand's assets; then say why in `risks` and still
write your best concept for it. Apply the craft library as you write.

{pipeline}

<enhanced_brief>
{enhanced}
</enhanced_brief>

<brand_assets>
{assets}
</brand_assets>

<sampled_constraints>
{constraints}
</sampled_constraints>
"""

DEVELOP = """\
Develop this concept into a shot-by-shot storyboard for the fixed spec: 15-20 seconds,
16:9 landscape, sound on. Follow the concept's beats, sound plan and end frame, and apply
the critic's top fix if it can be done without changing the idea.

Storyboard rules:
- 3-6 shots of 1.5-6 seconds each, adding up to 15-20 seconds; shot 1 has purpose "hook"
  and is at most 3 seconds; the turn lands at roughly 60-75% of the running time.
- keyframe_prompt: a complete, standalone image prompt in the concept's style. Never refer
  to other shots. Restate subject, product appearance, setting, palette, lighting, lens and
  composition every time.
- motion_prompt: what moves and how the camera moves, during this shot only.
- continuity_anchors: short phrases repeated word-for-word in every keyframe_prompt where
  that element appears.
- reference_asset_ids: for shots that show the product or logo, the ids of the matching brand
  assets below (only ids from that list; never invent ids).
- overlay_text: the literal on-screen words only (no timecodes or notes), or null.
  Roughly 0.3 seconds per word of the shot's duration.
- audio: the sound for this shot, designed with the picture (music hit, foley, silence).
- voiceover: a short spoken line for this shot, only if the concept's sound plan calls for a
  voice (a character, a narrator with a point of view); otherwise null. Most films need none,
  and a voice that explains the picture is a left-brain feature. Keep it under ~2.5 words per second.
- palette: hex colours from the brand kit.
- shot ids: "s1", "s2", ... in order.

{pipeline}

<concept>
{concept}
</concept>

<critic_top_fix>
{top_fix}
</critic_top_fix>

<brand>
{brand}
</brand>
"""

REVISE = """\
Revise this storyboard to fix the problems below while keeping the concept and everything
that already works. Return the complete revised storyboard under the same storyboard rules
(3-6 shots of 1.5-6s, 15-20s total, a hook of at most 3s first, standalone keyframe prompts,
literal overlay text at about 0.3s per word, finishing-layer work only in `finishing`,
reference_asset_ids only from: {asset_ids}).

{pipeline}

<problems>
{problems}
</problems>

<storyboard>
{storyboard}
</storyboard>

<concept>
{concept}
</concept>
"""
