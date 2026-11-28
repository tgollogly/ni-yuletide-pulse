#!/usr/bin/env python3
"""Generate assets/report/christmas-poster.png from DuckDB warehouse scores."""

from __future__ import annotations

import json
import math
import random
import sys
from datetime import datetime
from pathlib import Path

import duckdb
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from scripts.chart_style import gift_colour  # noqa: E402

OUT = REPO / "assets" / "report" / "christmas-poster.png"
FONT_DIR = REPO / "assets" / "fonts"
WAREHOUSE = REPO / "data" / "warehouse.duckdb"
RAW = REPO / "data" / "raw"

GOLD = (201, 162, 39)
GOLD_BRIGHT = (232, 196, 90)
LIGHT_COLORS = [(232, 196, 90), (196, 58, 58), (52, 140, 86)]
W, H = 1240, 1754


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size=size)


def _hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _lerp(a: int, b: int, t: float) -> int:
    return int(a + (b - a) * t)


def _midnight_gradient(img: Image.Image) -> None:
    px = img.load()
    top, bottom = (2, 6, 18), (12, 22, 48)
    for y in range(H):
        t = y / max(H - 1, 1)
        for x in range(W):
            px[x, y] = (
                _lerp(top[0], bottom[0], t),
                _lerp(top[1], bottom[1], t),
                _lerp(top[2], bottom[2], t),
                255,
            )


def _snow(layer: Image.Image, rng: random.Random) -> None:
    draw = ImageDraw.Draw(layer)
    for _ in range(140):
        x, y = rng.randint(0, W), rng.randint(0, H)
        r = rng.randint(1, 2)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rng.randint(45, 130)))


def _fairy_lights(base: Image.Image) -> None:
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(glow)
    wire_y = 42
    span = int(W * 0.92)
    x0 = (W - span) // 2
    n = 22
    xs = [x0 + int(i * span / (n - 1)) for i in range(n)]
    sag = [wire_y + int(6 * math.sin(i / 2.0)) for i in range(n)]
    draw.line(list(zip(xs, sag, strict=True)), fill=(120, 100, 70, 160), width=2)
    for i, (x, y) in enumerate(zip(xs, sag, strict=True)):
        rgb = LIGHT_COLORS[i % 3]
        draw.ellipse((x - 10, y + 4, x + 10, y + 22), fill=(*rgb, 220))
    base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=2)))


def _holly(draw: ImageDraw.ImageDraw, cx: int, cy: int, flip: bool = False) -> None:
    d = -1 if flip else 1
    for dx, dy, col in ((0, 0, (24, 78, 50)), (18 * d, 6, (30, 98, 62)), (32 * d, -2, (24, 78, 50))):
        draw.ellipse((cx + dx - 12, cy + dy - 5, cx + dx + 12, cy + dy + 5), fill=col)
    for i in range(4):
        bx = cx + (10 + i * 9) * d
        draw.ellipse((bx - 4, cy + 14 - 3, bx + 4, cy + 14 + 3), fill=(190, 40, 55))


def _draw_gift_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int, colour: str, *, star: bool = False) -> None:
    rgb = _hex_rgb(colour)
    w, h = size, int(size * 0.82)
    x0, y0 = cx - w // 2, cy - h // 2
    draw.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=8, fill=rgb, outline=(255, 255, 255, 120), width=2)
    draw.rectangle((cx - 5, y0, cx + 5, y0 + h), fill=(255, 255, 255, 100))
    draw.rectangle((x0, cy - 4, x0 + w, cy + 4), fill=(255, 255, 255, 100))
    if star:
        sy = y0 - 14
        pts = []
        for k in range(10):
            ang = math.radians(-90 + k * 36)
            rad = 12 if k % 2 == 0 else 5
            pts.append((cx + int(rad * math.cos(ang)), sy + int(rad * math.sin(ang))))
        draw.polygon(pts, fill=GOLD_BRIGHT)


def _warehouse_ranks() -> list[tuple[int, str, float, int]]:
    if not WAREHOUSE.is_file():
        raise SystemExit("Missing warehouse.duckdb — run ni-yuletide-ingest")
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    try:
        rows = con.execute(
            """
            SELECT gift_label, ROUND(AVG(validated_demand_score), 2) AS avg_score
            FROM v_scored_gifts
            GROUP BY gift_label
            ORDER BY avg_score DESC
            """
        ).fetchall()
    finally:
        con.close()
    return [(i + 1, label, float(avg), int(round(float(avg)))) for i, (label, avg) in enumerate(rows)]


def _top_gift_all_councils(gift_label: str) -> bool:
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    try:
        n = con.execute(
            """
            SELECT COUNT(*) FROM (
              SELECT gift_label FROM v_scored_gifts
              QUALIFY ROW_NUMBER() OVER (PARTITION BY city_name ORDER BY validated_demand_score DESC) = 1
            ) leaders
            WHERE leaders.gift_label = ?
            """,
            [gift_label],
        ).fetchone()[0]
        total = con.execute("SELECT COUNT(DISTINCT city_name) FROM v_scored_gifts").fetchone()[0]
    finally:
        con.close()
    return n == total


def _updated_label() -> str:
    latest = RAW / "latest_snapshot.txt"
    if latest.is_file():
        snap = RAW / latest.read_text(encoding="utf-8").strip()
        manifest = snap / "fetch_manifest.json"
        if manifest.is_file():
            ts = json.loads(manifest.read_text(encoding="utf-8")).get("fetched_at", "")
            if ts:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                return dt.strftime("%d %b %Y")
    return "28 Nov 2026"


def main() -> None:
    ranks = _warehouse_ranks()
    top_name = ranks[0][1]
    if not _top_gift_all_councils(top_name):
        raise SystemExit(f"Expected {top_name} to lead all councils")

    rng = random.Random(20261201)
    base = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    _midnight_gradient(base)
    _fairy_lights(base)
    draw = ImageDraw.Draw(base)
    _holly(draw, 56, 48, flip=False)
    _holly(draw, W - 56, 48, flip=True)

    title_f = _font("LibreBaskerville-Bold.ttf", 72)
    sub_f = _font("Inter-Regular.ttf", 28)
    title = "NI Yuletide Pulse"
    subtitle = "Which Christmas gifts are people most interested in?"
    subtitle2 = "Northern Ireland 2026"
    tw = title_f.getlength(title)
    draw.text(((W - tw) / 2, 98), title, font=title_f, fill=GOLD_BRIGHT)
    draw.text(((W - sub_f.getlength(subtitle)) / 2, 188), subtitle, font=sub_f, fill=(248, 250, 252))
    draw.text(((W - sub_f.getlength(subtitle2)) / 2, 224), subtitle2, font=sub_f, fill=(203, 213, 225))

    # Highlight card
    card_y0, card_x0, card_x1 = 280, 80, W - 80
    card_y1 = 420
    draw.rounded_rectangle((card_x0, card_y0, card_x1, card_y1), radius=20, fill=(18, 32, 58, 240), outline=(*GOLD, 180), width=2)
    _draw_gift_icon(draw, card_x0 + 90, (card_y0 + card_y1) // 2, 56, gift_colour(top_name), star=True)
    h1 = _font("Inter-Regular.ttf", 34)
    h2 = _font("Inter-Regular.ttf", 26)
    draw.text((card_x0 + 160, card_y0 + 52), f"Top gift: {top_name}", font=h1, fill=(255, 255, 255))
    draw.text((card_x0 + 160, card_y0 + 100), "Number 1 in all 5 council areas", font=h2, fill=GOLD_BRIGHT)

    section_y = 460
    sec_f = _font("Inter-Regular.ttf", 32)
    draw.text((card_x0, section_y), "Gift interest score (out of 100)", font=sec_f, fill=(248, 250, 252))

    bar_x0, bar_x1 = 120, W - 120
    bar_h, gap = 52, 18
    y = section_y + 56
    label_f = _font("Inter-Regular.ttf", 24)
    score_f = _font("Inter-Regular.ttf", 26)
    rank_f = _font("Inter-Regular.ttf", 22)
    max_score = 100.0

    for rank, label, _avg, whole in ranks:
        colour = gift_colour(label)
        bar_len = max(0.15, whole / max_score) * (bar_x1 - bar_x0)
        rgb = _hex_rgb(colour)
        draw.text((bar_x0 - 58, y + 14), f"{rank}", font=rank_f, fill=(148, 163, 184))
        draw.rounded_rectangle((bar_x0, y, bar_x0 + bar_len, y + bar_h), radius=14, fill=rgb)
        short = label.replace("Local Experience Voucher", "Experience voucher")
        tw_label = label_f.getlength(short)
        text_x = bar_x0 + 16 if bar_len > tw_label + 40 else bar_x0 + bar_len + 8
        text_fill = (255, 255, 255) if bar_len > tw_label + 40 else (248, 250, 252)
        draw.text((text_x, y + 14), short, font=label_f, fill=text_fill)
        score_x = min(bar_x0 + bar_len + 10, bar_x1 - 36)
        draw.text((score_x, y + 12), str(whole), font=score_f, fill=(248, 250, 252))
        y += bar_h + gap

    hint_f = _font("Inter-Regular.ttf", 22)
    draw.text((bar_x0, y + 8), "Higher score = more online interest", font=hint_f, fill=(148, 163, 184))

    mean_y = y + 56
    draw.rounded_rectangle((card_x0, mean_y, card_x1, mean_y + 140), radius=16, fill=(22, 38, 68, 230), outline=(*GOLD, 120), width=2)
    m1 = _font("Inter-Regular.ttf", 30)
    m2 = _font("Inter-Regular.ttf", 26)
    draw.text((card_x0 + 24, mean_y + 28), "What this means", font=m1, fill=GOLD_BRIGHT)
    draw.text((card_x0 + 24, mean_y + 72), "Cosy at-home and experience gifts lead", font=m2, fill=(248, 250, 252))
    draw.text((card_x0 + 24, mean_y + 104), "Gadgets and tech kits trail behind", font=m2, fill=(203, 213, 225))

    foot_f = _font("Inter-Regular.ttf", 18)
    footer = (
        "Based on online interest and population data, not shop sales. "
        f"Data: Wikipedia, NISRA, OpenDataNI. Updated {_updated_label()}."
    )
    draw.multiline_text((card_x0, H - 95), footer, font=foot_f, fill=(148, 163, 184), spacing=6)

    snow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _snow(snow, rng)
    base = Image.alpha_composite(base, snow)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(OUT, format="PNG", optimize=True)
    print(f"Wrote {OUT} ({W}×{H}) from warehouse ranks:")
    for row in ranks:
        print(f"  {row[0]}. {row[1]} — {row[2]} (display {row[3]})")


if __name__ == "__main__":
    main()