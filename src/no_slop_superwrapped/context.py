"""Per-run context handed to every stage."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable
from datetime import datetime
from pathlib import Path

from .trace import Tracer


@dataclass
class RunContext:
    run_dir: Path
    tracer: Tracer
    dry_run: bool = False  # True: stages return dummy output, no API calls
    seed: int = 0
    # set by the CLI's full `run`: called with (storyboard, enhanced) as soon as ideation
    # finishes each storyboard, so rendering can start before the stage ends
    on_storyboard: Callable[..., None] | None = None

    def __post_init__(self) -> None:
        self.rng = random.Random(self.seed)  # one seeded RNG per run → reproducible

    def artifact(self, name: str) -> Path:
        return self.run_dir / name

    @classmethod
    def create(cls, brief_slug: str, brief_path: str, *, run_dir: Path | None = None,
               outputs: Path = Path("outputs"), dry_run: bool = False,
               seed: int | None = None) -> "RunContext":
        if run_dir is None:
            run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
            run_dir = outputs / brief_slug / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        tracer = Tracer(run_dir / "traces.json", brief=brief_path)
        if seed is None:  # resuming a run keeps its original seed
            seed = tracer.data.get("seed")
        return cls(run_dir=run_dir, tracer=tracer, dry_run=dry_run,
                   seed=seed if seed is not None else random.randrange(2**31))
