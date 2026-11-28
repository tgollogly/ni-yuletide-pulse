#!/usr/bin/env python3
"""Build assets/report/*.png from data/warehouse.duckdb (run ingest first)."""

from __future__ import annotations

import sys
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


def chart_top_gifts(con: duckdb.DuckDBPyConnection) -> Path:
    df = con.execute(
        """
        SELECT gift_label, ROUND(AVG(validated_demand_score), 2) AS avg_score
        FROM v_scored_gifts
        GROUP BY gift_label, gift_slug
        ORDER BY avg_score DESC
        """
    ).fetchdf()
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh(df["gift_label"][::-1], df["avg_score"][::-1], color="#0EA5E9")
    ax.set_xlabel("Average validated_demand_score (all cities)")
    ax.set_title("Top gift categories — NI overall (2026 run)")
    ax.set_xlim(0, 100)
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
    fig, ax = plt.subplots(figsize=(10, 5))
    colors = df["color_hex"].tolist()
    ax.bar(df["city_name"], df["validated_demand_score"], color=colors)
    for i, row in df.iterrows():
        ax.text(
            i,
            row["validated_demand_score"] + 0.8,
            row["gift_label"].split()[0],
            ha="center",
            fontsize=8,
            rotation=0,
        )
    ax.set_ylabel("Top validated_demand_score per city")
    ax.set_title("Leading gift signal by council area (canonical colours)")
    ax.set_ylim(0, 100)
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
    fig, ax1 = plt.subplots(figsize=(10, 5))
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
    ax1.set_xticklabels(merged["cohort"], rotation=35, ha="right")
    ax1.set_ylabel("Mean population share (%)")
    ax2.set_ylabel("Mean validated_demand_score")
    ax1.set_title("Demographic cohorts: population mix vs gift demand scores")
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
    fig, ax = plt.subplots(figsize=(6, 5))
    pie_colors = [colors.get(s, "#64748B") for s in df["validation_status"]]
    ax.pie(
        df["n"],
        labels=df["validation_status"],
        autopct=lambda pct: f"{pct:.0f}%\n({int(pct / 100 * df['n'].sum())} rows)",
        colors=pie_colors,
        startangle=90,
    )
    ax.set_title("Validation status split (city × gift rows)")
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