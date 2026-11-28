#!/usr/bin/env python3
"""Build assets/report/*.png from warehouse + live snapshot artifacts."""

from __future__ import annotations

import json
import sys
import textwrap
from datetime import datetime
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from scripts.chart_style import GIFT_LINE_COLORS, prepare_figure  # noqa: E402
from src.ingestion.catalog import GIFT_WIKI_ARTICLE, GIFT_WIKI_LABEL  # noqa: E402

OUT_DIR = REPO / "assets" / "report"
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


def _heatmap_text_color(value: float, vmin: float, vmax: float) -> str:
    t = (value - vmin) / max(vmax - vmin, 1e-6)
    return "white" if t > 0.55 else "#0f172a"


def chart_top_gifts(con: duckdb.DuckDBPyConnection) -> Path:
    df = con.execute(
        """
        SELECT gift_label, ROUND(AVG(validated_demand_score), 2) AS avg_score
        FROM v_scored_gifts GROUP BY gift_label, gift_slug ORDER BY avg_score DESC
        """
    ).fetchdf()
    fig, ax = prepare_figure(
        (10.5, 5.8), "Gift categories ranked", "Mean score across five council areas", SOURCE_FOOTER
    )
    bars = ax.barh(df["gift_label"][::-1], df["avg_score"][::-1], color="#0072B2", height=0.65, zorder=3)
    for bar, val in zip(bars, df["avg_score"][::-1], strict=True):
        ax.text(val + 0.4, bar.get_y() + bar.get_height() / 2, f"{val:.2f}", va="center", fontsize=9, zorder=4)
    ax.set_xlabel("Average validated_demand_score (all councils)")
    ax.set_xlim(0, min(100, float(df["avg_score"].max()) + 10))
    path = OUT_DIR / "top-gifts-overall.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_per_city(con: duckdb.DuckDBPyConnection) -> Path:
    df = con.execute(
        """
        SELECT city_name, color_hex, gift_label, validated_demand_score
        FROM v_scored_gifts
        QUALIFY ROW_NUMBER() OVER (PARTITION BY city_name ORDER BY validated_demand_score DESC) = 1
        ORDER BY city_name
        """
    ).fetchdf()
    scores = df["validated_demand_score"].tolist()
    y_min, y_max = max(0, min(scores) - 12), max(scores) + 8
    fig, ax = prepare_figure(
        (12, 6.8),
        "Leading gift signal per council",
        f"Y-axis zoomed ({y_min:.0f}–{y_max:.0f}) to highlight spread",
        SOURCE_FOOTER,
    )
    x = np.arange(len(df))
    bars = ax.bar(x, df["validated_demand_score"], color=df["color_hex"], width=0.62, zorder=3)
    ax.set_xticks(x)
    ax.set_xticklabels([_wrap(f"{r.city_name}\n{r.gift_label}", 22) for r in df.itertuples()], fontsize=9)
    fig.subplots_adjust(bottom=0.28)
    ax.set_ylabel("validated_demand_score")
    ax.set_ylim(y_min, y_max)
    for bar, row in zip(bars, df.itertuples(), strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.35,
            f"{row.validated_demand_score:.2f}",
            ha="center",
            fontsize=10,
            fontweight="600",
            zorder=4,
        )
    path = OUT_DIR / "per-city-top-signal.png"
    fig.savefig(path, bbox_inches="tight")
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
    vmin, vmax = max(0, grid.min() - 5), min(100, grid.max() + 5)
    fig, ax = prepare_figure(
        (11.5, 6.2), "Council × gift score heatmap", "Warehouse view aligned with API", SOURCE_FOOTER
    )
    ax.grid(False)
    cmap = plt.colormaps.get_cmap("BuGn")
    im = ax.imshow(grid, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax, zorder=1)
    # Thin white cell borders via minor grid
    ax.set_xticks(np.arange(-0.5, len(gifts), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(cities), 1), minor=True)
    ax.grid(which="minor", color="white", linestyle="-", linewidth=1.2, zorder=2)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.set_xticks(range(len(gifts)))
    ax.set_xticklabels([_wrap(g, 12) for g in gifts], rotation=40, ha="right", fontsize=8)
    fig.subplots_adjust(bottom=0.26)
    ax.set_yticks(range(len(cities)))
    ax.set_yticklabels(cities)
    for i in range(len(cities)):
        for j in range(len(gifts)):
            col = _heatmap_text_color(grid[i, j], vmin, vmax)
            ax.text(j, i, f"{grid[i, j]:.0f}", ha="center", va="center", fontsize=7.5, color=col, zorder=3)
    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cbar.set_label("Score")
    path = OUT_DIR / "score-heatmap.png"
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
        path = OUT_DIR / "live-pageviews-trend.png"
        fig.savefig(path, bbox_inches="tight")
        plt.close(fig)
        return path

    data = json.loads(series_path.read_text(encoding="utf-8"))
    items = sorted(data.items())

    fig, axes = plt.subplots(3, 2, figsize=(12, 7.2))
    fig.subplots_adjust(top=0.82, bottom=0.10, left=0.08, right=0.96, hspace=0.45, wspace=0.25)
    fig.text(0.08, 0.94, "Live Wikipedia attention (gift articles)", fontsize=15, fontweight="bold", color="#0F172A")
    fig.text(0.08, 0.895, "7-day rolling mean — see report for gift → article mapping", fontsize=10, color="#64748B")
    fig.text(0.08, 0.03, "Source: Wikimedia Pageviews REST API · en.wikipedia", fontsize=8, color="#64748B")

    axes_flat = np.atleast_1d(axes).flat
    for idx, (slug, points) in enumerate(items):
        ax = axes_flat[idx]
        ax.set_axisbelow(True)
        ax.grid(True, axis="y", color="#E2E8F0", linewidth=0.5, alpha=0.8)
        points = sorted(points, key=lambda p: p["date"])
        dates = [datetime.strptime(p["date"], "%Y%m%d") for p in points][-50:]
        views = [max(1.0, float(p["views"])) for p in points][-50:]
        smooth = _rolling_mean(views, 7)
        color = GIFT_LINE_COLORS[idx % len(GIFT_LINE_COLORS)]
        label = GIFT_WIKI_LABEL.get(slug, slug)
        article = GIFT_WIKI_ARTICLE.get(slug, "?")
        ax.plot(dates, smooth, linewidth=1.8, color=color, zorder=3)
        ax.set_title(f"{label} · `{article}`", fontsize=9, loc="left", pad=4)
        ax.set_ylabel("7d mean", fontsize=8)
        ax.tick_params(labelsize=7)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        ax.spines[["top", "right"]].set_visible(False)
        if max(smooth) > min(smooth) * 20:
            ax.set_yscale("log")
            ax.set_ylim(max(1, min(smooth) * 0.8), max(smooth) * 1.15)

    for j in range(len(items), axes.size):
        axes_flat[j].axis("off")
    path = OUT_DIR / "live-pageviews-trend.png"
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
    fig, ax = prepare_figure((8, 4.8), "Live vs fallback signals", f"Total rows: {live + proxy}", SOURCE_FOOTER)
    bars = ax.bar(["Live-enriched", "Proxy fallback"], [live, proxy], color=["#009E73", "#94A3B8"], width=0.45, zorder=3)
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 1, f"{int(h)}", ha="center", fontsize=11, fontweight="600")
    ax.set_ylabel("Signal rows (city × gift × source)")
    path = OUT_DIR / "live-vs-proxy-signals.png"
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
        (11, 5.8), "Cohort mix vs scores", "Demographics from NISRA PxStat when live", SOURCE_FOOTER
    )
    x = np.arange(len(merged))
    ax.bar(x - 0.18, merged["pop_pct"], width=0.36, color="#0072B2", label="Population share %", zorder=3)
    ax2 = ax.twinx()
    ax2.bar(x + 0.18, merged["avg_score"], width=0.36, color="#009E73", alpha=0.9, zorder=3)
    ax2.set_axisbelow(True)
    ax.set_xticks(x)
    ax.set_xticklabels(merged["cohort"], rotation=32, ha="right")
    fig.subplots_adjust(bottom=0.22)
    ax.set_ylabel("Population share (%)")
    ax2.set_ylabel("Mean score")
    ax.spines[["top"]].set_visible(False)
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.grid(False)
    path = OUT_DIR / "cohort-breakdown.png"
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