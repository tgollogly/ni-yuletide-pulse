"""REQ-007, REQ-009: FastAPI app, lifespan, dashboard, static assets."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from src import __version__
from src.api.routers import demographics, gifts, pipeline, reports
from src.api.schemas import ApiMetadata
from src.config import (
    ASSETS_DIR,
    LEGAL_DISCLAIMER_SHORT,
    LGD_REGISTRY,
    OGL_ATTRIBUTION,
    STATUS_COLORS,
    settings,
)
from src.warehouse.engine import build_warehouse, get_connection


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not settings.warehouse_path.is_file():
        build_warehouse()
    else:
        # Validate connection
        con = get_connection()
        con.close()
    yield


app = FastAPI(
    title="NI Yuletide Pulse",
    description=LEGAL_DISCLAIMER_SHORT,
    version=__version__,
    lifespan=lifespan,
)

if ASSETS_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")

app.include_router(gifts.router)
app.include_router(demographics.router)
app.include_router(reports.router)
app.include_router(pipeline.router)


@app.get("/", response_model=ApiMetadata)
def api_metadata() -> ApiMetadata:
    return ApiMetadata(name="NI Yuletide Pulse", version=__version__)


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard() -> str:
    """REQ-009: Color-coded dashboard with disclaimer and OGL."""
    city_badges = "".join(
        f'<span style="background:{m["color"]};color:#fff;padding:4px 10px;margin:4px;border-radius:6px;">'
        f'{m["name"]} ({lgd})</span>'
        for lgd, m in LGD_REGISTRY.items()
    )
    status_badges = "".join(
        f'<span style="background:{c};color:#fff;padding:4px 8px;margin:4px;border-radius:4px;">{k}</span>'
        for k, c in STATUS_COLORS.items()
    )
    hero = "/assets/hero-ni-yuletide-pulse.png" if (ASSETS_DIR / "hero-ni-yuletide-pulse.png").is_file() else ""
    hero_img = f'<img src="{hero}" alt="NI Yuletide Pulse" style="max-width:100%;border-radius:12px;" />' if hero else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>NI Yuletide Pulse Dashboard</title>
  <meta name="description" content="{LEGAL_DISCLAIMER_SHORT[:120]}..." />
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; background: #0f172a; color: #e2e8f0; }}
  </style>
</head>
<body>
  <h1>NI Yuletide Pulse</h1>
  {hero_img}
  <p><em>{OGL_ATTRIBUTION}</em></p>
  <div style="background:#1e293b;padding:1rem;border-radius:8px;margin:1rem 0;">
    <strong>Legal &amp; Analytical Disclaimer</strong>
    <p>{LEGAL_DISCLAIMER_SHORT}</p>
  </div>
  <h2>Cities (REQ-001 palette)</h2>
  <div>{city_badges}</div>
  <h2>Status badges</h2>
  <div>{status_badges}</div>
  <h2>API</h2>
  <ul>
    <li><a href="/docs">OpenAPI docs</a></li>
    <li><a href="/api/v1/gifts/trending">Trending gifts</a></li>
    <li><a href="/health">Health</a></li>
    <li><a href="/api/v1/reports/pdf/download">Download PDF report</a></li>
  </ul>
</body>
</html>"""


def create_app() -> FastAPI:
    return app