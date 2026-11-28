"""fal route: JSON extraction, validation and retry-with-error."""

import fal_client
import pytest
from pydantic import BaseModel

from no_slop_superwrapped import llm


class Pick(BaseModel):
    name: str
    score: float


def _fake_fal(replies):
    calls = []

    def subscribe(endpoint, arguments, **kw):
        calls.append(arguments)
        return {"output": replies[len(calls) - 1], "usage": {"cost": 0.001}}

    return subscribe, calls


def test_fal_parses_fenced_json(monkeypatch):
    sub, calls = _fake_fal(['Sure!\n```json\n{"name": "a", "score": 7}\n```'])
    monkeypatch.setattr(fal_client, "subscribe", sub)
    out = llm._fal("pick one", Pick, system="sys", max_tokens=100)
    assert out == Pick(name="a", score=7)
    assert calls[0]["model"] == llm.FAL_MODEL and calls[0]["system_prompt"] == "sys"
    assert "json_schema" in calls[0]["prompt"]


def test_fal_retries_with_validation_error(monkeypatch):
    sub, calls = _fake_fal(['{"name": "a"}', '{"name": "a", "score": 3}'])
    monkeypatch.setattr(fal_client, "subscribe", sub)
    assert llm._fal("p", Pick, system=None, max_tokens=100).score == 3
    assert "score" in calls[1]["prompt"] and "previous reply was invalid" in calls[1]["prompt"]


def test_fal_gives_up(monkeypatch):
    sub, _ = _fake_fal(["nope"] * llm.MAX_ATTEMPTS)
    monkeypatch.setattr(fal_client, "subscribe", sub)
    with pytest.raises(RuntimeError, match="no valid JSON"):
        llm._fal("p", Pick, system=None, max_tokens=100)
