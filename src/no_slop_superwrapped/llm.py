"""Thin Claude wrapper: typed structured output, every call traced."""

from __future__ import annotations

import os
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from .trace import record_call

DEFAULT_MODEL = os.environ.get("NOSLOP_LLM_MODEL", "claude-opus-5-5")

T = TypeVar("T", bound=BaseModel)

_client: anthropic.Anthropic | None = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def structured(
    prompt: str,
    schema: type[T],
    *,
    system: str | None = None,
    model: str = DEFAULT_MODEL,
    effort: str = "high",
    max_tokens: int = 16000,
) -> T:
    """One Claude call that returns a validated `schema` instance."""
    kwargs = {}
    if system:
        kwargs["system"] = system
    response = client().messages.parse(
        model=model,
        max_tokens=max_tokens,
        output_config={"effort": effort},
        output_format=schema,
        messages=[{"role": "user", "content": prompt}],
        **kwargs,
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"Claude refused: {response.stop_details}")
    if response.parsed_output is None:
        raise RuntimeError(f"No parsed output (stop_reason={response.stop_reason})")
    record_call(
        "anthropic.messages.parse",
        {"model": model, "system": system, "prompt": prompt, "schema": schema.__name__},
        {
            "output": response.parsed_output.model_dump(),
            "usage": response.usage.model_dump(),
            "request_id": response._request_id,
        },
        model=model,
    )
    return response.parsed_output
