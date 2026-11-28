#!/usr/bin/env python3
"""Generate assets/hero-ni-yuletide-pulse.png — 2× render, downscale to 1600×500."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "assets" / "hero-ni-yuletide-pulse.png"
FONT_DIR = REPO / "assets" / "fonts"
GEO = REPO / "assets" / "geo" / "ni-outline.json"

CITIES = [
    ("Belfast", "#0072B2", 54.5973, -5.9301, (8, -10)),
    ("Derry", "#009E73", 54.9966, -7.3086, (-52, -6)),
    ("Newry", "#E69F00", 54.1784, -6.3413, (6, 12)),
    ("Lisburn", "#CC79A7", 54.5142, -6.0427, (10, -12)),
    ("Armagh", "#D55E00", 54.3503, -6.6528, (-46, 8)),
]


def _hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _lerp(a: int, b: int, t: float) -> int:
    return int(a + (b - a) * t)


def _gradient(img: Image.Image) -> None:
    w, h = img.size
    px = img.load()
    top, bottom = (4, 12, 32), (15, 30, 68)
    for y in range(h):
        t = y / max(h - 1, 1)
        for x in range(w):
            px[x, y] = (
                _lerp(top[0], bottom[0], t),
                _lerp(top[1], bottom[1], t),
                _lerp(top[2], bottom[2], t),
                255,
            )


def _load_outline() -> list[tuple[float, float]]:
    return [
        (float(lon), float(lat))
        for lon, lat in json.loads(GEO.read_text(encoding="utf-8"))["coordinates"]
    ]


def _project(
    lon: float,
    lat: float,
    bounds: tuple[float, float, float, float],
    ox: int,
    oy: int,
    mw: int,
    mh: int,
) -> tuple[int, int]:
    lon_min, lon_max, lat_min, lat_max = bounds
    x = ox + int((lon - lon_min) / (lon_max - lon_min) * mw)
    y = oy + int((lat_max - lat) / (lat_max - lat_min) * mh)
    return x, y


def _coast_glow(base: Image.Image, poly: list[tuple[int, int]]) -> None:
    glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.polygon(poly, fill=(201, 162, 39, 95))
    gdraw.line(poly + [poly[0]], fill=(255, 240, 210, 120), width=4)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=6))
    base.alpha_composite(glow)


def _bokeh(layer: Image.Image, w: int, h: int, rng: random.Random) -> None:
    draw = ImageDraw.Draw(layer)
    for _ in range(90):
        x, y = rng.randint(0, w), rng.randint(0, h)
        rad = rng.randint(2, 7)
        tone = (255, 252, 248, rng.randint(5, 18)) if rng.random() > 0.35 else (201, 162, 39, rng.randint(6, 20))
        draw.ellipse((x - rad, y - rad, x + rad, y + rad), fill=tone)


def _snow(layer: Image.Image, w: int, h: int, rng: random.Random) -> None:
    draw = ImageDraw.Draw(layer)
    for _ in range(150):
        x, y = rng.randint(0, w), rng.randint(0, h)
        r = rng.randint(1, 2)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rng.randint(50, 130)))


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size=size)


def main() -> None:
    rw, rh = 3200, 1000
    rng = random.Random(20261128)
    base = Image.new("RGBA", (rw, rh), (0, 0, 0, 255))
    _gradient(base)

    bokeh = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    _bokeh(bokeh, rw, rh, rng)
    base = Image.alpha_composite(base, bokeh)

    outline = _load_outline()
    lons, lats = [p[0] for p in outline], [p[1] for p in outline]
    bounds = (min(lons), max(lons), min(lats), max(lats))

    map_w, map_h = int(rw * 0.26), int(rh * 0.62)
    ox, oy = int(rw * 0.04), int(rh * 0.18)
    poly = [_project(lon, lat, bounds, ox, oy, map_w, map_h) for lon, lat in outline]

    _coast_glow(base, poly)
    draw = ImageDraw.Draw(base)
    draw.polygon(poly, fill=(26, 42, 78, 210), outline=(201, 162, 39, 140))

    label_font = _font("Inter-Regular.ttf", 22)
    for name, colour, lat, lon, (lx, ly) in CITIES:
        cx, cy = _project(lon, lat, bounds, ox, oy, map_w, map_h)
        rgb = _hex_rgb(colour)
        for glow, alpha in ((20, 30), (12, 65), (7, 160)):
            draw.ellipse((cx - glow, cy - glow, cx + glow, cy + glow), fill=(*rgb, alpha))
        draw.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(*rgb, 255))
        draw.text((cx + lx, cy + ly), name, font=label_font, fill=(248, 250, 252))

    # Right-hand editorial block (clears map on the left)
    block_x = int(rw * 0.36)
    title_font = _font("LibreBaskerville-Bold.ttf", 104)
    sub_font = _font("Inter-Regular.ttf", 38)
    title = "NI Yuletide Pulse"
    subtitle = "Open signals · five councils · honest trend estimates"
    draw.text((block_x, int(rh * 0.18)), title, font=title_font, fill=(250, 250, 252))
    draw.text((block_x, int(rh * 0.33)), subtitle, font=sub_font, fill=(203, 213, 225))

    chip_font = _font("Inter-Regular.ttf", 28)
    chip_w, chip_h, gap = 168, 54, 14
    chip_y = int(rh * 0.46)
    chips_w = 5 * chip_w + 4 * gap
    chips_x0 = block_x + max(0, (int(rw * 0.58) - block_x - chips_w) // 2)
    for i, (name, colour, *_rest) in enumerate(CITIES):
        bx = chips_x0 + i * (chip_w + gap)
        rgb = _hex_rgb(colour)
        draw.rounded_rectangle((bx, chip_y, bx + chip_w, chip_y + chip_h), radius=16, fill=rgb)
        tw = draw.textlength(name, font=chip_font)
        draw.text((bx + (chip_w - tw) / 2, chip_y + 12), name, font=chip_font, fill=(255, 255, 255))

    attr_font = _font("Inter-Regular.ttf", 20)
    draw.text(
        (block_x, rh - 52),
        "Map: Natural Earth 1:10m Admin 1 (public domain) · assets/geo/GEO_LICENSE.md",
        font=attr_font,
        fill=(148, 163, 184),
    )

    star_x, star_y = block_x, int(rh * 0.08)
    for ang in range(0, 360, 72):
        rad = math.radians(ang)
        draw.line(
            (star_x, star_y, star_x + int(20 * math.cos(rad)), star_y + int(20 * math.sin(rad))),
            fill=(201, 162, 39, 210),
            width=2,
        )

    snow = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    _snow(snow, rw, rh, rng)
    base = Image.alpha_composite(base, snow)

    out = base.resize((1600, 500), Image.Resampling.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.convert("RGB").save(OUT, format="PNG", optimize=True)
    print(f"Wrote {OUT} ({OUT.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()