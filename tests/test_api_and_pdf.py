"""REQ-015: API and PDF tests (REQ-007, REQ-010)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.config import DEFAULT_PDF, settings
from src.reports.pdf_generator import generate_pdf
from src.warehouse.engine import build_warehouse


@pytest.fixture(scope="module")
def client(tmp_path_factory):
  db = tmp_path_factory.mktemp("api") / "warehouse.duckdb"
  settings.warehouse_path = db
  build_warehouse()
  pdf_dir = tmp_path_factory.mktemp("reports")
  settings.warehouse_path = db
  return TestClient(app)


def test_health(client):
  r = client.get("/health")
  assert r.status_code == 200
  body = r.json()
  assert body["status"] == "ok"
  assert "attribution" in body
  assert "disclaimer" in body
  assert "Open Government Licence" in body["attribution"]


def test_trending(client):
  r = client.get("/api/v1/gifts/trending?limit=5")
  assert r.status_code == 200
  data = r.json()
  assert data["count"] >= 1
  assert data["items"][0]["validated_demand_score"] is not None


def test_demographics_belfast(client):
  r = client.get("/api/v1/cities/belfast/demographics")
  assert r.status_code == 200
  assert r.json()["lgd_code"] == "N09000003"


def test_gift_audit(client):
  r = client.get("/api/v1/gifts/board-games/audit")
  assert r.status_code == 200
  assert r.json()["gift_slug"] == "board-games"
  assert len(r.json()["signals"]) >= 2


def test_dashboard(client):
  r = client.get("/dashboard")
  assert r.status_code == 200
  assert "Legal" in r.text
  assert "Open Government Licence" in r.text


def test_pdf_generation(tmp_path_factory):
  db = tmp_path_factory.mktemp("pdf") / "warehouse.duckdb"
  settings.warehouse_path = db
  build_warehouse()
  out = tmp_path_factory.mktemp("out") / "report.pdf"
  path = generate_pdf(out)
  assert path.is_file()
  assert path.stat().st_size > 1000