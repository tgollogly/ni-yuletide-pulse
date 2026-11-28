"""REQ-015: Security and compliance (REQ-008, REQ-012, REQ-013)."""

import re

from fastapi.testclient import TestClient

from src.api.main import app
from src.config import LEGAL_DISCLAIMER_SHORT, OGL_ATTRIBUTION
from src.ingestion.trend_signals import _host_allowed, _fetch_json

client = TestClient(app)


def test_ogl_in_readme_pending():
  from pathlib import Path

  readme = Path("README.md").read_text(encoding="utf-8")
  assert "Open Government Licence" in readme
  assert "MIT" in readme


def test_legal_disclaimer_file():
  from pathlib import Path

  text = Path("LEGAL_DISCLAIMER.md").read_text(encoding="utf-8")
  assert "not" in text.lower()
  assert "personal data" in text.lower()


def test_api_disclaimer_on_root():
  r = client.get("/")
  assert r.status_code == 200
  assert r.json()["disclaimer"] == LEGAL_DISCLAIMER_SHORT


def test_invalid_slug_rejected():
  r = client.get("/api/v1/gifts/INVALID_SLUG!/audit")
  assert r.status_code == 400


def test_ingest_allowlist_req013():
  assert _host_allowed("https://www.reddit.com/r/northernireland.json")
  assert not _host_allowed("https://evil.example.com/data")


def test_fetch_blocks_disallowed():
  assert _fetch_json("https://evil.example.com/steal", retries=1) is None


def test_slug_pattern():
  assert re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", "board-games")