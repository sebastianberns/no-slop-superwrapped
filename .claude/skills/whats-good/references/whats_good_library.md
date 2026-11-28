# What's-Good Library: craft rules for 15–20s branded film

Brand-agnostic. Load this into (a) the ideation prompt and (b) every critic prompt.

**Target:** award-worthy craft that ordinary people would also want to watch twice. **Not** performance marketing.
We deliberately ignore conversion devices from platform playbooks (CTAs, urgency, captions, "brand in first 5s", audio brand mentions). Platform research is used only where it speaks to *attention*.

Evidence tags, so the model knows how hard to lean on each rule:

- **[JURY]** what top craft juries rewarded (Cannes Lions 2026 Film Craft / Digital Craft)
- **[DATA]** large-scale research on attention and emotional response (System1 / Orlando Wood; attention findings from Google, TikTok, Meta)
- **[OPINION]** published practitioner analysis of specific ads, without performance data
- **[PRACTICE]** working craft judgement for short-form + AI-generated film (not externally measured; strong defaults, not laws)

---

## 0. The one-line standard

A viewer should *feel one specific thing*, *sense an author behind every choice*, and *want to watch it again* — inside 20 seconds. A juror should be able to name the craft decision that made it.

---

## 1. Hook (0–3s)

1. **Earn attention immediately.** In short-form, most of the effect happens in the first few seconds; viewers decide fast. [DATA – TikTok, Google]
2. **Open on something out of the ordinary.** Surprising, unexpected or delightful visuals break through. [DATA – Google ABCD]
3. **Pick a hook type deliberately**, not by default:
   - *Suspense* — withhold something the viewer wants resolved.
   - *Surprise* — an image or action that breaks expectation.
   - *Emotion* — open mid-feeling, not before it.
   - *Sensory pleasure* — texture, pour, click, crunch, close and tactile. The best-scoring six-second ads in System1's database won this way, not with clever stories. [DATA – TikTok, System1]
4. **Open with intent in the frame**: a composed, specific image — tight or deliberately wide, never "default establishing". [PRACTICE, informed by Google ABCD]
5. **Something changes in the first second** — movement, sound, light, cut. A static opener reads as a still. [PRACTICE]
6. **The opening must belong to this brand only.** If it could open any brand's film, it fails. [PRACTICE]

**Anti-patterns:** establishing drone shot; text card before any image; "Introducing…".

**AI-slop opening patterns (avoid in the hook):** [PRACTICE — my judgement of default model output, not sourced research; use as soft penalties, not hard fails]
- Slow push-in on a hero product sitting on a plinth or gradient void
- Product "materialising" from glowing particles, light streaks or smoke
- Impossible FPV fly-through (through a keyhole, into the product, over a city at dusk)
- Morph transition as the first move (object melting into another object)
- Person turning to camera and smiling, or a slow-motion hair/fabric flick
- Epic sunrise / golden-hour landscape with no subject or story
- Glitch, whoosh or lens-flare used as the "hook" instead of an idea
- Hyper-glossy macro of liquid splashes with no sound design behind it
- Rhetorical text opener ("What if…", "Imagine…", "In a world…")

See §9 for artefact-level slop tells.

---

## 2. Structure (the whole 15–20s)

7. **One idea, one emotion.** The most effective work doesn't follow a formula — it *commits* to one emotional stance (joy, tension, awe, mischief, melancholy, even disgust) and pushes it. Neutral is the least effective response. [DATA – System1]
8. **Shape: hook → world/rule → escalation → turn → payoff.** No call to action. The payoff is an image or feeling, and the brand is part of it. [PRACTICE]
9. **Narrative shapes for 15–20s** (choose one per concept): a-ha moment, transformation, escalation/build-to-drop, loop (last frame rhymes with first), single continuous "oner", montage-on-a-rule, reversal, visual metaphor sustained. [PRACTICE; first two also in TikTok guidance]
10. **A product truth expressed through a story or image people would watch anyway.** Not a feature list. [DATA – Google ABCD]
11. **A turn at ~60–75%.** One reversal, reveal or drop — the moment people rewatch for. [PRACTICE]
12. **End on an image, not an explanation.** No recap, no tagline doing the work the film should have done. [PRACTICE]

**Beat template for 18s (adapt, don't copy):**
`0–2s hook · 2–6s establish the world/rule · 6–12s escalate (2–4 shots) · 12–15s turn/reveal · 15–18s payoff + brand`

---

## 3. Right-brain over left-brain (the anti-slop core)

Orlando Wood (System1, *Lemon* / *Look Out*) classifies ad features. Work heavy in **right-brain** features earns more emotion, attention and long-term effect; **left-brain** features disengage. Most modern ads — and nearly all AI ads — are left-brain heavy. This research is also the bridge between "award-worthy" and "people actually like it". [DATA – System1/IPA]

| Prefer (right-brain) | Avoid / minimise (left-brain) |
|---|---|
| A clear sense of **place** | Abstract voids, floating products on gradients |
| **Characters or objects with agency** (doing, wanting, reacting) | People as props, posing at camera |
| A story **unfolding** in time | Static list of features |
| **Melodic** music | Pure rhythmic bed / stock beat with no melody |
| Metaphor, irony, play, humour *that lives in the concept or the edit* (see below) | Literal claims |
| The **out-of-the-ordinary** | Repetition of the same shot/claim |
| Implicit meaning — let viewers get it | Words on screen; voiceover explaining |
| Whole objects in context | Abstracted body parts / disembodied product close-ups |

**Humour, carefully.** Humour scores well with audiences (two of System1's top four Cannes 2026 film winners were comedic), but AI is weak at joke-writing, comic performance and in-shot timing — and an LLM critic is a poor judge of funny. [PRACTICE]
- *Use:* visual metaphor; juxtaposition/contrast cuts (the edit controls timing); scale play (tiny/huge); deadpan absurdity in simple, still images; sound-led gags (mismatched foley).
- *Avoid:* dialogue jokes; slapstick or anything relying on cause-and-effect physics; punchlines that depend on an actor's reaction or in-shot timing.
- *Test:* the joke must be visible in the storyboard without performance.

---

## 4. Brand (as authorship, not stamping)

13. **The brand should feel like the author of the film**, not a sticker on it. Its world, tone and product truth shape every choice. [PRACTICE]
14. **Put the brand inside the story.** Product or brand cues in the world beat a logo super. The brand may arrive late *if its arrival is the payoff* — a reveal is a legitimate craft choice. [PRACTICE; in-world branding also supported by Google ABCD]
15. **Fluent devices.** A recurring character, sound, colour or ritual the brand owns outperforms hired fame. For a new film, invent or reuse *one* ownable device (a sound, a gesture, a colour moment). [DATA – System1]
16. **Use the brand's real distinctive assets** (colour, type, shape language, sound) gathered in brief enhancement — recognisability without a logo is the goal. [PRACTICE]
17. **Product fidelity is non-negotiable.** A product that looks wrong (wrong buttons, melted logo, wrong proportions) destroys trust instantly. Always generate from real product reference images; never let a model invent the product. [PRACTICE]

---

## 5. Pacing and edit

18. **Vary rhythm.** Quick → hold → quick. Hold the money shot. A film of uniform cuts is noise. [PRACTICE]
19. **Cut to the music** (on beats/accents) — edit and sound must feel like one decision. [PRACTICE]
20. **Shot count guide:** 15–20s ≈ 5–10 shots for narrative, 10–20 for montage-on-a-rule, 1–3 for a oner/sensory piece. [PRACTICE]
21. **Match cuts and graphic rhymes** (shape, colour, motion direction carried across a cut) make AI clips feel authored rather than stitched. [PRACTICE]
22. **Continuity across shots:** same light direction, colour grade, lens feel, character/product appearance. Inconsistency is the #1 tell of stitched AI clips. [PRACTICE]

---

## 6. Sound

23. **Sound is half the film.** Platforms report most short-form viewing is sound-on; craft juries award sound and music as categories of their own. [DATA – Google, Meta, TikTok; JURY – CICLOPE/Cannes categories]
24. **Every key action gets a crafted sound** (click, pour, footfall, breath). Foley is the cheapest way to make generated footage feel physical. [PRACTICE]
25. **Melody over beat-only.** A melodic track is a right-brain feature; a purely rhythmic bed is left-brain. [DATA – System1]
26. **Silence is a tool.** A half-second drop before the reveal is worth more than louder music. [PRACTICE]
27. **Let sound do work the picture doesn't**: off-screen sound to build anticipation, a sound that arrives before its image, a motif that returns at the payoff. Design sound with the storyboard, not after the edit. [PRACTICE]

---

## 7. Type and text

28. **Minimal words.** Ideally none until the end. If supers are used: few, big, on beat, inside safe zones. No running captions. [PRACTICE]
29. **Type is design, not captioning.** One typographic idea that fits the brand, used consistently. [PRACTICE]
30. **End frame:** brand mark + at most one line. Hold ≥1.5s. No CTA, no URL unless the brief demands it. [PRACTICE]

---

## 8. Visual craft (what juries reward)

31. **Visionary direction and originality of craft** won Cannes 2026 Film Craft (Coinbase "Your Way Out"). Judges noted lots of in-camera, practical craft — puppets, singing, dancing — and a pull toward *uplifting, magical* tones. [JURY]
32. **Tech must serve the idea.** Digital Craft jury: no "tech for the sake of tech"; you should be able to see what made the idea possible. [JURY]
33. **Humanity beat AI at Cannes 2026.** AI dominated conversation, not the winners list; the best-scoring Film winners with consumers prioritised storytelling, distinctive craft and humour over spectacle. [JURY + DATA – System1]
34. **Choose a deliberate, authored visual style that suits *this* brand and avoids AI's weak spots** (close-up faces and hands, readable text, complex physics, multi-character interaction). The style should be specific enough that a juror could name its references. Never default to the generic AI look. Style is *assigned* per concept by the pipeline (see `style_palette.json`), not picked from a short list. [PRACTICE]

Craft axes juries judge separately (use them to self-check): direction, cinematography, production design, editing, VFX, animation, music, sound design. [JURY – CICLOPE/Cannes Film Craft categories]

---

## 9. Slop tells (hard fails for the critic)

Documented in the backlash to Coca-Cola's AI holiday ads (2024, 2025): uncanny humans, flickering/morphing objects (e.g. wheels), awkward lighting, stiff animation, unnatural details, and an overall sense of chasing novelty instead of emotion. Coke's 2025 version reduced human likenesses to dodge the uncanny valley — and was still called soulless because it was disconnected from the brand's emotional core. [Press coverage]

Reject a concept/keyframe/cut if any of these appear:

- **Uncanny people**: wrong hands, dead eyes, waxy skin, faces that drift between shots
- **Temporal artefacts**: morphing, flicker, melting text/logos, objects changing shape mid-shot
- **Product infidelity**: product doesn't match reference
- **Physics wrongness**: liquids, cloth, gravity, contact shadows that feel off (unless stylised on purpose)
- **Generic AI aesthetic**: orange-teal grade, glossy plastic sheen, everything at golden hour, slow push-in on every shot, symmetrical hero pose, floating particles
- **Stitched-clip feel**: no continuity of light/grade/lens between shots
- **Novelty over feeling**: impressive visuals, no emotion, no idea
- **Text inside generated frames** (garbled signage/labels)
- **Stock-music bed** with no relation to the edit
- **Default motion-graphics template** (code or After Effects): centred sans-serif text springing in, gradient backgrounds, rounded UI cards, bouncy easing on everything [PRACTICE]

---

## 10. Choosing the format (decide before storyboarding)

Main visuals are **AI-generated** (video from reference keyframes, or stills with motion). Code is a **finishing layer only**: type, end frame, timing to music, and compositing *real* UI/screenshots where a product is software. Code-driven motion graphics are not a standalone format — they read as templated. [PRACTICE]

| Product type | Strong defaults |
|---|---|
| Physical object with sound/tactility (hardware, instruments, tools) | Macro sensory film from real product refs + crafted foley; stylised world around a faithful product |
| Software / app / service with UI | A specific human *situation* told through AI visuals (objects, places, metaphor rather than faces), with real UI screenshots composited in the finishing layer. Never generate UI |
| Food / drink | Sensory close-ups (pour, fizz, steam), place and ritual; illustrated/graphic world if the brand is illustrative |
| Sportswear / performance | Movement, effort, the sound of the body; one specific out-of-the-ordinary angle, not generic montage; stylise rather than photoreal athletes |
| Lifestyle / brand-led | A single world with a sense of place and a character or object with agency |

---

## 11. Reference set (look these up for exemplars)

Jury-validated (Cannes Lions 2026 Film Craft Grand Prix / Gold) — **primary bar for craft**:
- Coinbase "Your Way Out" (Grand Prix), On "Shape of Dreams", Apple "I'm Not Remarkable", Hornbach "No Project Without Drama", A$AP Rocky "Helicopter"

Audience-validated (System1 Star Rating of Cannes 2026 Film winners; 5.9 is max) — **check that craft still lands with people**:
- Intermarché "Unloved" (5.9), KFC Thailand "The Kaprao Criminals" (5.4), Apple "A Critter Carol" (5.3), Snack Jack "Mother Strike" (4.5)

Short-form proof point:
- System1's best six-second ads win on simple sensory pleasure and fun rather than sophisticated mini-stories.

Cautionary:
- Coca-Cola AI holiday ads 2024/2025 — see §9.

Note: award-winning ≠ audience-loved. System1 finds award winners often score below ad norms with consumers. We want both: jury-level craft *and* something people feel.

---

## 12. Proven idea mechanisms (transferable to 15–20s AI film)

Source: Moonb, "10 Best YouTube Ads and What They Do Well" (Sept 2026) — practitioner opinion, no performance data. [OPINION] unless noted. Use as idea engines, not templates.

- **Misread → reveal.** Set up a confident wrong reading, never wink early, flip it at the turn. (Liquid Death "Safe for Work")
- **Transformation shows the claim.** Don't state the benefit; show the before turning into the after, in a recognisable style. (Airbnb "Same Room" — miniature diorama)
- **The demo is the punchline.** Wrap the product truth in a genre (detective, heist, nature doc), delay the reveal, let the footage prove it. (Apple "Detectives… 8x Zoom")
- **One repeatable idea, produced in a borrowed genre.** One joke or conceit, no subplots, high production in a genre that isn't advertising. (Squarespace "The Singularity" — also a CICLOPE Direction winner [JURY])
- **Let recognition do the work.** Show the moment of need people already know; the product ties it together. (Google "Year in Search")

Excluded from that list for our purposes: long-form (Volvo, charity: water), performance-led comedy (Duolingo, Sandy Hook Promise), customer-footage montage (GoPro).

---

## 13. Variety (so repeated runs don't converge)

- The pipeline **samples** a visual style, an emotion and a narrative shape per concept from `style_palette.json` and passes them to ideation as constraints. Ideation may reject a sample only with a stated reason.
- Concepts within a run must differ in at least two of: style, emotion, narrative shape.
- A run log records what was used per brief; the next run excludes those combinations.
- The concept critic penalises concepts close to earlier runs (see `originality` in the rubric). Mechanisms in §12 can be sampled as narrative shapes..
