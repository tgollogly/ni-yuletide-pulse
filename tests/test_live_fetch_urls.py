"""Regression: Wikimedia Pageviews project path must be en.wikipedia (not .org suffix)."""


def test_wikimedia_url_uses_en_wikipedia_project_segment():
    from src.ingestion.live_sources import WIKIMEDIA_BASE

    assert "en.wikipedia/all-access" in WIKIMEDIA_BASE
    assert "en.wikipedia.org" not in WIKIMEDIA_BASE