"""Finishing layer: one transparent overlay PNG per shot, laid over its clip by assemble.

  - supers: the shot's overlay_text in the brand's display font, in whichever brand palette colour
    reads best against the frame behind it
  - composited UI: brand assets the shot's `finishing` note asks to composite (a real UI screenshot),
    as a floating window with rounded corners and a soft shadow
  - end card: the brand's own logo file under the end line

Never asks a model for type or UI (whats-good section 10).
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat

from .contracts import Asset, EnhancedBrief, Shot


def overlay(shot: Shot, enhanced: EnhancedBrief | None, size: tuple[int, int], background: Path | None,
            out: Path) -> tuple[Path, list[str]] | None:
    """Render the shot's overlay to `out`. Returns (path, what was placed), or None if nothing."""
    assets = enhanced.assets if enhanced else []
    ui = [a for a in composited(shot, assets) if a.kind not in ("logo", "video")]
    logo = _logo(shot, assets) if shot.purpose == "endcard" else None
    text = (shot.overlay_text or "").strip()
    if not (ui or logo or text):
        return None
    W, H = size
    m = int(0.07 * W)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    bg = _background(background, size)
    work = out.parent / "assets"
    placed = []

    ui_img = next((im for a in ui if (im := _asset_image(a, work))), None)
    if ui_img:
        ww = int(W * (0.46 if text else 0.56))
        win = _window(ui_img, ww)
        x, y = W - m - win.width + 24, (H - win.height) // 2  # +24: shadow padding
        canvas.alpha_composite(win, (max(0, x), max(0, y)))
        placed.append(f"ui:{ui[0].id}")

    logo_img = _asset_image(logo, work) if logo else None
    if text or logo_img:
        palette = (enhanced.brand_kit.palette if enhanced else []) or ["#111111", "#fafafa"]
        endcard = shot.purpose == "endcard"
        font = _font(enhanced, int(H * (0.066 if endcard else 0.056)))
        max_w = int(W * (0.44 if ui_img else 0.72))
        lines = _wrap(text, font, max_w) if text else []
        lh = int(font.size * 1.12)
        block_h = lh * len(lines)
        logo_h = int(H * 0.06)
        if logo_img:
            logo_img = logo_img.resize((max(1, int(logo_img.width * logo_h / logo_img.height)), logo_h))
            block_h += (int(lh * 0.6) if lines else 0) + logo_h
        top = (H - block_h) // 2 if endcard else H - m - block_h
        region = (m, top, m + max_w, top + block_h)
        colour = _readable(palette, bg.crop(region) if bg else None)
        d = ImageDraw.Draw(canvas)
        for i, line in enumerate(lines):
            d.text((m, top + i * lh), line, font=font, fill=colour)
        if lines:
            placed.append("super")
        if logo_img:
            canvas.alpha_composite(_tint(logo_img, colour), (m, top + block_h - logo_h))
            placed.append(f"logo:{logo.id}")
    if not placed:
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    return out, placed


def composited(shot: Shot, assets: list[Asset]) -> list[Asset]:
    """Assets the shot's finishing note asks to composite in, by id."""
    f = shot.finishing or ""
    return [a for a in assets if a.id in f] if "composit" in f.lower() else []


def _logo(shot: Shot, assets: list[Asset]) -> Asset | None:
    logos = [a for a in assets if a.kind == "logo" and a.owner == "brand"]
    named = [a for a in logos if a.id in (shot.finishing or "") or a.id in shot.reference_asset_ids]
    # ponytail: prefer the named one, then anything called a wordmark, then the first logo
    return next(iter(named + [a for a in logos if "wordmark" in a.id] + logos), None)


def _asset_image(asset: Asset, work: Path) -> Image.Image | None:
    src = Path(asset.local_path) if asset.local_path and Path(asset.local_path).is_file() else None
    if src is None:
        url = asset.fal_url or (asset.uri if asset.uri.startswith("http") else None)
        if not url:
            return None
        import httpx
        try:
            r = httpx.get(url, headers={"User-Agent": "Mozilla/5.0"}, follow_redirects=True, timeout=30)
            r.raise_for_status()
        except httpx.HTTPError:
            return None
        src = work / f"{asset.id}{Path(url.split('?')[0]).suffix.lower() or '.img'}"
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_bytes(r.content)
    if src.suffix.lower() == ".svg":
        png = work / f"{asset.id}.png"
        png.parent.mkdir(parents=True, exist_ok=True)
        ok = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-frames:v", "1",
                             "-vf", "scale=1600:-2", str(png)], capture_output=True).returncode == 0
        if not ok:
            return None  # ffmpeg built without librsvg: caller falls back to another asset or skips
        src = png
    try:
        return Image.open(src).convert("RGBA")
    except OSError:
        return None


def _window(img: Image.Image, width: int, radius: int = 14, pad: int = 24) -> Image.Image:
    """Screenshot as a floating window: rounded corners, soft layered shadow (brand-neutral)."""
    img = img.resize((width, max(1, int(img.height * width / img.width))))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *img.size), radius=radius, fill=255)
    out = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new("RGBA", out.size, (0, 0, 0, 0))
    shadow.paste((15, 15, 15, 90), (pad, pad + 9), mask)
    out.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14)))
    img.putalpha(mask)
    out.alpha_composite(img, (pad, pad))
    return out


def _font(enhanced: EnhancedBrief | None, px: int) -> ImageFont.FreeTypeFont:
    """Brand display font from the kit if Pillow can read it, else a system serif, else Pillow's own."""
    files: list[Path] = []
    if enhanced and enhanced.brandkit_dir and (fonts := Path(enhanced.brandkit_dir) / "fonts").is_dir():
        display = (enhanced.brand_kit.typography or [""])[0].lower()
        family = display.split(":", 1)[-1].strip().split(" ")[0].strip(",(")
        all_fonts = sorted(p for p in fonts.iterdir() if "mono" not in p.name.lower())
        files += [p for p in all_fonts if family and family in p.name.lower()] + all_fonts
    if shutil.which("fc-match"):
        f = subprocess.run(["fc-match", "-f", "%{file}", "serif"], capture_output=True, text=True).stdout
        files.append(Path(f))
    files += [Path("/System/Library/Fonts/Supplemental/Georgia.ttf"),
              Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf")]
    for p in files:
        try:
            return ImageFont.truetype(str(p), px)
        except OSError:
            continue
    return ImageFont.load_default(px)


def _wrap(text: str, font, max_w: int) -> list[str]:
    lines = []
    for para in text.splitlines():
        line = ""
        for word in para.split():
            trial = f"{line} {word}".strip()
            if line and font.getlength(trial) > max_w:
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
    return lines


def _background(path: Path | None, size: tuple[int, int]) -> Image.Image | None:
    try:
        return Image.open(path).convert("RGB").resize(size) if path and path.is_file() else None
    except OSError:
        return None


def _hex(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _lum(rgb) -> float:
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _readable(palette: list[str], region: Image.Image | None) -> tuple[int, int, int, int]:
    """The brand palette colour with the best WCAG contrast against the frame behind the type."""
    bg = tuple(int(v) for v in ImageStat.Stat(region).mean) if region else (128, 128, 128)
    lb = _lum(bg)
    cols = [_hex(c) for c in palette if len(c.lstrip("#")) == 6]
    best = max(cols, key=lambda c: (max(_lum(c), lb) + 0.05) / (min(_lum(c), lb) + 0.05))
    return (*best, 255)


def _tint(img: Image.Image, colour) -> Image.Image:
    """Recolour a single-colour logo with transparency to the type colour; leave opaque art alone."""
    alpha = img.getchannel("A")
    if alpha.getextrema()[0] > 250:
        return img
    solid = Image.new("RGBA", img.size, colour)
    solid.putalpha(alpha)
    return solid
