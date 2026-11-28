#!/usr/bin/env python3
"""Build assets/report/*-v2026xmas.png from warehouse + live snapshot artifacts."""

from __future__ import annotations

import json
import sys
import textwrap
from datetime import datetime
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from matplotlib.patches import Patch

from src.config import IMAGE_RELEASE_SUFFIX

from scripts.chart_style import (
    CHART_BG,
    COHORT_POP_COLOUR,
    GOLD_ACCENT,
    INK,
    LIVE_SERIES_COLOUR,
    MUTED,
    OKABE_ITO,
    PROXY_SERIES_COLOUR,
    SCORE_BAND_SHORT,
    annotate_horizontal_bar_values,
    apply_chart_style,
    draw_band_badge,
    festive_score_cmap,
    gift_colour,
    heatmap_text_for_value,
    prepare_figure,
    slug_colour,
)
from src.ingestion.catalog import GIFT_WIKI_ARTICLE, GIFT_WIKI_LABEL

OUT_DIR = REPO / "assets" / "report"


def _chart_path(stem: str) -> Path:
    return OUT_DIR / f"{stem}{IMAGE_RELEASE_SUFFIX}.png"
RAW = REPO / "data" / "raw"
WAREHOUSE = REPO / "data" / "warehouse.duckdb"
SOURCE_FOOTER = "Signal estimates — not retail sales · OGL NISRA / OpenDataNI where applicable"


def _connect() -> duckdb.DuckDBPyConnection:
    if not WAREHOUSE.is_file():
        print("Missing warehouse. Run: ni-yuletide-ingest", file=sys.stderr)
        raise SystemExit(1)
    return duckdb.connect(str(WAREHOUSE))


def _latest_snapshot() -> Path | None:
    latest = RAW / "latest_snapshot.txt"
    if latest.is_file():
        p = RAW / latest.read_text(encoding="utf-8").strip()
        if p.is_dir():
            return p
    dirs = sorted(RAW.glob("snapshots/*"))
    return dirs[-1] if dirs else None


def _wrap(label: str, width: int = 18) -> str:
    return "\n".join(textwrap.wrap(label, width=width)) if len(label) > width else label


def chart_top_gifts(con: duckdb.DuckDBPyConnection) -> Path:
    df = con.execute(
        """
        SELECT gift_label, ROUND(AVG(validated_demand_score), 2) AS avg_score
        FROM v_scored_gifts GROUP BY gift_label, gift_slug ORDER BY avg_score DESC
        """
    ).fetchdf()
    labels = df["gift_label"].tolist()
    scores = df["avg_score"].tolist()
    top_label = labels[0] if labels else ""
    fig, ax = prepare_figure(
        (10.5, 6.4),
        "Which gifts show the strongest demand signals this Christmas?",
        f"0–100 score (public-interest blend; not sales). {SCORE_BAND_SHORT} — badges on bars.",
        SOURCE_FOOTER,
    )
    rev_labels = labels[::-1]
    rev_scores = scores[::-1]
    bar_colours = [gift_colour(lab) for lab in rev_labels]
    bars = ax.barh(rev_labels, rev_scores, color=bar_colours, height=0.62, zorder=3)
    for bar, lab in zip(bars, rev_labels, strict=True):
        if lab == top_label:
            bar.set_edgecolor(GOLD_ACCENT)
            bar.set_linewidth(2.8)
    ylabels = [f"★ {lab}  (#1)" if lab == top_label else lab for lab in rev_labels]
    ax.set_yticks(range(len(rev_labels)))
    ax.set_yticklabels(ylabels)
    for tick, lab in zip(ax.get_yticklabels(), rev_labels, strict=True):
        if lab == top_label:
            tick.set_fontweight("bold")
            tick.set_fontsize(13)
    annotate_horizontal_bar_values(ax, bars, rev_scores)
    for bar, val in zip(bars, rev_scores, strict=True):
        draw_band_badge(ax, 99.2, bar.get_y() + bar.get_height() / 2, val, ha="right")
    ax.set_xlabel("Average demand score (all councils)")
    ax.set_xlim(0, 100)
    ax.tick_params(axis="both", labelsize=13)
    path = _chart_path("top-gifts-overall")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_per_city(con: duckdb.DuckDBPyConnection) -> Path:
    df = con.execute(
        """
        SELECT city_name, gift_label, ROUND(validated_demand_score, 2) AS validated_demand_score
        FROM v_scored_gifts
        QUALIFY ROW_NUMBER() OVER (PARTITION BY city_name ORDER BY validated_demand_score DESC) <= 3
        ORDER BY city_name, validated_demand_score DESC
        """
    ).fetchdf()
    cities = sorted(df["city_name"].unique().tolist())
    n_cities = len(cities)
    n_groups = 3
    fig, ax = prepare_figure(
        (13, 7.4),
        "Top 3 gift signals in each council area",
        "Grouped bars = top three gifts per council; colours match the gift ranking chart. Y-axis 60–75 (not from zero).",
        SOURCE_FOOTER,
    )
    # Keep header (title + subtitle) clear of plot and legend.
    fig.subplots_adjust(top=0.72, bottom=0.36, left=0.10, right=0.98)
    x = np.arange(n_cities)
    bar_w = 0.24
    offsets = (np.arange(n_groups) - (n_groups - 1) / 2) * bar_w
    y_floor, y_ceil = 60.0, 75.0
    all_bars = []
    for rank in range(n_groups):
        heights: list[float] = []
        colours: list[str] = []
        for city in cities:
            sub = df[(df["city_name"] == city)].iloc[rank : rank + 1]
            if sub.empty:
                heights.append(0.0)
                colours.append("#CCCCCC")
            else:
                heights.append(float(sub.iloc[0]["validated_demand_score"]))
                colours.append(gift_colour(str(sub.iloc[0]["gift_label"])))
        bars = ax.bar(
            x + offsets[rank],
            heights,
            width=bar_w * 0.92,
            color=colours,
            zorder=3,
            edgecolor="white",
            linewidth=0.8,
        )
        all_bars.append((bars, heights, colours))

    ax.set_xticks(x)
    ax.set_xticklabels(cities, fontsize=13, color=INK, fontweight="500")
    ax.set_ylabel("Demand score (0–100)")
    ax.set_ylim(y_floor, y_ceil)
    ax.axhline(y_floor, color=MUTED, linewidth=0.8, linestyle="--", alpha=0.6, zorder=1)
    ax.text(
        0.0,
        1.02,
        "Y-axis zoomed; does not start at zero",
        transform=ax.transAxes,
        fontsize=9,
        color=MUTED,
        va="bottom",
        ha="left",
        clip_on=False,
    )
    ax.tick_params(axis="y", labelsize=12)
    for bars, heights, colours in all_bars:
        for bar, val, fc in zip(bars, heights, colours, strict=True):
            if val <= 0:
                continue
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val + 0.25,
                f"{val:.1f}",
                ha="center",
                va="bottom",
                fontsize=10,
                fontweight="600",
                color=INK,
                zorder=4,
            )

    legend_gifts = ["Board Games", "Local Experience Voucher", "Insulated Thermal Mug"]
    handles = [Patch(facecolor=gift_colour(lab), edgecolor="white", label=lab) for lab in legend_gifts]
    fig.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.52, 0.155),
        ncol=3,
        frameon=False,
        fontsize=10,
        handlelength=1.2,
        columnspacing=1.8,
        borderaxespad=0.4,
    )
    path = _chart_path("per-city-top-signal")
    fig.savefig(path, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    return path


def chart_heatmap(con: duckdb.DuckDBPyConnection) -> Path:
    df = con.execute(
        "SELECT city_name, gift_label, validated_demand_score FROM v_scored_gifts ORDER BY city_name"
    ).fetchdf()
    cities = df["city_name"].unique().tolist()
    gifts = df["gift_label"].unique().tolist()
    grid = np.zeros((len(cities), len(gifts)))
    for i, city in enumerate(cities):
        for j, gift in enumerate(gifts):
            row = df[(df["city_name"] == city) & (df["gift_label"] == gift)]
            if not row.empty:
                grid[i, j] = float(row.iloc[0]["validated_demand_score"])
    vmin, vmax = float(grid.min()), float(grid.max())
    cmap = festive_score_cmap()
    fig, ax = prepare_figure(
        (11.5, 6.6),
        "Demand score by council and gift",
        f"Continuous red→gold→green scale ({vmin:.1f}–{vmax:.1f} in this run). {SCORE_BAND_SHORT}",
        SOURCE_FOOTER,
    )
    ax.grid(False)
    im = ax.imshow(grid, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax, zorder=1)
    ax.set_xticks(np.arange(-0.5, len(gifts), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(cities), 1), minor=True)
    ax.grid(which="minor", color="white", linestyle="-", linewidth=1.2, zorder=2)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.set_xticks(range(len(gifts)))
    ax.set_xticklabels([_wrap(g, 12) for g in gifts], rotation=40, ha="right", fontsize=12)
    fig.subplots_adjust(bottom=0.28, right=0.88)
    ax.set_yticks(range(len(cities)))
    ax.set_yticklabels(cities, fontsize=13)
    for i in range(len(cities)):
        for j in range(len(gifts)):
            val = grid[i, j]
            col = heatmap_text_for_value(val, cmap, vmin, vmax)
            ax.text(j, i, f"{val:.0f}", ha="center", va="center", fontsize=12, fontweight="600", color=col, zorder=3)
    cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cbar.set_label("Demand score", fontsize=11)
    cbar.ax.tick_params(labelsize=10)
    path = _chart_path("score-heatmap")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def _rolling_mean(views: list[float], window: int = 7) -> list[float]:
    out: list[float] = []
    for i in range(len(views)):
        start = max(0, i - window + 1)
        chunk = views[start : i + 1]
        out.append(sum(chunk) / len(chunk))
    return out


def chart_live_trend() -> Path:
    snap = _latest_snapshot()
    series_path = snap / "wikimedia_pageview_series.json" if snap else None
    if not series_path or not series_path.is_file():
        fig, ax = prepare_figure((11, 5), "Live Wikipedia attention", None, SOURCE_FOOTER)
        ax.text(0.5, 0.5, "No live Wikimedia series in snapshot", ha="center", va="center", transform=ax.transAxes)
        path = _chart_path("live-pageviews-trend")
        fig.savefig(path, bbox_inches="tight")
        plt.close(fig)
        return path

    data = json.loads(series_path.read_text(encoding="utf-8"))
    items = sorted(data.items())
    apply_chart_style()
    fig, axes = plt.subplots(3, 2, figsize=(12, 7.4))
    fig.patch.set_facecolor(CHART_BG)
    fig.subplots_adjust(top=0.82, bottom=0.10, left=0.08, right=0.96, hspace=0.48, wspace=0.28)
    fig.text(0.08, 0.94, "Live Wikipedia attention (gift articles)", fontsize=16, fontweight="bold", color=INK)
    fig.text(0.08, 0.895, "Global en.wikipedia · 7-day mean · colours match gift palette", fontsize=11, color=MUTED)
    fig.text(0.08, 0.03, "Source: Wikimedia Pageviews REST API · en.wikipedia", fontsize=8, color=MUTED)

    axes_flat = np.atleast_1d(axes).flat
    for idx, (slug, points) in enumerate(items):
        ax = axes_flat[idx]
        ax.set_facecolor(CHART_BG)
        ax.set_axisbelow(True)
        ax.grid(True, axis="y", color="#E2E8F0", linewidth=0.5, alpha=0.8)
        points = sorted(points, key=lambda p: p["date"])
        dates = [datetime.strptime(p["date"], "%Y%m%d") for p in points][-50:]
        views = [max(1.0, float(p["views"])) for p in points][-50:]
        smooth = _rolling_mean(views, 7)
        color = slug_colour(slug)
        label = GIFT_WIKI_LABEL.get(slug, slug)
        article = GIFT_WIKI_ARTICLE.get(slug, "?")
        ax.plot(dates, smooth, linewidth=2.2, color=color, zorder=3)
        ax.set_title(f"{label} · {article}", fontsize=11, loc="left", pad=4, color=color, fontweight="600")
        ax.set_ylabel("7d mean", fontsize=10)
        ax.tick_params(labelsize=10)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        ax.spines[["top", "right"]].set_visible(False)
        if max(smooth) > min(smooth) * 20:
            ax.set_yscale("log")
            ax.set_ylim(max(1, min(smooth) * 0.8), max(smooth) * 1.15)

    for j in range(len(items), axes.size):
        axes_flat[j].axis("off")
    path = _chart_path("live-pageviews-trend")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_signal_origins() -> Path:
    snap = _latest_snapshot()
    rows: list[dict] = []
    if snap and (snap / "trend_signals.json").is_file():
        rows = json.loads((snap / "trend_signals.json").read_text(encoding="utf-8"))
    live = sum(1 for r in rows if r.get("live_enriched"))
    proxy = len(rows) - live if rows else 0
    fig, ax = prepare_figure(
        (8.5, 5.0),
        "Live vs fallback signals",
        f"Latest ingest snapshot · {live + proxy} trend rows total",
        SOURCE_FOOTER,
    )
    bars = ax.bar(
        ["Live-enriched", "Proxy fallback"],
        [live, proxy],
        color=[LIVE_SERIES_COLOUR, PROXY_SERIES_COLOUR],
        width=0.48,
        zorder=3,
        edgecolor="white",
        linewidth=1.2,
    )
    for bar in bars:
        h = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + 2,
            f"{int(h)}",
            ha="center",
            fontsize=13,
            fontweight="600",
            color=INK,
        )
    ax.set_ylabel("Signal rows (city × gift × source)")
    ax.tick_params(labelsize=12)
    path = _chart_path("live-vs-proxy-signals")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_cohort(con: duckdb.DuckDBPyConnection) -> Path:
    demo = con.execute(
        """
        SELECT cohort, ROUND(AVG(population_share) * 100, 2) AS pop_pct
        FROM fact_demographics GROUP BY cohort ORDER BY pop_pct DESC
        """
    ).fetchdf()
    scores = con.execute(
        """
        SELECT g.primary_cohort AS cohort, ROUND(AVG(s.validated_demand_score), 2) AS avg_score
        FROM v_scored_gifts s JOIN dim_gift g ON g.gift_slug = s.gift_slug
        GROUP BY g.primary_cohort
        """
    ).fetchdf()
    merged = demo.merge(scores, on="cohort", how="outer").fillna(0)
    fig, ax = prepare_figure(
        (11, 5.8),
        "Cohort mix vs scores",
        "Blue bars = NISRA population share % · right bars = mean gift score by cohort",
        SOURCE_FOOTER,
    )
    x = np.arange(len(merged))
    ax.bar(x - 0.18, merged["pop_pct"], width=0.36, color=COHORT_POP_COLOUR, label="Population %", zorder=3)
    ax2 = ax.twinx()
    score_cols = [OKABE_ITO[i % len(OKABE_ITO)] for i in range(len(merged))]
    ax2.bar(x + 0.18, merged["avg_score"], width=0.36, color=score_cols, alpha=0.92, zorder=3)
    ax2.set_axisbelow(True)
    ax.set_xticks(x)
    ax.set_xticklabels(merged["cohort"], rotation=32, ha="right", fontsize=11)
    fig.subplots_adjust(bottom=0.22)
    ax.set_ylabel("Population share (%)", fontsize=12)
    ax2.set_ylabel("Mean score", fontsize=12)
    ax.tick_params(labelsize=11)
    ax2.tick_params(labelsize=11)
    ax.spines[["top"]].set_visible(False)
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.grid(False)
    path = _chart_path("cohort-breakdown")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = _connect()
    try:
        paths = [
            chart_top_gifts(con),
            chart_per_city(con),
            chart_heatmap(con),
            chart_live_trend(),
            chart_signal_origins(),
            chart_cohort(con),
        ]
    finally:
        con.close()
    for p in paths:
        print(p)


if __name__ == "__main__":
    main()