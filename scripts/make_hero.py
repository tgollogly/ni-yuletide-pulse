#!/usr/bin/env python3
"""Generate assets/hero-ni-yuletide-pulse-v2026xmas.png — 2× render, downscale to 1600×500."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "assets" / "hero-ni-yuletide-pulse-v2026xmas.png"
FONT_DIR = REPO / "assets" / "fonts"
GEO = REPO / "assets" / "geo" / "ni-outline.json"

GOLD = (201, 162, 39)
GOLD_BRIGHT = (232, 196, 90)

GIFTS: list[tuple[str, str, bool]] = [
    ("Board Games", "#E69F00", True),
    ("Local Experience\nVoucher", "#CC79A7", False),
    ("Insulated\nThermal Mug", "#009E73", False),
    ("Craft Gin\nGift Set", "#D55E00", False),
    ("Smart Home\nSpeaker", "#0072B2", False),
    ("Kids STEM Kit", "#56B4E9", False),
]

LIGHT_COLORS = [
    (232, 196, 90),   # gold
    (196, 58, 58),    # red
    (52, 140, 86),    # green
]


def _hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _lerp(a: int, b: int, t: float) -> int:
    return int(a + (b - a) * t)


def _midnight_gradient(img: Image.Image) -> None:
    w, h = img.size
    px = img.load()
    top, bottom = (2, 6, 18), (10, 18, 42)
    for y in range(h):
        t = y / max(h - 1, 1)
        for x in range(w):
            px[x, y] = (
                _lerp(top[0], bottom[0], t),
                _lerp(top[1], bottom[1], t),
                _lerp(top[2], bottom[2], t),
                255,
            )


def _starfield(layer: Image.Image, w: int, h: int, rng: random.Random) -> None:
    draw = ImageDraw.Draw(layer)
    for _ in range(220):
        x, y = rng.randint(0, w), rng.randint(0, int(h * 0.92))
        r = rng.choice((1, 1, 2))
        a = rng.randint(35, 120)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))


def _snow(layer: Image.Image, w: int, h: int, rng: random.Random) -> None:
    draw = ImageDraw.Draw(layer)
    for _ in range(180):
        x, y = rng.randint(0, w), rng.randint(0, h)
        r = rng.randint(1, 3)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rng.randint(40, 150)))


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size=size)


def _fairy_lights(base: Image.Image, w: int, h: int) -> None:
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    wire_y = int(h * 0.055)
    span = int(w * 0.94)
    x0 = (w - span) // 2
    n_bulbs = 28
    xs = [x0 + int(i * span / (n_bulbs - 1)) for i in range(n_bulbs)]
    sag = [wire_y + int(8 * math.sin(i / 2.2)) for i in range(n_bulbs)]
    gdraw.line(list(zip(xs, sag, strict=True)), fill=(120, 100, 70, 180), width=3)
    draw = ImageDraw.Draw(glow)
    for i, (x, y) in enumerate(zip(xs, sag, strict=True)):
        rgb = LIGHT_COLORS[i % 3]
        for rad, alpha in ((18, 40), (12, 90), (7, 255)):
            draw.ellipse((x - rad, y - rad + 10, x + rad, y + rad + 10), fill=(*rgb, alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=2))
    base.alpha_composite(glow)
    sharp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(sharp)
    for i, (x, y) in enumerate(zip(xs, sag, strict=True)):
        rgb = LIGHT_COLORS[i % 3]
        sdraw.ellipse((x - 5, y + 6, x + 5, y + 16), fill=(*rgb, 255))
    base.alpha_composite(sharp)


def _holly_corner(draw: ImageDraw.ImageDraw, cx: int, cy: int, flip_x: bool = False) -> None:
    dir_x = -1 if flip_x else 1
    for dx, dy, col in (
        (0, 0, (22, 72, 48)),
        (22 * dir_x, 8, (28, 92, 58)),
        (38 * dir_x, -4, (22, 72, 48)),
        (48 * dir_x, 14, (28, 92, 58)),
    ):
        draw.ellipse((cx + dx - 14, cy + dy - 6, cx + dx + 14, cy + dy + 6), fill=col)
    for i in range(5):
        bx = cx + (12 + i * 11) * dir_x
        by = cy + 18 + (i % 2) * 6
        draw.ellipse((bx - 5, by - 5, bx + 5, by + 5), fill=(180, 32, 48))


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


def _draw_ni_outline(base: Image.Image, ox: int, oy: int, mw: int, mh: int) -> None:
    outline = _load_outline()
    lons, lats = [p[0] for p in outline], [p[1] for p in outline]
    bounds = (min(lons), max(lons), min(lats), max(lats))
    poly = [_project(lon, lat, bounds, ox, oy, mw, mh) for lon, lat in outline]
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.polygon(poly, outline=(*GOLD, 200), fill=(20, 35, 65, 120))
    glow = layer.copy()
    glow = glow.filter(ImageFilter.GaussianBlur(radius=3))
    base.alpha_composite(glow)
    base.alpha_composite(layer)


def _draw_gift(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int, colour: str, star: bool = False) -> None:
    rgb = _hex_rgb(colour)
    w, h = size, int(size * 0.85)
    x0, y0 = cx - w // 2, cy - h // 2
    draw.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=10, fill=rgb, outline=(255, 255, 255, 80), width=2)
    draw.rectangle((cx - 6, y0, cx + 6, y0 + h), fill=(255, 255, 255, 90))
    draw.rectangle((x0, cy - 5, x0 + w, cy + 5), fill=(255, 255, 255, 90))
    draw.ellipse((cx - 14, y0 - 12, cx - 2, y0), fill=(255, 255, 255, 200))
    draw.ellipse((cx + 2, y0 - 12, cx + 14, y0), fill=(255, 255, 255, 200))
    if star:
        sy = y0 - 20
        outer, inner = 16, 7
        pts: list[tuple[int, int]] = []
        for k in range(10):
            ang = math.radians(-90 + k * 36)
            rad = outer if k % 2 == 0 else inner
            pts.append((cx + int(rad * math.cos(ang)), sy + int(rad * math.sin(ang))))
        draw.polygon(pts, fill=GOLD_BRIGHT, outline=(255, 255, 255, 180))


def _title_with_glow(base: Image.Image, text: str, x: int, y: int, font: ImageFont.FreeTypeFont) -> None:
    glow_layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_layer)
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        gdraw.text((x + dx, y + dy), text, font=font, fill=(*GOLD, 120))
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=4))
    base.alpha_composite(glow_layer)
    draw = ImageDraw.Draw(base)
    draw.text((x, y), text, font=font, fill=GOLD_BRIGHT)


def main() -> None:
    rw, rh = 3200, 1000
    rng = random.Random(20261128)
    base = Image.new("RGBA", (rw, rh), (0, 0, 0, 255))
    _midnight_gradient(base)

    stars = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    _starfield(stars, rw, rh, rng)
    base = Image.alpha_composite(base, stars)

    _fairy_lights(base, rw, rh)
    draw = ImageDraw.Draw(base)
    _holly_corner(draw, 80, 70, flip_x=False)
    _holly_corner(draw, rw - 80, 70, flip_x=True)

    # Small gold NI outline (left)
    _draw_ni_outline(base, ox=int(rw * 0.04), oy=int(rh * 0.38), mw=int(rw * 0.17), mh=int(rh * 0.42))

    title_font = _font("LibreBaskerville-Bold.ttf", 118)
    sub_font = _font("Inter-Regular.ttf", 40)
    title = "NI Yuletide Pulse"
    subtitle = "Christmas 2026 gift signals · Northern Ireland"
    tw = title_font.getlength(title)
    tx = (rw - tw) // 2
    ty = int(rh * 0.20)
    _title_with_glow(base, title, tx, ty, title_font)
    draw = ImageDraw.Draw(base)
    sw = draw.textlength(subtitle, font=sub_font)
    draw.text(((rw - sw) // 2, int(rh * 0.35)), subtitle, font=sub_font, fill=(248, 250, 252))

    gift_y = int(rh * 0.58)
    label_font = _font("Inter-Regular.ttf", 22)
    n = len(GIFTS)
    margin_x = int(rw * 0.22)
    step = (rw - 2 * margin_x) // (n - 1)
    for i, (label, colour, star) in enumerate(GIFTS):
        cx = margin_x + i * step if n > 1 else rw // 2
        _draw_gift(draw, cx, gift_y, 72, colour, star=star)
        lines = label.split("\n")
        lh = 26
        for j, line in enumerate(lines):
            lw = draw.textlength(line, font=label_font)
            draw.text((cx - lw / 2, gift_y + 52 + j * lh), line, font=label_font, fill=(226, 232, 240))

    attr_font = _font("Inter-Regular.ttf", 18)
    credit = "Natural Earth 1:10m Admin 1 (public domain) · assets/geo/GEO_LICENSE.md"
    cw = draw.textlength(credit, font=attr_font)
    draw.text(((rw - cw) // 2, rh - 42), credit, font=attr_font, fill=(148, 163, 184))

    snow = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    _snow(snow, rw, rh, rng)
    base = Image.alpha_composite(base, snow)

    out = base.resize((1600, 500), Image.Resampling.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.convert("RGB").save(OUT, format="PNG", optimize=True)
    print(f"Wrote {OUT} ({OUT.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()