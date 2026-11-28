#!/usr/bin/env python3
"""Build assets/report/*.png from warehouse + live snapshot artifacts."""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from scripts.chart_style import apply_chart_style, chart_title, city_color_map  # noqa: E402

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


def chart_top_gifts(con: duckdb.DuckDBPyConnection) -> Path:
    apply_chart_style()
    df = con.execute(
        """
        SELECT gift_label, ROUND(AVG(validated_demand_score), 2) AS avg_score
        FROM v_scored_gifts GROUP BY gift_label, gift_slug ORDER BY avg_score DESC
        """
    ).fetchdf()
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    bars = ax.barh(df["gift_label"][::-1], df["avg_score"][::-1], color="#0072B2", height=0.65)
    for bar, val in zip(bars, df["avg_score"][::-1], strict=True):
        ax.text(val + 0.4, bar.get_y() + bar.get_height() / 2, f"{val:.2f}", va="center", fontsize=9)
    ax.set_xlabel("Average validated_demand_score (all councils)")
    ax.set_xlim(0, min(100, float(df["avg_score"].max()) + 10))
    ax.spines[["top", "right"]].set_visible(False)
    chart_title(ax, "Gift categories ranked", "Mean score across five council areas", SOURCE_FOOTER)
    path = OUT_DIR / "top-gifts-overall.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_per_city(con: duckdb.DuckDBPyConnection) -> Path:
    apply_chart_style()
    df = con.execute(
        """
        SELECT city_name, color_hex, gift_label, validated_demand_score
        FROM v_scored_gifts
        QUALIFY ROW_NUMBER() OVER (PARTITION BY city_name ORDER BY validated_demand_score DESC) = 1
        ORDER BY city_name
        """
    ).fetchdf()
    scores = df["validated_demand_score"].tolist()
    y_min = max(0, min(scores) - 12)
    y_max = max(scores) + 8
    fig, ax = plt.subplots(figsize=(12, 6.5))
    x = np.arange(len(df))
    bars = ax.bar(x, df["validated_demand_score"], color=df["color_hex"], width=0.62)
    ax.set_xticks(x)
    ax.set_xticklabels([_wrap(f"{r.city_name}\n{r.gift_label}", 22) for r in df.itertuples()], fontsize=9)
    ax.set_ylabel("validated_demand_score")
    ax.set_ylim(y_min, y_max)
    ax.spines[["top", "right"]].set_visible(False)
    for bar, row in zip(bars, df.itertuples(), strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.35,
            f"{row.validated_demand_score:.2f}",
            ha="center",
            fontsize=10,
            fontweight="600",
        )
    chart_title(
        ax,
        "Leading gift signal per council",
        f"Y-axis zoomed ({y_min:.0f}–{y_max:.0f}) to highlight spread",
        SOURCE_FOOTER,
    )
    path = OUT_DIR / "per-city-top-signal.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_heatmap(con: duckdb.DuckDBPyConnection) -> Path:
    apply_chart_style()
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
    fig, ax = plt.subplots(figsize=(11, 5.5))
    im = ax.imshow(grid, aspect="auto", cmap="YlGnBu", vmin=max(0, grid.min() - 5), vmax=min(100, grid.max() + 5))
    ax.set_xticks(range(len(gifts)))
    ax.set_xticklabels([_wrap(g, 14) for g in gifts], rotation=35, ha="right", fontsize=8)
    ax.set_yticks(range(len(cities)))
    ax.set_yticklabels(cities)
    for i in range(len(cities)):
        for j in range(len(gifts)):
            ax.text(j, i, f"{grid[i, j]:.0f}", ha="center", va="center", fontsize=7, color="#0f172a")
    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cbar.set_label("Score")
    chart_title(ax, "Council × gift score heatmap", "Warehouse view aligned with API", SOURCE_FOOTER)
    path = OUT_DIR / "score-heatmap.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_live_trend() -> Path:
    apply_chart_style()
    snap = _latest_snapshot()
    series_path = snap / "wikimedia_pageview_series.json" if snap else None
    if not series_path or not series_path.is_file():
        fig, ax = plt.subplots(figsize=(11, 5))
        ax.text(0.5, 0.5, "No live Wikimedia series in snapshot", ha="center", va="center")
        path = OUT_DIR / "live-pageviews-trend.png"
        fig.savefig(path)
        plt.close(fig)
        return path
    data = json.loads(series_path.read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(11, 5.8))
    palette = list(city_color_map().values())
    step = 1
    for idx, (slug, points) in enumerate(data.items()):
        dates = [p["date"] for p in points][-45:]
        views = [p["views"] for p in points][-45:]
        step = max(1, len(dates) // 12)
        label = slug.replace("-", " ").title()
        ax.plot(
            dates[::step],
            views[::step],
            marker="o",
            markersize=3,
            linewidth=1.6,
            label=label,
            color=palette[idx % len(palette)],
        )
    ax.set_ylabel("Daily Wikipedia views")
    ax.tick_params(axis="x", rotation=30, labelsize=8)
    ax.legend(frameon=False, ncol=2, loc="upper left", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    chart_title(
        ax,
        "Live Wikipedia attention (gift articles)",
        "Wikimedia Pageviews REST API · en.wikipedia",
        "Source: Wikimedia Foundation",
    )
    path = OUT_DIR / "live-pageviews-trend.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_signal_origins() -> Path:
    apply_chart_style()
    snap = _latest_snapshot()
    rows: list[dict] = []
    if snap and (snap / "trend_signals.json").is_file():
        rows = json.loads((snap / "trend_signals.json").read_text(encoding="utf-8"))
    live = sum(1 for r in rows if r.get("live_enriched"))
    proxy = len(rows) - live if rows else 0
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(["Live-enriched", "Proxy fallback"], [live, proxy], color=["#009E73", "#94A3B8"], width=0.45)
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 1, f"{int(h)}", ha="center", fontsize=11, fontweight="600")
    ax.set_ylabel("Signal rows (city × gift × source)")
    ax.spines[["top", "right"]].set_visible(False)
    chart_title(ax, "Live vs fallback signals", f"Total rows: {live + proxy}", SOURCE_FOOTER)
    path = OUT_DIR / "live-vs-proxy-signals.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def chart_cohort(con: duckdb.DuckDBPyConnection) -> Path:
    apply_chart_style()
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
    fig, ax = plt.subplots(figsize=(11, 5.5))
    x = np.arange(len(merged))
    ax.bar(x - 0.18, merged["pop_pct"], width=0.36, color="#0072B2")
    ax2 = ax.twinx()
    ax2.bar(x + 0.18, merged["avg_score"], width=0.36, color="#009E73", alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(merged["cohort"], rotation=32, ha="right")
    ax.set_ylabel("Population share (%)")
    ax2.set_ylabel("Mean score")
    ax.spines[["top"]].set_visible(False)
    ax2.spines[["top"]].set_visible(False)
    chart_title(ax, "Cohort mix vs scores", "Demographics from NISRA PxStat when live", SOURCE_FOOTER)
    path = OUT_DIR / "cohort-breakdown.png"
    fig.savefig(path)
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