#!/usr/bin/env python3
"""Harvest brand evidence from a URL into a brand-kit directory (stdlib only).

Usage: harvest.py URL OUTDIR [--no-render] [--html FILE]

By default it renders the page in a headless browser (agent-browser) and scrolls it so lazy-loaded
images/videos and JS-built content are captured; it falls back to static HTML if that fails.
--html lets you pass a browser-rendered DOM (e.g. from `agent-browser eval
document.documentElement.outerHTML`) for JS-heavy sites; URL is still the base.

Writes OUTDIR/evidence.json plus downloads into logos/, imagery/, videos/,
fonts/, css/. The agent then reads evidence.json and writes brand.json and
BRAND.md; this script makes no judgments about roles or voice.
"""
import argparse, collections, hashlib, json, os, re, shutil, subprocess, sys, urllib.parse, urllib.request
from html.parser import HTMLParser

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124 Safari/537.36"
MAX_BYTES = {"image": 15_000_000, "video": 60_000_000, "font": 5_000_000, "css": 3_000_000}


def get(url, binary=False, limit=5_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read(limit + 1)
        if len(data) > limit:
            raise ValueError(f"too large (> {limit} bytes)")
        ctype = r.headers.get("Content-Type", "")
        return (data if binary else data.decode(r.headers.get_content_charset() or "utf-8", "replace")), ctype, r.geturl()


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.metas, self.imgs, self.videos, self.styles = [], [], [], [], []
        self.svgs, self.text = [], collections.defaultdict(list)
        self._tag_stack, self._buf, self._style = [], [], False
        self._svg_depth, self._svg_buf, self._in_header = 0, [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link": self.links.append(a)
        elif tag == "meta": self.metas.append(a)
        elif tag == "img": self.imgs.append(a | {"_in_header": bool(self._in_header)})
        elif tag in ("video", "source") and (a.get("src") or a.get("poster")): self.videos.append(a | {"_tag": tag})
        elif tag == "style": self._style = True; self._buf = []
        if tag in ("header", "nav"): self._in_header += 1
        if "style" in a: self.styles.append(a["style"])
        if tag == "svg" or self._svg_depth:
            if tag == "svg" and not self._svg_depth: self._svg_buf = []
            self._svg_depth += 1
            self._svg_buf.append(self.get_starttag_text())
        self._tag_stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "style": self.styles.append("".join(self._buf)); self._style = False
        if tag in ("header", "nav") and self._in_header: self._in_header -= 1
        if self._svg_depth:
            self._svg_buf.append(f"</{tag}>"); self._svg_depth -= 1
            if not self._svg_depth: self.svgs.append({"markup": "".join(self._svg_buf), "in_header": bool(self._in_header)})
        if self._tag_stack: self._tag_stack.pop()

    def handle_data(self, data):
        if self._style: self._buf.append(data)
        if self._svg_depth: self._svg_buf.append(data)
        t = data.strip()
        if t and self._tag_stack and self._tag_stack[-1] in ("h1", "h2", "h3", "p", "button", "a", "li", "figcaption"):
            self.text[self._tag_stack[-1]].append(t)


def best_srcset(srcset, base):
    best, score = None, -1
    for part in srcset.split(","):
        bits = part.strip().split()
        if not bits: continue
        w = int(re.sub(r"\D", "", bits[1]) or 0) if len(bits) > 1 else 1
        if w > score: best, score = bits[0], w
    return urllib.parse.urljoin(base, best) if best else None


def slug(url, ext_hint=""):
    p = urllib.parse.urlparse(url)
    name = os.path.basename(p.path) or "index"
    name = re.sub(r"[^A-Za-z0-9._-]", "-", name)[:60]
    stem, ext = os.path.splitext(name)
    return f"{stem}-{hashlib.md5(url.encode()).hexdigest()[:6]}{ext or ext_hint}"


def download(url, folder, kind, out, ext_hint=""):
    try:
        data, ctype, _ = get(url, binary=True, limit=MAX_BYTES[kind])
    except Exception as e:
        return {"url": url, "error": str(e)}
    if kind == "image" and "text/html" in ctype:
        return {"url": url, "error": "not an image"}
    os.makedirs(os.path.join(out, folder), exist_ok=True)
    if not ext_hint:
        ext_hint = {"image/svg+xml": ".svg", "image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp",
                    "image/avif": ".avif", "image/gif": ".gif", "video/mp4": ".mp4", "video/webm": ".webm"}.get(ctype.split(";")[0].strip(), "")
    rel = f"{folder}/{slug(url, ext_hint)}"
    with open(os.path.join(out, rel), "wb") as f: f.write(data)
    return {"url": url, "file": rel, "bytes": len(data), "content_type": ctype}


def img_size(path):
    d = png_size(path)
    if d: return d
    import subprocess
    try:
        o = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path], capture_output=True, text=True, timeout=10).stdout
        w, h = re.findall(r"pixel(?:Width|Height): (\d+)", o); return int(w), int(h)
    except Exception: return None


def png_size(path):
    try:
        with open(path, "rb") as f: h = f.read(32)
        if h[:8] == b"\x89PNG\r\n\x1a\n": return int.from_bytes(h[16:20], "big"), int.from_bytes(h[20:24], "big")
    except OSError: pass
    return None


def ab_cmd():
    """Find agent-browser: PATH, then node_modules/.bin walking up from cwd, then npx."""
    if shutil.which("agent-browser"): return ["agent-browser"]
    d = os.getcwd()
    while True:
        p = os.path.join(d, "node_modules", ".bin", "agent-browser")
        if os.path.exists(p): return [p]
        if os.path.dirname(d) == d: break
        d = os.path.dirname(d)
    return ["npx", "agent-browser"] if shutil.which("npx") else None


def render(url, steps=14):
    """Open url in a headless browser, scroll to trigger lazy loading, return
    (rendered_html, [(src, w, h)], [video_urls]). Raises on failure."""
    ab = ab_cmd()
    if not ab: raise RuntimeError("agent-browser not found")
    def run(*a, timeout=60):
        r = subprocess.run(ab + list(a), capture_output=True, text=True, timeout=timeout)
        return r.stdout
    def ev_json(js):
        raw = run("eval", js).strip()
        try: v = json.loads(raw)
        except ValueError: return raw  # eval printed a bare (unquoted) string
        return json.loads(v) if isinstance(v, str) and v[:1] in "[{" else v
    run("open", url); run("wait", "3000")
    last = -1
    for _ in range(steps):  # scroll until the page stops growing (or steps run out)
        run("scroll", "down", "1400"); run("wait", "400")
        h = ev_json("document.documentElement.scrollHeight")
        if _ > 3 and h == last: break
        last = h
    run("scroll", "up", "100000")
    html = ev_json("document.documentElement.outerHTML")
    imgs = ev_json("JSON.stringify([...new Map([...document.images].filter(i=>i.currentSrc&&i.naturalWidth>=300)"
                   ".map(i=>[i.currentSrc,[i.currentSrc,i.naturalWidth,i.naturalHeight]])).values()])")
    vids = ev_json("JSON.stringify([...new Set([...document.querySelectorAll('video,video source')]"
                   ".map(v=>v.currentSrc||v.src).filter(Boolean))])")
    run("close")
    return html, imgs, vids


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("url"); ap.add_argument("out"); ap.add_argument("--html")
    ap.add_argument("--no-render", action="store_true", help="static fetch only (no browser, no scrolling)")
    ap.add_argument("--max-images", type=int, default=24)
    args = ap.parse_args(); out = args.out; os.makedirs(out, exist_ok=True)
    ev = {"source_url": args.url, "errors": []}
    if args.html:
        html = open(args.html, encoding="utf-8", errors="replace").read(); base = args.url
    else:
        html, _, base = get(args.url)
    ev["final_url"] = base
    rendered_imgs, rendered_vids = [], []
    if not args.html and not args.no_render:
        if True:  # render by default: static HTML misses lazy images and JS-built content
            try:
                html, rendered_imgs, rendered_vids = render(args.url)
                ev["rendered"] = {"images": len(rendered_imgs), "videos": len(rendered_vids)}
                open(os.path.join(out, "rendered.html"), "w").write(html)
            except Exception as e:
                ev["errors"].append(f"render failed, using static HTML: {e}")
    if re.search(r"just a moment|verify you are human|attention required|cf-chl|datadome|perimeterx|incapsula", html[:6000], re.I) and len(html) < 40000:
        ev["blocked"] = "Looks like an anti-bot wall. Do not bypass: ask the user to supply rendered HTML or screenshots."
    open(os.path.join(out, "page.html"), "w").write(html)
    pg = Page(); pg.feed(html)
    J = lambda u: urllib.parse.urljoin(base, u)

    # meta
    meta = {}
    for m in pg.metas:
        k = m.get("property") or m.get("name")
        if k and m.get("content"): meta[k] = m["content"]
    ev["title"] = (re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I) or [None, ""])[1].strip()
    ev["meta"] = {k: v for k, v in meta.items() if k.startswith(("og:", "twitter:", "theme-color", "description", "application-name"))}

    # CSS: external sheets + inline, then mine colors, fonts, custom properties
    css = list(pg.styles)
    for l in pg.links:
        if "stylesheet" in (l.get("rel") or "") and l.get("href"):
            try: css.append(get(J(l["href"]), limit=MAX_BYTES["css"])[0])
            except Exception as e: ev["errors"].append(f"css {l['href']}: {e}")
    allcss = "\n".join(css)
    open(os.path.join(out, "css.txt"), "w").write(allcss[:2_000_000])
    # follow @import once
    for imp in re.findall(r"@import\s+(?:url\()?['\"]?([^'\")\s;]+)", allcss)[:5]:
        try: allcss += "\n" + get(J(imp), limit=MAX_BYTES["css"])[0]
        except Exception: pass
    counts = collections.Counter(c.lower() for c in re.findall(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", allcss))
    counts.update(m.lower() for m in re.findall(r"(?:rgb|hsl|oklch|oklab|lab|lch)a?\([^)]{3,40}\)", allcss))
    ev["color_frequency"] = counts.most_common(40)
    ev["css_variables"] = dict(list({k: v.strip() for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;}{]+)[;}]", allcss)}.items())[:150])
    ev["font_families"] = collections.Counter(
        f.strip().strip("'\"") for decl in re.findall(r"font-family\s*:\s*([^;}{]+)", allcss) for f in decl.split(",")[:1]).most_common(15)
    faces = re.findall(r"@font-face\s*{([^}]*)}", allcss)
    ev["font_faces"] = []
    for f in faces[:30]:
        fam = re.search(r"font-family\s*:\s*['\"]?([^;'\"]+)", f); wt = re.search(r"font-weight\s*:\s*([^;]+)", f)
        srcs = re.findall(r"url\(['\"]?([^'\")]+)['\"]?\)", f)
        ev["font_faces"].append({"family": fam and fam[1].strip(), "weight": wt and wt[1].strip(), "src": [J(s) for s in srcs if not s.startswith("data:")][:3]})
    ev["google_fonts_links"] = [l["href"] for l in pg.links if "fonts.googleapis.com" in (l.get("href") or "")]
    ev["radius_values"] = collections.Counter(re.findall(r"border-radius\s*:\s*([^;}{]+)", allcss)).most_common(6)
    ev["shadow_values"] = collections.Counter(re.findall(r"box-shadow\s*:\s*([^;}{]+)", allcss)).most_common(4)

    # fonts (self-hosted woff/woff2 only; skip huge)
    dl_fonts = []
    for ff in ev["font_faces"][:12]:
        for s in ff["src"][:1]:
            if re.search(r"\.(woff2?|ttf|otf)(\?|$)", s, re.I): dl_fonts.append(download(s, "fonts", "font", out) | {"family": ff["family"]})
    ev["fonts_downloaded"] = dl_fonts

    # manifest
    for l in pg.links:
        if "manifest" in (l.get("rel") or "") and l.get("href"):
            try: ev["manifest"] = json.loads(get(J(l["href"]))[0])
            except Exception as e: ev["errors"].append(f"manifest: {e}")

    # logos
    cands = []
    for l in pg.links:
        rel = (l.get("rel") or "").lower()
        if "icon" in rel and l.get("href"): cands.append(("icon:" + rel, J(l["href"])))
    for p in ("/favicon.ico", "/apple-touch-icon.png"): cands.append(("guess", urllib.parse.urljoin(base, p)))
    for i in pg.imgs:
        blob = " ".join(str(i.get(k, "")) for k in ("alt", "class", "id")).lower()
        if i.get("src") and (i["_in_header"] or "logo" in blob) and len([c for c in cands if c[0] == "img-logo"]) < 4:
            cands.append(("img-logo", J(i["src"])))
    seen, logos = set(), []
    for kind, u in cands:
        if u in seen or u.startswith("data:") or not u: continue
        seen.add(u); r = download(u, "logos", "image", out); r["kind"] = kind; logos.append(r)
    os.makedirs(os.path.join(out, "logos"), exist_ok=True)
    for n, s in enumerate([s for s in pg.svgs if s["in_header"]][:3] or pg.svgs[:1]):
        rel = f"logos/inline-svg-{n}.svg"
        m = s["markup"]
        vb = re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+) ([\d.]+)"', m)
        if vb: m = re.sub(r'(<svg[^>]*?)\s(?:width|height)="[^"]*"', r"\1", m, count=2); m = m.replace("<svg", f'<svg width="{vb[1]}" height="{vb[2]}"', 1)
        m = m if "xmlns" in m[:200] else m.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
        open(os.path.join(out, rel), "w").write(m); logos.append({"kind": "inline-svg", "file": rel, "bytes": len(m)})
    ev["logos"] = [l for l in logos if "file" in l]
    ev["logo_failures"] = [l for l in logos if "error" in l]

    # imagery: og/twitter, <img> (largest srcset), css background-image, <picture><source>
    img_urls = []
    for k in ("og:image", "twitter:image", "og:image:secure_url"):
        if meta.get(k): img_urls.append(("social", J(meta[k])))
    for u, w, h in sorted(rendered_imgs, key=lambda x: -x[1] * x[2]):  # largest rendered first
        img_urls.append(("rendered", u))
    for i in pg.imgs:
        if i["_in_header"] and "logo" in str(i).lower(): continue
        u = best_srcset(i.get("srcset") or i.get("data-srcset") or "", base) or i.get("src") or i.get("data-src")
        if u and not u.startswith("data:"):
            img_urls.append(("img", J(u) if not u.startswith("http") else u))
    for u in re.findall(r"url\(['\"]?([^'\")]+\.(?:jpe?g|png|webp|avif|gif|svg)[^'\")]*)['\"]?\)", html + allcss, re.I):
        if not u.startswith("data:"): img_urls.append(("css-bg", J(u)))
    seen, imagery = set(), []
    for kind, u in img_urls:
        if u in seen or len(imagery) >= args.max_images: continue
        seen.add(u)
        if re.search(r"(sprite|pixel|tracking|1x1|favicon|icon[-_/]|[-_]logo|logo[-_]|union|bg-?shape)", u, re.I): continue
        r = download(u, "imagery", "image", out)
        if "file" in r:
            r["kind"] = kind; r["dims"] = img_size(os.path.join(out, r["file"]))
            if r["bytes"] < 4000 and not r["file"].endswith(".svg"): os.remove(os.path.join(out, r["file"])); continue
            imagery.append(r)
    ev["imagery"] = imagery

    # videos
    vids, seenv = [], set()
    for v in pg.videos:
        for key in ("src", "poster"):
            if v.get(key):
                u = J(v[key])
                if u in seenv: continue
                seenv.add(u)
                if key == "poster": r = download(u, "imagery", "image", out); r["kind"] = "video-poster"
                elif re.search(r"\.(mp4|webm|mov)(\?|$)", u, re.I): r = download(u, "videos", "video", out); r["kind"] = "video"
                else: continue
                vids.append(r)
    for u in rendered_vids:
        if u not in seenv and re.search(r"\.(mp4|webm|mov)(\?|$)", u, re.I):
            seenv.add(u); vids.append(download(u, "videos", "video", out) | {"kind": "video"})
    for u in re.findall(r"https?://[^\s\"'<>]+\.(?:mp4|webm)(?:\?[^\s\"'<>]*)?", html)[:4]:
        if u not in seenv: seenv.add(u); vids.append(download(u, "videos", "video", out) | {"kind": "video"})
    ev["embeds"] = re.findall(r"https?://(?:www\.)?(?:youtube\.com/embed|player\.vimeo\.com/video)/[\w-]+", html)[:5]
    ev["videos"] = vids

    # copy for voice
    ev["copy"] = {k: list(dict.fromkeys(v))[:25] for k, v in pg.text.items() if k in ("h1", "h2", "h3", "p", "button")}
    with open(os.path.join(out, "evidence.json"), "w") as f: json.dump(ev, f, indent=2, default=str)
    print(f"wrote {out}/evidence.json: {len(ev['logos'])} logos, {len(imagery)} images, {len([v for v in vids if 'file' in v])} videos, {len(dl_fonts)} fonts")


if __name__ == "__main__":
    main()
