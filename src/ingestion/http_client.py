"""REQ-013: Allowlisted HTTP with per-host diagnostics."""

from __future__ import annotations

import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Any

from src.config import INGEST_ALLOWLIST_HOSTS, settings

logger = logging.getLogger(__name__)

USER_AGENT = (
    "ni-yuletide-pulse/0.2 "
    "(open research; https://github.com/tgollogly/ni-yuletide-pulse; contact via GitHub)"
)


@dataclass
class FetchRecord:
    host: str
    url: str
    ok: bool
    status_code: int | None = None
    error: str | None = None
    bytes_read: int = 0
    elapsed_ms: float = 0.0


@dataclass
class FetchDiagnostics:
    records: list[FetchRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"fetches": [asdict(r) for r in self.records]}

    def summary_by_host(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for r in self.records:
            bucket = out.setdefault(
                r.host,
                {"attempts": 0, "ok": 0, "last_status": None, "last_error": None},
            )
            bucket["attempts"] += 1
            if r.ok:
                bucket["ok"] += 1
            if r.status_code is not None:
                bucket["last_status"] = r.status_code
            if r.error:
                bucket["last_error"] = r.error
        return out


DIAGNOSTICS = FetchDiagnostics()


def reset_diagnostics() -> None:
    DIAGNOSTICS.records.clear()


def _host_allowed(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    return host in INGEST_ALLOWLIST_HOSTS


def fetch_bytes(
    url: str,
    *,
    method: str = "GET",
    body: bytes | None = None,
    content_type: str | None = None,
    retries: int | None = None,
) -> tuple[bytes | None, FetchRecord]:
    host = urllib.parse.urlparse(url).hostname or "unknown"
    if not _host_allowed(url):
        rec = FetchRecord(host=host, url=url, ok=False, error="host_not_allowlisted")
        DIAGNOSTICS.records.append(rec)
        logger.warning("Blocked non-allowlisted URL: %s", url)
        return None, rec

    retries = retries if retries is not None else settings.ingest_max_retries
    headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if content_type:
        headers["Content-Type"] = content_type

    last_exc: str | None = None
    status: int | None = None
    t0 = time.perf_counter()
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=body, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=settings.fetch_timeout_seconds) as resp:
                data = resp.read()
                elapsed = (time.perf_counter() - t0) * 1000
                rec = FetchRecord(
                    host=host,
                    url=url,
                    ok=True,
                    status_code=getattr(resp, "status", 200),
                    bytes_read=len(data),
                    elapsed_ms=round(elapsed, 2),
                )
                DIAGNOSTICS.records.append(rec)
                logger.info("Fetch OK %s %s (%s bytes)", host, rec.status_code, len(data))
                return data, rec
        except urllib.error.HTTPError as exc:
            status = exc.code
            last_exc = f"HTTP {exc.code} {exc.reason}"
            logger.warning("Fetch HTTP %s for %s (attempt %s)", last_exc, host, attempt + 1)
            if exc.code in {403, 404, 429}:
                break
            time.sleep(2**attempt)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_exc = type(exc).__name__ + ": " + str(exc)
            logger.warning("Fetch failed %s for %s: %s", host, attempt + 1, last_exc)
            time.sleep(2**attempt)

    elapsed = (time.perf_counter() - t0) * 1000
    rec = FetchRecord(
        host=host,
        url=url,
        ok=False,
        status_code=status,
        error=last_exc or "unknown_error",
        elapsed_ms=round(elapsed, 2),
    )
    DIAGNOSTICS.records.append(rec)
    return None, rec


def fetch_json(
    url: str,
    *,
    method: str = "GET",
    body: dict[str, Any] | None = None,
    retries: int | None = None,
) -> tuple[Any | None, FetchRecord]:
    payload = json.dumps(body).encode("utf-8") if body is not None else None
    data, rec = fetch_bytes(
        url,
        method=method,
        body=payload,
        content_type="application/json" if payload else None,
        retries=retries,
    )
    if data is None:
        return None, rec
    try:
        return json.loads(data.decode("utf-8")), rec
    except json.JSONDecodeError as exc:
        rec.ok = False
        rec.error = f"json_decode: {exc}"
        return None, rec


def host_allowed(url: str) -> bool:
    return _host_allowed(url)