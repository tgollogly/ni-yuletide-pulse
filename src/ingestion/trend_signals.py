"""REQ-003, REQ-004: Multi-source trend signal collectors (live-first)."""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import LGD_REGISTRY, RAW_DIR, settings
from src.ingestion.http_client import DIAGNOSTICS, reset_diagnostics
from src.ingestion.catalog import GIFT_CATALOG
from src.ingestion.live_sources import (
    fetch_all_wikimedia,
    fetch_google_trends_for_gifts,
    fetch_opendata_ni_signal,
    fetch_reddit_pulse,
)

logger = logging.getLogger(__name__)

SOURCE_TEMPLATES: dict[str, str] = {
    "google_trends": "google_trends_proxy",
    "wikimedia_pageviews": "wikimedia",
    "reddit_ukni": "reddit",
    "discoverni_opendata": "discoverni",
}


def _synthetic_signal(
    lgd: str, gift_slug: str, source_key: str, base: float
) -> dict[str, Any]:
    """Deterministic fallback only when live signals unavailable (not POS sales)."""
    seed = sum(ord(c) for c in lgd + gift_slug + source_key) % 97
    intensity = round(min(1.0, base + (seed / 100.0)), 4)
    return {
        "lgd_code": lgd,
        "gift_slug": gift_slug,
        "source_key": source_key,
        "signal_value": intensity,
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "live_enriched": False,
        "signal_origin": "proxy_fallback",
    }


def _wikimedia_intensity(series: list[dict[str, Any]] | None) -> float | None:
    """
    Log-scaled mean of recent daily views (not peak-normalised — that punished steady
    high-traffic articles such as Board_game).
    """
    if not series:
        return None
    views = [p["views"] for p in series if p.get("views") is not None]
    if not views:
        return None
    import math

    recent = views[-14:]
    avg = sum(recent) / len(recent)
    # Soft cap ~3k daily views for gift-topic articles on en.wikipedia
    return round(min(1.0, math.log1p(avg) / math.log1p(3000)), 4)


def _snapshot_dir(fetched_at: str) -> Path:
    slug = fetched_at.replace(":", "").replace("-", "")[:15]
    return RAW_DIR / "snapshots" / slug


def collect_trend_signals(*, use_live: bool | None = None) -> list[dict[str, Any]]:
    """Gather signals from ≥2 families per gift; prefer live public APIs."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    use_live = settings.allow_live_fetch if use_live is None else use_live
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    reset_diagnostics()
    live_meta: dict[str, Any] = {"fetched_at": fetched_at, "use_live": use_live, "sources": {}}
    wiki_series: dict[str, list[dict[str, Any]]] = {}
    trends: dict[str, float] = {}
    reddit_val: float | None = None
    opendata_val: float | None = None

    if use_live:
        wiki_series, live_meta["sources"]["wikimedia"] = fetch_all_wikimedia()
        trends, live_meta["sources"]["google_trends"] = fetch_google_trends_for_gifts()
        reddit_val, live_meta["sources"]["reddit"] = fetch_reddit_pulse()
        opendata_val, live_meta["sources"]["opendata_ni"] = fetch_opendata_ni_signal()
    else:
        cache = RAW_DIR / "trend_signals_snapshot.json"
        if cache.is_file():
            return json.loads(cache.read_text(encoding="utf-8"))

    bases = {
        "google_trends": 0.45,
        "wikimedia_pageviews": 0.5,
        "reddit_ukni": 0.4,
        "discoverni_opendata": 0.35,
    }

    rows: list[dict[str, Any]] = []
    for lgd in LGD_REGISTRY:
        for gift in GIFT_CATALOG:
            slug = gift["slug"]
            for source_key, base in bases.items():
                signal = _synthetic_signal(lgd, slug, source_key, base)
                if source_key == "wikimedia_pageviews":
                    intensity = _wikimedia_intensity(wiki_series.get(slug))
                    if intensity is not None:
                        signal["signal_value"] = intensity
                        signal["live_enriched"] = True
                        signal["signal_origin"] = "wikimedia_pageviews_live"
                if source_key == "google_trends" and slug in trends:
                    signal["signal_value"] = round(trends[slug], 4)
                    signal["live_enriched"] = True
                    signal["signal_origin"] = "google_trends_live"
                if source_key == "reddit_ukni" and reddit_val is not None:
                    signal["signal_value"] = round(reddit_val, 4)
                    signal["live_enriched"] = True
                    signal["signal_origin"] = "reddit_ukni_live"
                elif source_key == "reddit_ukni" and reddit_val is None:
                    # Flat neutral when Reddit is blocked — avoid LGD-hash noise in scores
                    signal["signal_value"] = round(base, 4)
                    signal["live_enriched"] = False
                    signal["signal_origin"] = "proxy_fallback_reddit_blocked"
                if source_key == "discoverni_opendata" and opendata_val is not None:
                    signal["signal_value"] = round(opendata_val, 4)
                    signal["live_enriched"] = True
                    signal["signal_origin"] = "opendata_ni_package_live"
                rows.append(signal)

    live_count = sum(1 for r in rows if r.get("live_enriched"))
    live_meta["live_enriched_rows"] = live_count
    live_meta["total_rows"] = len(rows)
    live_meta["fetch_diagnostics"] = DIAGNOSTICS.summary_by_host()

    snap_dir = _snapshot_dir(fetched_at)
    snap_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = snap_dir / "fetch_manifest.json"
    manifest_path.write_text(json.dumps(live_meta, indent=2), encoding="utf-8")
    (snap_dir / "trend_signals.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    if wiki_series:
        (snap_dir / "wikimedia_pageview_series.json").write_text(
            json.dumps(wiki_series, indent=2), encoding="utf-8"
        )

    cache_file = RAW_DIR / "trend_signals_snapshot.json"
    cache_file.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (RAW_DIR / "latest_snapshot.txt").write_text(str(snap_dir.relative_to(RAW_DIR)), encoding="utf-8")

    logger.info(
        "Collected %s trend signal rows (%s live-enriched); snapshot %s",
        len(rows),
        live_count,
        snap_dir,
    )
    return rows


def gift_catalog() -> list[dict[str, str]]:
    return list(GIFT_CATALOG)


# Backward compatibility for imports
__all__ = ["GIFT_CATALOG", "SOURCE_TEMPLATES", "collect_trend_signals", "gift_catalog"]