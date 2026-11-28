"""Creative territories: the axes concepts are forced across so runs don't converge.

Each run samples a different combination (seeded by ctx.seed). Extend the lists freely.
"""

from __future__ import annotations

import random

from ...contracts import Territory

FORMATS = [
    "macro product study",
    "stop-motion / claymation",
    "first-person POV",
    "surreal dreamlike",
    "documentary vérité",
    "graphic kinetic collage",
    "miniature world / tilt-shift",
    "single continuous transformation",
]

TONES = ["deadpan", "euphoric", "cinematic", "playful", "tense", "tender", "chaotic"]

STRUCTURES = [
    "hook → reveal → payoff",
    "transformation (before → after)",
    "seamless loop",
    "escalating list of three",
    "misdirection then twist",
    "problem → product → relief",
]

ARCS = [
    "calm → spike → warm landing",
    "high energy throughout, hard stop",
    "slow build to a single peak",
    "tension → release",
]


def sample(rng: random.Random, n: int) -> list[Territory]:
    """n territories with no repeated format (and tones repeated only if n > len(TONES))."""
    formats = rng.sample(FORMATS, k=min(n, len(FORMATS)))
    tones = rng.sample(TONES, k=min(n, len(TONES)))
    return [
        Territory(
            format=formats[i % len(formats)],
            tone=tones[i % len(tones)],
            structure=rng.choice(STRUCTURES),
            emotional_arc=rng.choice(ARCS),
        )
        for i in range(n)
    ]
