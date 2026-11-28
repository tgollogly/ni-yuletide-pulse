"""Live collectors for Wikimedia, OpenDataNI, Reddit, Google Trends."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from src.ingestion.http_client import fetch_json
from src.ingestion.catalog import GIFT_CATALOG, GIFT_WIKI_ARTICLE

logger = logging.getLogger(__name__)

WIKIMEDIA_BASE = (
    "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
    "en.wikipedia/all-access/user/{article}/daily/{start}/{end}"
)

REDDIT_URLS = (
    "https://www.reddit.com/r/northernireland/hot.json?limit=10",
    "https://old.reddit.com/r/northernireland/hot.json?limit=10",
)

OPENDATA_PACKAGE = "https://admin.opendatani.gov.uk/api/3/action/package_show?id=mye01t09"


def _date_range(days: int = 59) -> tuple[str, str]:
    end = datetime.now(timezone.utc).date()
    start = end - timedelta(days=days)
    return start.strftime("%Y%m%d"), end.strftime("%Y%m%d")


def fetch_wikimedia_series(article: str, *, days: int = 59) -> tuple[list[dict[str, Any]] | None, dict[str, Any]]:
    start, end = _date_range(days)
    url = WIKIMEDIA_BASE.format(article=article, start=start, end=end)
    payload, rec = fetch_json(url)
    meta = {
        "article": article,
        "url": url,
        "ok": rec.ok,
        "status_code": rec.status_code,
        "error": rec.error,
    }
    if not payload:
        return None, meta
    items = payload.get("items") or []
    series = [
        {
            "date": item["timestamp"][:8],
            "views": int(item.get("views", 0)),
        }
        for item in items
    ]
    meta["points"] = len(series)
    meta["last_views"] = series[-1]["views"] if series else None
    return series, meta


def fetch_all_wikimedia() -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    out: dict[str, list[dict[str, Any]]] = {}
    meta: dict[str, Any] = {"gifts": {}}
    for gift in GIFT_CATALOG:
        slug = gift["slug"]
        article = GIFT_WIKI_ARTICLE[slug]
        series, m = fetch_wikimedia_series(article)
        meta["gifts"][slug] = m
        if series:
            out[slug] = series
    return out, meta


def fetch_reddit_pulse() -> tuple[float | None, dict[str, Any]]:
    for url in REDDIT_URLS:
        payload, rec = fetch_json(url, retries=1)
        if payload and isinstance(payload.get("data"), dict):
            n = len(payload["data"].get("children", []))
            return min(1.0, 0.2 + n * 0.04), {"url": url, "ok": True, "posts": n, "status_code": rec.status_code}
    return None, {"ok": False, "urls_tried": list(REDDIT_URLS), "error": "reddit_blocked_or_unavailable"}


def fetch_opendata_ni_signal() -> tuple[float | None, dict[str, Any]]:
    payload, rec = fetch_json(OPENDATA_PACKAGE)
    meta = {"url": OPENDATA_PACKAGE, "ok": rec.ok, "status_code": rec.status_code, "error": rec.error}
    if not payload or not payload.get("success"):
        return None, meta
    result = payload.get("result") or {}
    resources = len(result.get("resources") or [])
    val = min(1.0, resources / 10.0)
    meta["resources"] = resources
    return val, meta


def fetch_google_trends_keyword(keyword: str) -> tuple[float | None, dict[str, Any]]:
    """Optional pytrends; returns None on rate-limit or import failure."""
    meta: dict[str, Any] = {"keyword": keyword, "geo": "GB-NIR"}
    try:
        from pytrends.request import TrendReq  # type: ignore[import-not-found]
    except ImportError:
        meta["error"] = "pytrends_not_installed"
        return None, meta
    try:
        client = TrendReq(hl="en-GB", tz=360, timeout=(10, 25), retries=1, backoff_factor=0.4)
        client.build_payload([keyword], geo="GB-NIR", timeframe="today 3-m")
        frame = client.interest_over_time()
        if frame is None or frame.empty:
            meta["error"] = "empty_frame"
            return None, meta
        col = keyword if keyword in frame.columns else frame.columns[0]
        latest = float(frame[col].iloc[-1])
        meta["ok"] = True
        meta["latest_index"] = latest
        return min(1.0, latest / 100.0), meta
    except Exception as exc:
        meta["error"] = f"{type(exc).__name__}: {exc}"
        return None, meta


def fetch_google_trends_for_gifts() -> tuple[dict[str, float], dict[str, Any]]:
    keywords = {
        "smart-home-speaker": "smart speaker",
        "board-games": "board games",
        "craft-gin-set": "gin gift",
        "experience-voucher": "experience voucher",
        "kids-stem-kit": "stem toys",
        "thermal-mug": "travel mug",
    }
    values: dict[str, float] = {}
    meta: dict[str, Any] = {"gifts": {}}
    for slug, kw in keywords.items():
        val, m = fetch_google_trends_keyword(kw)
        meta["gifts"][slug] = m
        if val is not None:
            values[slug] = val
    return values, meta