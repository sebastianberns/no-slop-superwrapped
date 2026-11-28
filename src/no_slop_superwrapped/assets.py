"""Minimal client for the fal Assets library (brand assets / media kit).

REST API, no Python SDK: https://fal.ai/docs/documentation/assets/api.md
Base URL https://api.fal.ai/v1/assets, header `Authorization: Key $FAL_KEY`.
Assets must be enabled on the fal account.

Upload flow: fal.upload(local_file) → fal-hosted URL → register(url, type) here.
"""

from __future__ import annotations

import os
from typing import Any, Literal

import httpx

from .trace import record_call

BASE = "https://api.fal.ai/v1/assets"
MediaType = Literal["image", "video", "audio", "3d"]


def _client() -> httpx.Client:
    return httpx.Client(
        base_url=BASE,
        headers={"Authorization": f"Key {os.environ['FAL_KEY']}"},
        timeout=30.0,
    )


def search(q: str | None = None, *, media_type: MediaType | None = None,
           collection_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
    """Browse/search the library; follows pagination."""
    params: dict[str, Any] = {"limit": limit}
    for k, v in {"q": q, "media_type": media_type, "collection_id": collection_id}.items():
        if v is not None:
            params[k] = v
    out: list[dict[str, Any]] = []
    with _client() as c:
        while True:
            r = c.get(BASE, params=params)  # absolute: base_url + "" adds a trailing slash (404)
            r.raise_for_status()
            body = r.json()
            out.extend(body.get("assets", []))
            if not body.get("has_more") or len(out) >= limit:
                break
            params["cursor"] = body["next_cursor"]
    record_call("fal-assets:search", params, {"count": len(out)})
    return out[:limit]


def register(url: str, media_type: MediaType, *, prompt: str | None = None,
             collection_id: str | None = None) -> dict[str, Any]:
    """Register an already-uploaded fal-hosted URL as a library asset."""
    payload: dict[str, Any] = {"url": url, "type": media_type}
    if prompt:
        payload["prompt"] = prompt
    if collection_id:
        payload["collection_id"] = collection_id
    with _client() as c:
        r = c.post("/uploads", json=payload)
        r.raise_for_status()
        body = r.json()
    record_call("fal-assets:register", payload, body)
    return body


def create_collection(name: str, description: str = "") -> dict[str, Any]:
    with _client() as c:
        r = c.post("/collections", json={"name": name, "description": description})
        r.raise_for_status()
        body = r.json()
    record_call("fal-assets:create_collection", {"name": name}, body)
    return body
