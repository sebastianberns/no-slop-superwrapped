"""Thin fal wrapper (fal-client): every model call traced. Needs FAL_KEY.

Docs: https://fal.ai/docs/api-reference/client-libraries/python
"""

from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Any

import fal_client

from .trace import record_call


def run(application: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Call a fal model through the queue and wait for the result."""
    result = fal_client.subscribe(application, arguments=arguments, with_logs=False)
    record_call(f"fal:{application}", arguments, result, model=application)
    return result


def upload(path: str | Path) -> str:
    """Upload a local file to fal storage; returns a URL models can read."""
    url = fal_client.upload_file(str(path))
    record_call("fal:upload_file", {"path": str(path)}, {"url": url})
    return url


def download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(url, dest)
    return dest
