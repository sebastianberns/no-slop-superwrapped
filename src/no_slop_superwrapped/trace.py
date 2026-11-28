"""Structured trace log written as traces.json (shape follows traces.example.json).

Usage:
    with ctx.tracer.step("ideate.diverge", inputs={...}) as step:
        step.prompt = prompt
        ...
        step.outputs = {...}

llm.py and fal.py append their calls to the *current* step automatically.
The file is rewritten after every step so a crash still leaves a usable trace.
"""

from __future__ import annotations

import json
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterator

_current_step: ContextVar["Step | None"] = ContextVar("current_step", default=None)


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Step:
    id: str
    name: str
    model: str | None = None
    inputs: dict[str, Any] = field(default_factory=dict)
    prompt: str | None = None
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    outputs: dict[str, Any] = field(default_factory=dict)
    duration_ms: int = 0
    error: str | None = None


class Tracer:
    def __init__(self, path: Path, brief: str):
        self.path = path
        self.data: dict[str, Any] = {
            "brief": brief,
            "output_video": None,
            "started_at": _now(),
            "finished_at": None,
            "steps": [],
        }
        if path.exists():  # resuming a run: keep earlier steps
            self.data = json.loads(path.read_text())
        self._steps: list[Step] = []
        self._lock = threading.RLock()  # stages may open steps from worker threads

    @contextmanager
    def step(self, name: str, inputs: dict[str, Any] | None = None) -> Iterator[Step]:
        with self._lock:
            step = Step(id=f"step-{len(self.data['steps']) + len(self._steps) + 1}", name=name,
                        inputs=inputs or {})
            self._steps.append(step)
        token = _current_step.set(step)
        t0 = time.monotonic()
        try:
            yield step
        except Exception as e:
            step.error = f"{type(e).__name__}: {e}"
            raise
        finally:
            step.duration_ms = int((time.monotonic() - t0) * 1000)
            _current_step.reset(token)
            self.flush()

    def set(self, **fields: Any) -> None:
        self.data.update(fields)
        self.flush()

    def flush(self) -> None:
        with self._lock:
            out = dict(self.data)
            out["steps"] = self.data["steps"] + [asdict(s) for s in self._steps]
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(out, indent=2, default=str))

    def finish(self, output_video: str | None) -> None:
        self.set(output_video=output_video, finished_at=_now())


def record_call(tool: str, arguments: dict[str, Any], result: Any, model: str | None = None) -> None:
    """Attach a tool/model call to whichever step is currently open (no-op outside a step)."""
    step = _current_step.get()
    if step is None:
        return
    if model and not step.model:
        step.model = model
    step.tool_calls.append({"tool": tool, "arguments": arguments, "result": result})
