"""LLM wrapper: typed structured output, every call traced.

Two providers, chosen with NOSLOP_LLM_PROVIDER:

- "fal" (default): Claude via fal's OpenRouter endpoint, billed to fal credits. It has no
  structured-output parameter, so we put the JSON schema in the prompt, validate the reply
  with Pydantic, and retry with the validation error if it doesn't fit.
- "anthropic": the Anthropic API directly (needs ANTHROPIC_API_KEY), with native
  structured outputs and the server-side refusal fallback.
"""

from __future__ import annotations

import json
import os
import re
from typing import Literal, TypeVar

from pydantic import BaseModel, ValidationError

from .trace import record_call

PROVIDER = os.environ.get("NOSLOP_LLM_PROVIDER", "fal")
FAL_ENDPOINT = "openrouter/router"
FAL_VISION_ENDPOINT = "openrouter/router/vision"
FAL_MODEL = os.environ.get("NOSLOP_FAL_LLM_MODEL", "anthropic/claude-opus-5.5")
ANTHROPIC_MODEL = os.environ.get("NOSLOP_LLM_MODEL", "claude-opus-5-5")
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_ATTEMPTS = 3

Effort = Literal["low", "medium", "high", "xhigh", "max"]
T = TypeVar("T", bound=BaseModel)


def structured(
    prompt: str,
    schema: type[T],
    *,
    system: str | None = None,
    effort: Effort = "high",
    max_tokens: int = 16000,
    web_search: bool = False,
) -> T:
    """One LLM call that returns a validated `schema` instance.

    web_search lets the model search the web (fal route only; billed on top of tokens).
    """
    if PROVIDER == "anthropic":
        return _anthropic(prompt, schema, system=system, effort=effort, max_tokens=max_tokens)
    return _fal(prompt, schema, system=system, max_tokens=max_tokens, web_search=web_search)


def structured_vision(
    prompt: str,
    schema: type[T],
    *,
    image_urls: list[str],
    system: str | None = None,
    max_tokens: int = 16000,
) -> T:
    """Like structured(), with images (public or fal-hosted URLs) shown to the model."""
    if PROVIDER == "anthropic":
        return _anthropic(prompt, schema, system=system, effort="medium", max_tokens=max_tokens,
                          image_urls=image_urls)
    return _fal(prompt, schema, system=system, max_tokens=max_tokens, image_urls=image_urls)


# --------------------------------------------------------------------------- fal

_JSON_INSTRUCTIONS = """

Respond with a single JSON object that validates against this JSON Schema. Output only the
JSON: no prose, no markdown code fences.

<json_schema>
{schema}
</json_schema>
"""


def _fal(prompt: str, schema: type[T], *, system: str | None, max_tokens: int,
         web_search: bool = False, image_urls: list[str] | None = None) -> T:
    import fal_client

    full_prompt = prompt + _JSON_INSTRUCTIONS.format(schema=json.dumps(schema.model_json_schema()))
    error: str | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        p = full_prompt if error is None else (
            f"{full_prompt}\n\nYour previous reply was invalid:\n{error}\n"
            "Return the corrected JSON object only."
        )
        # reasoning: Opus 5.5 on fal requires it; it comes back in a separate `reasoning`
        # field, so `output` still holds just the answer.
        args = {"model": FAL_MODEL, "prompt": p, "max_tokens": max_tokens, "reasoning": True}
        if system:
            args["system_prompt"] = system
        if web_search:
            args["enable_web_search"] = True
        endpoint = FAL_ENDPOINT
        if image_urls:
            endpoint = FAL_VISION_ENDPOINT
            args["image_urls"] = image_urls
        result = fal_client.subscribe(endpoint, arguments=args)
        text = result.get("output") or ""
        try:
            if result.get("error"):
                raise ValueError(f"fal error: {result['error']}")
            parsed = schema.model_validate_json(_extract_json(text))
        except (ValidationError, ValueError) as e:
            error = str(e)[:2000]
            record_call(f"fal:{endpoint}", {**args, "schema": schema.__name__, "attempt": attempt},
                        {"error": error, "raw": text[:4000], "usage": result.get("usage")},
                        model=FAL_MODEL)
            continue
        record_call(f"fal:{endpoint}", {**args, "schema": schema.__name__, "attempt": attempt},
                    {"output": parsed.model_dump(), "usage": result.get("usage")}, model=FAL_MODEL)
        return parsed
    raise RuntimeError(f"{schema.__name__}: no valid JSON after {MAX_ATTEMPTS} attempts: {error}")


def _extract_json(text: str) -> str:
    """Tolerate code fences or stray prose around the JSON object."""
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fenced:
        return fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found in reply")
    return text[start:end + 1]


# --------------------------------------------------------------------------- anthropic


def _anthropic(prompt: str, schema: type[T], *, system: str | None, effort: Effort,
               max_tokens: int, image_urls: list[str] | None = None) -> T:
    import anthropic

    kwargs = {"system": system} if system else {}
    response = anthropic.Anthropic().beta.messages.parse(
        model=ANTHROPIC_MODEL,
        max_tokens=max_tokens,
        output_config={"effort": effort},
        output_format=schema,
        betas=[FALLBACK_BETA],
        fallbacks="default",
        messages=[{"role": "user", "content": [
            *({"type": "image", "source": {"type": "url", "url": u}} for u in image_urls or []),
            {"type": "text", "text": prompt},
        ]}],
        **kwargs,
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"Claude refused: {response.stop_details}")
    if response.parsed_output is None:
        raise RuntimeError(f"No parsed output (stop_reason={response.stop_reason})")
    record_call(
        "anthropic.messages.parse",
        {"model": ANTHROPIC_MODEL, "effort": effort, "system": system, "prompt": prompt,
         "schema": schema.__name__},
        {"output": response.parsed_output.model_dump(), "served_by": response.model,
         "usage": response.usage.model_dump(exclude_none=True),
         "request_id": response._request_id},
        model=ANTHROPIC_MODEL,
    )
    return response.parsed_output
