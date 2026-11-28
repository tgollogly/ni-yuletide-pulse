#!/usr/bin/env python3
"""Build assets/report/*.png from data/warehouse.duckdb (run ingest first)."""

from __future__ import annotations

import sys
import textwrap
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
OUT_DIR = REPO / "assets" / "report"
WAREHOUSE = REPO / "data" / "warehouse.duckdb"


def _connect() -> duckdb.DuckDBPyConnection:
    if not WAREHOUSE.is_file():
        print("Missing warehouse. Run: ni-yuletide-ingest", file=sys.stderr)
        raise SystemExit(1)
    return duckdb.connect(str(WAREHOUSE))


def _wrap_label(label: str, width: int = 18) -> str:
    return "\n".join(textwrap.wrap(label, width=width)) if len(label) > width else label


def chart_top_gifts(con: duckdb.DuckDBPyConnection) -> Path:
    df = con.execute(
        """
        SELECT gift_label, ROUND(AVG(validated_demand_score), 2) AS avg_score
        FROM v_scored_gifts
        GROUP BY gift_label, gift_slug
        ORDER BY avg_score DESC
        """
    ).fetchdf()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.barh(df["gift_label"][::-1], df["avg_score"][::-1], color="#0EA5E9")
    for bar, val in zip(bars, df["avg_score"][::-1], strict=True):
        ax.text(val + 0.3, bar.get_y() + bar.get_height() / 2, f"{val:.2f}", va="center", fontsize=9)
    ax.set_xlabel("Average validated_demand_score (all cities)")
    ax.set_title("Demo run — mean gift scores (bundled/proxy data)")
    ax.set_xlim(0, max(df["avg_score"].max() + 8, 90))
    fig.tight_layout()
    path = OUT_DIR / "top-gifts-overall.png"
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_per_city(con: duckdb.DuckDBPyConnection) -> Path:
    df = con.execute(
        """
        SELECT city_name, color_hex, gift_label, validated_demand_score
        FROM v_scored_gifts
        QUALIFY ROW_NUMBER() OVER (PARTITION BY city_name ORDER BY validated_demand_score DESC) <= 1
        ORDER BY city_name
        """
    ).fetchdf()
    scores = df["validated_demand_score"].tolist()
    y_min = max(0, min(scores) - 8)
    y_max = max(scores) + 6

    fig, ax = plt.subplots(figsize=(12, 6.5))
    x_pos = range(len(df))
    bars = ax.bar(x_pos, df["validated_demand_score"], color=df["color_hex"].tolist())
    ax.set_xticks(list(x_pos))
    xlabels = [
        f"{row.city_name}\n{_wrap_label(row.gift_label, width=20)}"
        for row in df.itertuples()
    ]
    ax.set_xticklabels(xlabels, fontsize=9, ha="center")
    ax.set_ylabel("validated_demand_score")
    ax.set_ylim(y_min, y_max)
    ax.set_title(
        "Demo run — top gift per council area\n"
        f"(y-axis zoomed: {y_min:.0f}–{y_max:.0f} to show spread; not fixed 0–100)"
    )
    for bar, row in zip(bars, df.itertuples(), strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + (y_max - y_min) * 0.015,
            f"{row.validated_demand_score:.2f}",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )
    fig.tight_layout()
    path = OUT_DIR / "per-city-top-signal.png"
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_cohort(con: duckdb.DuckDBPyConnection) -> Path:
    demo = con.execute(
        """
        SELECT cohort,
               ROUND(AVG(population_share) * 100, 2) AS avg_population_share_pct
        FROM fact_demographics
        GROUP BY cohort
        ORDER BY avg_population_share_pct DESC
        """
    ).fetchdf()
    scores = con.execute(
        """
        SELECT g.primary_cohort AS cohort,
               ROUND(AVG(s.validated_demand_score), 2) AS avg_gift_score
        FROM v_scored_gifts s
        JOIN dim_gift g ON g.gift_slug = s.gift_slug
        GROUP BY g.primary_cohort
        """
    ).fetchdf()
    merged = demo.merge(scores, on="cohort", how="outer").fillna(0)
    fig, ax1 = plt.subplots(figsize=(11, 5.5))
    x = range(len(merged))
    ax1.bar([i - 0.2 for i in x], merged["avg_population_share_pct"], width=0.4, label="Pop. share %", color="#6366F1")
    ax2 = ax1.twinx()
    ax2.bar(
        [i + 0.2 for i in x],
        merged["avg_gift_score"],
        width=0.4,
        label="Avg gift score",
        color="#10B981",
        alpha=0.85,
    )
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(merged["cohort"], rotation=35, ha="right", fontsize=10)
    ax1.set_ylabel("Mean population share (%)")
    ax2.set_ylabel("Mean validated_demand_score")
    ax2.set_ylim(0, max(merged["avg_gift_score"].max() + 10, 95))
    ax1.set_title("Demo run — cohort mix (demographics) vs mean proxy scores")
    fig.tight_layout()
    path = OUT_DIR / "cohort-breakdown.png"
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_validation_split(con: duckdb.DuckDBPyConnection) -> Path:
    df = con.execute(
        """
        SELECT validation_status, COUNT(*) AS n
        FROM v_scored_gifts
        GROUP BY validation_status
        """
    ).fetchdf()
    colors = {"VALIDATED": "#16A34A", "EMERGING_UNVERIFIED": "#D97706"}
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    pie_colors = [colors.get(s, "#64748B") for s in df["validation_status"]]
    ax.pie(
        df["n"],
        labels=df["validation_status"],
        autopct=lambda pct: f"{pct:.0f}%\n({int(round(pct / 100 * df['n'].sum()))} rows)",
        colors=pie_colors,
        startangle=90,
    )
    ax.set_title(
        "Demo run — validation status\n"
        "(all rows VALIDATED because each has ≥2 proxy sources; not live-market proof)"
    )
    fig.tight_layout()
    path = OUT_DIR / "validation-status-split.png"
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = _connect()
    try:
        paths = [
            chart_top_gifts(con),
            chart_per_city(con),
            chart_cohort(con),
            chart_validation_split(con),
        ]
    finally:
        con.close()
    for p in paths:
        print(p)


if __name__ == "__main__":
    main()