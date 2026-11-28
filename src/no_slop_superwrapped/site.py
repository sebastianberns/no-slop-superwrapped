"""Fetch a brand's website as data for the enhancement step (Python does the 'tool use').

Plain HTTP + stdlib HTML parsing: page text, meta/social tags, colours found in inline
CSS, and image URLs. Pages that render everything with JavaScript come back thin; the
LLM can fill gaps with web search.
"""

from __future__ import annotations

import re
from collections import Counter
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin

import httpx

from .trace import record_call

MAX_TEXT = 12_000
UA = "Mozilla/5.0 (compatible; no-slop-pipeline/0.1)"
HEX = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")


class _Parser(HTMLParser):
    def __init__(self, base: str):
        super().__init__()
        self.base = base
        self.text: list[str] = []
        self.meta: dict[str, str] = {}
        self.images: list[str] = []
        self.styles: list[str] = []
        self._skip = 0
        self._in_style = False
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "noscript", "svg"):
            self._skip += 1
        elif tag == "style":
            self._in_style = True
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = a.get("property") or a.get("name")
            if key and a.get("content"):
                self.meta[key] = a["content"]
        elif tag == "img" and a.get("src"):
            self.images.append(urljoin(self.base, a["src"]))
        if a.get("style"):
            self.styles.append(a["style"])

    def handle_endtag(self, tag):
        if tag in ("script", "noscript", "svg") and self._skip:
            self._skip -= 1
        elif tag == "style":
            self._in_style = False
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_style:
            self.styles.append(data)
        elif self._in_title:
            self.title += data
        elif not self._skip and data.strip():
            self.text.append(data.strip())


def fetch(url: str) -> dict[str, Any]:
    try:
        r = httpx.get(url, headers={"User-Agent": UA}, follow_redirects=True, timeout=20)
        r.raise_for_status()
    except httpx.HTTPError as e:
        out = {"url": url, "error": f"{type(e).__name__}: {e}"}
        record_call("site.fetch", {"url": url}, out)
        return out
    p = _Parser(str(r.url))
    p.feed(r.text)
    colours = Counter(c.lower() for c in HEX.findall(" ".join(p.styles)))
    images = list(dict.fromkeys(
        [p.meta[k] for k in ("og:image", "twitter:image") if k in p.meta] + p.images))
    out = {
        "url": str(r.url),
        "title": p.title.strip(),
        "meta": {k: v for k, v in p.meta.items()
                 if k.startswith(("og:", "twitter:", "description", "theme-color"))},
        "text": " ".join(p.text)[:MAX_TEXT],
        "colours_in_css": [c for c, _ in colours.most_common(12)],
        "image_urls": images[:20],
    }
    record_call("site.fetch", {"url": url},
                {k: (v if k != "text" else f"{len(v)} chars") for k, v in out.items()})
    return out
