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

# WGS84 — canonical council towns (approx. city centres)
CITIES = [
    ("Belfast", "#0072B2", 54.5973, -5.9301),
    ("Derry", "#009E73", 54.9966, -7.3086),
    ("Newry", "#E69F00", 54.1784, -6.3413),
    ("Lisburn", "#CC79A7", 54.5142, -6.0427),
    ("Armagh", "#D55E00", 54.3503, -6.6528),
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
    data = json.loads(GEO.read_text(encoding="utf-8"))
    return [(float(lon), float(lat)) for lon, lat in data["coordinates"]]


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


def _bokeh(layer: Image.Image, w: int, h: int, rng: random.Random) -> None:
    draw = ImageDraw.Draw(layer)
    for _ in range(120):
        x, y = rng.randint(0, w), rng.randint(0, h)
        rad = rng.randint(2, 9)
        tone = (255, 250, 245, rng.randint(6, 22)) if rng.random() > 0.4 else (201, 162, 39, rng.randint(8, 24))
        draw.ellipse((x - rad, y - rad, x + rad, y + rad), fill=tone)


def _snow(layer: Image.Image, w: int, h: int, rng: random.Random) -> None:
    draw = ImageDraw.Draw(layer)
    for _ in range(180):
        x, y = rng.randint(0, w), rng.randint(0, h)
        r = rng.randint(1, 2)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rng.randint(50, 140)))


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
    lons = [p[0] for p in outline]
    lats = [p[1] for p in outline]
    bounds = (min(lons), max(lons), min(lats), max(lats))

    map_w, map_h = int(rw * 0.34), int(rh * 0.70)
    ox, oy = int(rw * 0.07), int(rh * 0.15)
    poly = [_project(lon, lat, bounds, ox, oy, map_w, map_h) for lon, lat in outline]

    draw = ImageDraw.Draw(base)
    draw.polygon(poly, fill=(26, 42, 78, 200), outline=(201, 162, 39, 160))

    # Garland along map top edge
    garland = [poly[i] for i in range(0, len(poly), max(1, len(poly) // 24))]
    for i in range(len(garland) - 1):
        draw.line((*garland[i], *garland[i + 1]), fill=(201, 162, 39, 90), width=2)
        draw.ellipse(
            (garland[i][0] - 4, garland[i][1] - 4, garland[i][0] + 4, garland[i][1] + 4),
            fill=(255, 255, 255, 120),
        )

    for name, colour, lat, lon in CITIES:
        cx, cy = _project(lon, lat, bounds, ox, oy, map_w, map_h)
        rgb = _hex_rgb(colour)
        for glow, alpha in ((22, 35), (14, 70), (8, 180)):
            draw.ellipse((cx - glow, cy - glow, cx + glow, cy + glow), fill=(*rgb, alpha))
        draw.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(*rgb, 255))

    title_font = _font("LibreBaskerville-Bold.ttf", 108)
    sub_font = _font("Inter-Regular.ttf", 40)
    title = "NI Yuletide Pulse"
    subtitle = "Open signals · five councils · honest trend estimates"
    tcx = int(rw * 0.54)
    tw = draw.textlength(title, font=title_font)
    draw.text((tcx - tw / 2, int(rh * 0.20)), title, font=title_font, fill=(250, 250, 252))
    sw = draw.textlength(subtitle, font=sub_font)
    draw.text((tcx - sw / 2, int(rh * 0.34)), subtitle, font=sub_font, fill=(203, 213, 225))

    chip_font = _font("Inter-Regular.ttf", 30)
    chip_w, chip_h, gap = 200, 58, 24
    total_w = 5 * chip_w + 4 * gap
    x0 = tcx - total_w // 2
    chip_y = int(rh * 0.48)
    for i, (name, colour, *_rest) in enumerate(CITIES):
        bx = x0 + i * (chip_w + gap)
        rgb = _hex_rgb(colour)
        draw.rounded_rectangle((bx, chip_y, bx + chip_w, chip_y + chip_h), radius=18, fill=rgb)
        tw = draw.textlength(name, font=chip_font)
        draw.text((bx + (chip_w - tw) / 2, chip_y + 14), name, font=chip_font, fill=(255, 255, 255))

    attr_font = _font("Inter-Regular.ttf", 22)
    draw.text(
        (ox, rh - 48),
        "Map: GADM 4.1 NI boundary (simplified) · see assets/geo/GEO_LICENSE.md",
        font=attr_font,
        fill=(148, 163, 184),
    )

    star_x, star_y = tcx, int(rh * 0.10)
    star = ImageDraw.Draw(base)
    for ang in range(0, 360, 72):
        rad = math.radians(ang)
        star.line(
            (star_x, star_y, star_x + int(22 * math.cos(rad)), star_y + int(22 * math.sin(rad))),
            fill=(201, 162, 39, 220),
            width=2,
        )

    snow = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    _snow(snow, rw, rh, rng)
    base = Image.alpha_composite(base, snow)

    out = base.resize((1600, 500), Image.Resampling.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.convert("RGB").save(OUT, format="PNG", optimize=True)
    kb = OUT.stat().st_size / 1024
    print(f"Wrote {OUT} ({kb:.1f} KiB)")


if __name__ == "__main__":
    main()