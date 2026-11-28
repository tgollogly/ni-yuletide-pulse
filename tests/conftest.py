"""Offline tests: use bundled raw snapshots, no live HTTP."""

import pytest

from src.config import settings


@pytest.fixture(autouse=True)
def _offline_ingest(monkeypatch):
    settings.allow_live_fetch = False
    yield
    settings.allow_live_fetch = True