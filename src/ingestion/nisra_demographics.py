"""REQ-002, REQ-004: NISRA / OpenDataNI demographic loader (live-first)."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import GIFT_COHORTS, LGD_REGISTRY, RAW_DIR, settings
from src.ingestion.nisra_jsonstat import fetch_live_demographics

logger = logging.getLogger(__name__)

FALLBACK_DEMOGRAPHICS: list[dict[str, Any]] = []
for lgd, meta in LGD_REGISTRY.items():
    for i, cohort in enumerate(GIFT_COHORTS):
        FALLBACK_DEMOGRAPHICS.append(
            {
                "lgd_code": lgd,
                "city_name": meta["name"],
                "cohort": cohort,
                "population_share": round(0.08 + (i % 5) * 0.02, 4),
                "median_age_band": cohort,
                "households_with_children_pct": round(0.25 + (i % 4) * 0.05, 4),
                "source": "nisra_opendatani_fallback",
                "live_enriched": False,
            }
        )


def _cache_path() -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    return RAW_DIR / "demographics_snapshot.json"


def load_demographics(*, use_cache: bool = True, use_live: bool | None = None) -> list[dict[str, Any]]:
    """
    Load aggregated demographic rows. Live: NISRA PxStat MYE01T09 JSON-stat (OGL).
  Falls back to committed snapshot, then deterministic fallback.
    """
    use_live = settings.allow_live_fetch if use_live is None else use_live
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if use_live:
        rows, meta = fetch_live_demographics()
        if rows:
            for row in rows:
                row["live_enriched"] = True
                row["fetched_at"] = fetched_at
            _write_snapshot(rows, meta, fetched_at)
            logger.info("Loaded %s live NISRA demographic rows (year %s)", len(rows), meta.get("year"))
            return rows
        logger.warning("Live NISRA demographics unavailable: %s", meta)

    if use_cache:
        cache = _cache_path()
        if cache.is_file():
            try:
                data = json.loads(cache.read_text(encoding="utf-8"))
                if isinstance(data, list) and data:
                    logger.info("Loaded demographics from cache (%s rows)", len(data))
                    return data
            except (json.JSONDecodeError, OSError) as exc:
                logger.warning("Demographics cache invalid: %s", exc)

    rows = list(FALLBACK_DEMOGRAPHICS)
    _cache_path().write_text(json.dumps(rows, indent=2), encoding="utf-8")
    logger.info("Wrote demographics fallback snapshot")
    return rows


def _write_snapshot(rows: list[dict[str, Any]], meta: dict[str, Any], fetched_at: str) -> None:
    cache = _cache_path()
    cache.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    slug = fetched_at.replace(":", "").replace("-", "")[:15]
    snap_dir = RAW_DIR / "snapshots" / slug
    snap_dir.mkdir(parents=True, exist_ok=True)
    (snap_dir / "demographics.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (snap_dir / "demographics_fetch.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def parse_demographics_payload(payload: Any) -> list[dict[str, Any]]:
    """Safe parser for external CSV/JSON shapes (REQ-002)."""
    if not payload:
        return []
    if isinstance(payload, list):
        return [r for r in payload if isinstance(r, dict) and r.get("lgd_code")]
    if isinstance(payload, dict) and "records" in payload:
        recs = payload["records"]
        if isinstance(recs, list):
            return parse_demographics_payload(recs)
    return []