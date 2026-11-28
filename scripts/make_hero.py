#!/usr/bin/env python3
"""Generate assets/hero-ni-yuletide-pulse.png (festive banner, ~1600x500)."""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "assets" / "hero-ni-yuletide-pulse.png"

NAVY = (8, 18, 40)
WHITE = (255, 255, 255)
CITIES = [
    ("Belfast", "#0EA5E9"),
    ("Derry", "#10B981"),
    ("Newry", "#F59E0B"),
    ("Lisburn", "#6366F1"),
    ("Armagh", "#F43F5E"),
]


def _hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _snowflakes(draw: ImageDraw.ImageDraw, w: int, h: int, rng: random.Random) -> None:
    for _ in range(140):
        x = rng.randint(0, w - 1)
        y = rng.randint(0, h - 1)
        r = rng.randint(1, 3)
        alpha = rng.randint(40, 180)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, alpha))


def _string_lights(draw: ImageDraw.ImageDraw, y: int, w: int, rng: random.Random) -> None:
    bulb_colors = [_hex_rgb(c[1]) for c in CITIES] + [(255, 221, 160), (220, 38, 38)]
    step = 48
    for x in range(24, w - 24, step):
        col = bulb_colors[rng.randint(0, len(bulb_colors) - 1)]
        draw.line((x, 42, x + step, y + 8), fill=(80, 90, 110), width=2)
        bx, by = x + step // 2, y + 10
        draw.ellipse((bx - 7, by - 10, bx + 7, by + 6), fill=(*col, 200))
        draw.ellipse((bx - 3, by - 6, bx + 3, by + 2), fill=(255, 255, 255, 80))


def _draw_simple_tree(draw: ImageDraw.ImageDraw, cx: int, base_y: int) -> None:
    """Minimal stylised tree (portfolio-safe, not clipart)."""
    draw.polygon([(cx, base_y - 52), (cx - 22, base_y - 18), (cx + 22, base_y - 18)], fill=(22, 101, 52))
    draw.polygon([(cx, base_y - 38), (cx - 18, base_y - 10), (cx + 18, base_y - 10)], fill=(34, 139, 70))
    draw.rectangle((cx - 6, base_y - 10, cx + 6, base_y + 4), fill=(120, 83, 48))
    draw.ellipse((cx - 2, base_y - 48, cx + 2, base_y - 44), fill=(250, 204, 21))


def _draw_holly(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    draw.ellipse((x, y, x + 10, y + 10), fill=(22, 101, 52))
    draw.ellipse((x + 12, y + 2, x + 22, y + 12), fill=(22, 101, 52))
    draw.ellipse((x + 6, y - 6, x + 14, y + 2), fill=(220, 38, 38))
    draw.ellipse((x + 16, y - 4, x + 22, y + 2), fill=(220, 38, 38))


def _gradient_sky(img: Image.Image) -> None:
    w, h = img.size
    px = img.load()
    for y in range(h):
        t = y / max(h - 1, 1)
        r = int(NAVY[0] + t * 12)
        g = int(NAVY[1] + t * 8)
        b = int(NAVY[2] + t * 18)
        for x in range(w):
            px[x, y] = (r, g, b, 255)


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _centered_text(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: tuple[int, ...],
) -> None:
    x0, y0, x1, y1 = box
    tw = draw.textlength(text, font=font)
    ascent, descent = font.getmetrics() if hasattr(font, "getmetrics") else (12, 4)
    th = ascent + descent
    tx = x0 + (x1 - x0 - tw) / 2
    ty = y0 + (y1 - y0 - th) / 2
    draw.text((tx, ty), text, font=font, fill=fill)


def main() -> None:
    w, h = 1600, 500
    rng = random.Random(2026)
    img = Image.new("RGBA", (w, h), NAVY + (255,))
    _gradient_sky(img)
    draw = ImageDraw.Draw(img)
    _string_lights(draw, 36, w, rng)

    _draw_simple_tree(draw, 80, h - 72)
    _draw_simple_tree(draw, w - 80, h - 72)
    _draw_holly(draw, w // 2 - 140, 300)
    _draw_holly(draw, w // 2 + 118, 300)

    box_w, box_h = 128, 52
    city_font = _font(20, bold=True)
    start_x = 120
    gap = (w - 2 * start_x - 5 * box_w) // 4
    for i, (name, hex_col) in enumerate(CITIES):
        x0 = start_x + i * (box_w + gap)
        y0 = h - 115
        col = _hex_rgb(hex_col)
        draw.rounded_rectangle((x0, y0, x0 + box_w, y0 + box_h), radius=14, fill=col, outline=(255, 255, 255, 90), width=2)
        _centered_text(draw, (x0, y0, x0 + box_w, y0 + box_h), name, city_font, WHITE)

    title = "NI Yuletide Pulse"
    subtitle = "Christmas gift trend signals · five NI council areas"
    title_font = _font(64, bold=True)
    sub_font = _font(26, bold=False)
    tw = draw.textlength(title, font=title_font)
    draw.text(((w - tw) / 2, 118), title, font=title_font, fill=(248, 250, 252))
    sw = draw.textlength(subtitle, font=sub_font)
    draw.text(((w - sw) / 2, 200), subtitle, font=sub_font, fill=(148, 163, 184))

    flake_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    flake_draw = ImageDraw.Draw(flake_layer)
    _snowflakes(flake_draw, w, h, rng)
    img = Image.alpha_composite(img, flake_layer)

    draw = ImageDraw.Draw(img)
    star_cx, star_cy = w // 2, 82
    for angle in range(0, 360, 72):
        rad = math.radians(angle)
        x2 = star_cx + int(14 * math.cos(rad))
        y2 = star_cy + int(14 * math.sin(rad))
        draw.line((star_cx, star_cy, x2, y2), fill=(255, 215, 120), width=2)
    draw.ellipse((star_cx - 4, star_cy - 4, star_cx + 4, star_cy + 4), fill=(255, 248, 220))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, format="PNG", optimize=True)
    size_kb = OUT.stat().st_size / 1024
    print(f"Wrote {OUT} ({size_kb:.1f} KiB)")
    if size_kb > 300:
        raise SystemExit(f"Hero exceeds 300 KiB ({size_kb:.1f})")


if __name__ == "__main__":
    main()