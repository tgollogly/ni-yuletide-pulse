"""REQ-005, REQ-006: DuckDB engine, schema bootstrap, scoring, assertions."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import duckdb

from src.config import GIFT_COHORTS, LGD_REGISTRY, settings
from src.ingestion.catalog import GIFT_CATALOG
from src.ingestion.trend_signals import SOURCE_TEMPLATES

logger = logging.getLogger(__name__)

_WAREHOUSE_DIR = Path(__file__).resolve().parent


def _read_sql(name: str) -> str:
    return (_WAREHOUSE_DIR / name).read_text(encoding="utf-8")


def _connect() -> duckdb.DuckDBPyConnection:
    settings.warehouse_path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(settings.warehouse_path))


def build_warehouse(
    *,
    demo_rows: list[dict[str, Any]] | None = None,
    signal_rows: list[dict[str, Any]] | None = None,
) -> dict[str, int]:
    from src.ingestion.nisra_demographics import load_demographics
    from src.ingestion.trend_signals import collect_trend_signals

    demo_rows = demo_rows if demo_rows is not None else load_demographics()
    signal_rows = signal_rows if signal_rows is not None else collect_trend_signals()

    con = _connect()
    try:
        con.execute(_read_sql("schema.sql"))
        con.execute(_read_sql("scoring.sql"))

        con.execute("DELETE FROM dim_city")
        for lgd, meta in LGD_REGISTRY.items():
            con.execute(
                "INSERT INTO dim_city VALUES (?, ?, ?)",
                [lgd, meta["name"], meta["color"]],
            )

        con.execute("DELETE FROM dim_cohort")
        for cohort in GIFT_COHORTS:
            con.execute("INSERT INTO dim_cohort VALUES (?)", [cohort])

        con.execute("DELETE FROM dim_gift")
        for gift in GIFT_CATALOG:
            con.execute(
                "INSERT INTO dim_gift VALUES (?, ?, ?)",
                [gift["slug"], gift["label"], gift["cohort"]],
            )

        con.execute("DELETE FROM dim_source")
        for key, family in SOURCE_TEMPLATES.items():
            con.execute("INSERT INTO dim_source VALUES (?, ?)", [key, family])

        con.execute("DELETE FROM fact_demographics")
        for row in demo_rows:
            con.execute(
                """
                INSERT INTO fact_demographics
                (lgd_code, cohort, population_share, households_with_children_pct, source)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    row["lgd_code"],
                    row["cohort"],
                    float(row["population_share"]),
                    float(row.get("households_with_children_pct", 0)),
                    row.get("source", "unknown"),
                ],
            )

        con.execute("DELETE FROM fact_trend_signal")
        for row in signal_rows:
            con.execute(
                """
                INSERT INTO fact_trend_signal
                (lgd_code, gift_slug, source_key, signal_value, captured_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    row["lgd_code"],
                    row["gift_slug"],
                    row["source_key"],
                    float(row["signal_value"]),
                    row.get("captured_at"),
                ],
            )

        _assert_data_quality(con)

        counts = {
            "cities": con.execute("SELECT COUNT(*) FROM dim_city").fetchone()[0],
            "gifts": con.execute("SELECT COUNT(*) FROM dim_gift").fetchone()[0],
            "scored_rows": con.execute("SELECT COUNT(*) FROM v_scored_gifts").fetchone()[0],
        }
        logger.info("Warehouse build complete: %s", counts)
        return counts
    finally:
        con.close()


def _assert_data_quality(con: duckdb.DuckDBPyConnection) -> None:
    """REQ-006: LGD integrity and scoring presence."""
    city_count = con.execute("SELECT COUNT(*) FROM dim_city").fetchone()[0]
    if city_count != 5:
        raise ValueError(f"Expected 5 LGD cities, got {city_count}")

    invalid = con.execute(
        """
        SELECT COUNT(*) FROM fact_trend_signal f
        LEFT JOIN dim_city c ON c.lgd_code = f.lgd_code
        WHERE c.lgd_code IS NULL
        """
    ).fetchone()[0]
    if invalid:
        raise ValueError(f"Trend signals with unknown LGD: {invalid}")

    validated = con.execute(
        "SELECT COUNT(*) FROM v_scored_gifts WHERE validation_status = 'VALIDATED'"
    ).fetchone()[0]
    if validated < 1:
        raise ValueError("No VALIDATED gifts; check >=2 source rule inputs")


def get_connection() -> duckdb.DuckDBPyConnection:
    if not settings.warehouse_path.is_file():
        build_warehouse()
    return _connect()


def query_trending(limit: int = 50) -> list[dict[str, Any]]:
    con = get_connection()
    try:
        rows = con.execute(
            "SELECT * FROM v_trending_gifts LIMIT ?", [limit]
        ).fetchdf()
        return rows.to_dict(orient="records")
    finally:
        con.close()


def query_gift_audit(slug: str) -> list[dict[str, Any]]:
    con = get_connection()
    try:
        rows = con.execute(
            """
            SELECT f.*, s.source_family
            FROM fact_trend_signal f
            JOIN dim_source s ON s.source_key = f.source_key
            WHERE f.gift_slug = ?
            ORDER BY f.lgd_code, f.source_key
            """,
            [slug],
        ).fetchdf()
        return rows.to_dict(orient="records")
    finally:
        con.close()


def query_city_demographics(city_lgd: str) -> list[dict[str, Any]]:
    con = get_connection()
    try:
        rows = con.execute(
            """
            SELECT d.*, c.city_name, c.color_hex
            FROM fact_demographics d
            JOIN dim_city c ON c.lgd_code = d.lgd_code
            WHERE d.lgd_code = ?
            ORDER BY d.cohort
            """,
            [city_lgd],
        ).fetchdf()
        return rows.to_dict(orient="records")
    finally:
        con.close()


def query_scored_gift(slug: str, lgd: str | None = None) -> list[dict[str, Any]]:
    con = get_connection()
    try:
        if lgd:
            rows = con.execute(
                "SELECT * FROM v_scored_gifts WHERE gift_slug = ? AND lgd_code = ?",
                [slug, lgd],
            ).fetchdf()
        else:
            rows = con.execute(
                "SELECT * FROM v_scored_gifts WHERE gift_slug = ?", [slug]
            ).fetchdf()
        return rows.to_dict(orient="records")
    finally:
        con.close()