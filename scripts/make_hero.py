#!/usr/bin/env python3
"""Generate assets/hero-ni-yuletide-pulse.png — 2× render, downscale to 1600×500."""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "assets" / "hero-ni-yuletide-pulse.png"
FONT_DIR = REPO / "assets" / "fonts"

CITIES = [
    ("Belfast", "#0072B2", (0.58, 0.38)),
    ("Derry", "#009E73", (0.32, 0.28)),
    ("Newry", "#E69F00", (0.48, 0.72)),
    ("Lisburn", "#CC79A7", (0.54, 0.48)),
    ("Armagh", "#D55E00", (0.42, 0.55)),
]

NI_SILHOUETTE = [
    (0.25, 0.22),
    (0.62, 0.12),
    (0.78, 0.18),
    (0.72, 0.38),
    (0.68, 0.55),
    (0.62, 0.78),
    (0.45, 0.86),
    (0.28, 0.74),
    (0.20, 0.52),
    (0.22, 0.32),
]


def _hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _lerp(a: int, b: int, t: float) -> int:
    return int(a + (b - a) * t)


def _gradient(img: Image.Image) -> None:
    w, h = img.size
    px = img.load()
    top = (4, 12, 32)
    bottom = (15, 30, 68)
    for y in range(h):
        t = y / max(h - 1, 1)
        for x in range(w):
            r = _lerp(top[0], bottom[0], t)
            g = _lerp(top[1], bottom[1], t)
            b = _lerp(top[2], bottom[2], t)
            px[x, y] = (r, g, b, 255)


def _bokeh(layer: Image.Image, w: int, h: int, rng: random.Random) -> None:
    draw = ImageDraw.Draw(layer)
    for _ in range(55):
        x, y = rng.randint(0, w), rng.randint(0, h)
        rad = rng.randint(12, 44)
        gold = (201, 162, 39, rng.randint(12, 38))
        draw.ellipse((x - rad, y - rad, x + rad, y + rad), fill=gold)


def _snow(layer: Image.Image, w: int, h: int, rng: random.Random) -> None:
    draw = ImageDraw.Draw(layer)
    for _ in range(220):
        x, y = rng.randint(0, w), rng.randint(0, h)
        r = rng.randint(1, 3)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rng.randint(40, 160)))


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONT_DIR / name
    return ImageFont.truetype(str(path), size=size)


def main() -> None:
    rw, rh = 3200, 1000
    rng = random.Random(20261128)
    base = Image.new("RGBA", (rw, rh), (0, 0, 0, 255))
    _gradient(base)

    bokeh = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    _bokeh(bokeh, rw, rh, rng)
    base = Image.alpha_composite(base, bokeh)

    draw = ImageDraw.Draw(base)
    map_w, map_h = int(rw * 0.36), int(rh * 0.72)
    ox, oy = int(rw * 0.08), int(rh * 0.14)
    poly = [(ox + int(x * map_w), oy + int(y * map_h)) for x, y in NI_SILHOUETTE]
    draw.polygon(poly, fill=(30, 48, 90, 180), outline=(201, 162, 39, 120))

    for name, colour, (nx, ny) in CITIES:
        cx = ox + int(nx * map_w)
        cy = oy + int(ny * map_h)
        rgb = _hex_rgb(colour)
        for glow in (36, 24, 14):
            alpha = 40 if glow > 20 else 110
            draw.ellipse((cx - glow, cy - glow, cx + glow, cy + glow), fill=(*rgb, alpha))
        draw.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(*rgb, 255))
        draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(255, 255, 255, 200))
        label_font = _font("Inter-Regular.ttf", 28)
        tw = draw.textlength(name, font=label_font)
        draw.text((cx - tw / 2, cy + 16), name, font=label_font, fill=(248, 250, 252))

    title_font = _font("LibreBaskerville-Bold.ttf", 108)
    sub_font = _font("Inter-Regular.ttf", 42)
    title = "NI Yuletide Pulse"
    subtitle = "Open signals · five councils · honest trend estimates"
    tw = draw.textlength(title, font=title_font)
    draw.text((rw * 0.52 - tw / 2, rh * 0.22), title, font=title_font, fill=(250, 250, 252))
    sw = draw.textlength(subtitle, font=sub_font)
    draw.text((rw * 0.52 - sw / 2, rh * 0.37), subtitle, font=sub_font, fill=(203, 213, 225))

    for i, (name, colour, _) in enumerate(CITIES):
        bx = int(rw * 0.50 + i * 140)
        by = int(rh * 0.76)
        rgb = _hex_rgb(colour)
        draw.rounded_rectangle((bx, by, bx + 118, by + 52), radius=16, fill=rgb)
        cf = _font("Inter-Regular.ttf", 26)
        tw = draw.textlength(name, font=cf)
        draw.text((bx + (118 - tw) / 2, by + 12), name, font=cf, fill=(255, 255, 255))

    snow = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    _snow(snow, rw, rh, rng)
    base = Image.alpha_composite(base, snow)

    star_x, star_y = int(rw * 0.52), int(rh * 0.12)
    star = ImageDraw.Draw(base)
    for ang in range(0, 360, 72):
        rad = math.radians(ang)
        star.line(
            (star_x, star_y, star_x + int(28 * math.cos(rad)), star_y + int(28 * math.sin(rad))),
            fill=(201, 162, 39, 200),
            width=3,
        )

    out = base.filter(ImageFilter.GaussianBlur(radius=0.4)).resize((1600, 500), Image.Resampling.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.convert("RGB").save(OUT, format="PNG", optimize=True)
    kb = OUT.stat().st_size / 1024
    print(f"Wrote {OUT} ({kb:.1f} KiB)")
    if kb > 400:
        raise SystemExit(f"Hero exceeds 400 KiB ({kb:.1f})")


if __name__ == "__main__":
    main()