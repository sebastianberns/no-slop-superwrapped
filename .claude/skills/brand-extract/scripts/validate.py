#!/usr/bin/env python3
"""Validate a brand kit directory. Usage: validate.py outputs/<slug>/brandkit"""
import json, os, re, sys
d = sys.argv[1]; errs = []
def need(c, m):
    if not c: errs.append(m)
try: b = json.load(open(os.path.join(d, "brand.json")))
except Exception as e: sys.exit(f"brand.json: {e}")
for k in ("name", "sourceUrl", "logo", "colors", "typography", "voice"): need(b.get(k), f"missing {k}")
paths = [b.get("logo", {}).get("primary")] + (b.get("logo", {}).get("alternates") or []) + [b.get("logo", {}).get("mark")]
paths += [s.get("file") for s in b.get("imagery", {}).get("samples", [])] + [v.get("file") for v in b.get("videos", [])]
for t in b.get("typography", {}).values():
    if isinstance(t, dict): paths += t.get("files") or []
for p in filter(None, paths): need(os.path.exists(os.path.join(d, p)), f"missing file {p}")
roles = {c.get("role") for c in b.get("colors", [])}
for r in ("background", "foreground", "accent"): need(r in roles, f"missing color role {r}")
need(b.get("typography", {}).get("display") or b.get("typography", {}).get("body"), "typography needs display or body")
need(b.get("voice", {}).get("tone"), "voice.tone missing"); need(b.get("capturedAt"), "capturedAt missing"); need(b.get("contrast"), "contrast pairs missing")
for c in b.get("colors", []) + [c for m in b.get("colorModes", {}).values() if isinstance(m, list) for c in m]: need(re.fullmatch(r"#[0-9a-fA-F]{6}", c.get("hex", "")), f"bad hex {c.get('hex')}")
try: md = open(os.path.join(d, "BRAND.md")).read()
except OSError: md = ""; errs.append("missing BRAND.md")
for h in ("Overview", "Brand vibe and audience", "Visual theme", "Logo", "Color", "Typography", "Voice and tone", "Imagery", "Layout", "Dos and don", "Agent prompt guide", "Provenance"):
    need(re.search(rf"^##\s+.*{h}", md, re.M | re.I), f"BRAND.md missing section: {h}")
for p in re.findall(r"\]\(((?!https?:|#)[^)]+)\)", md): need(os.path.exists(os.path.join(d, p)), f"BRAND.md broken link {p}")
print("\n".join(errs) or "OK"); sys.exit(1 if errs else 0)
