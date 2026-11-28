"""Wikimedia signal must not collapse high stable viewership."""

import math

from src.ingestion.trend_signals import _wikimedia_intensity


def test_wikimedia_not_peak_normalised():
    """Peak-normalised score would be recent/peak; log scale keeps steady traffic high."""
    peaky = [{"views": 5000}] * 30 + [{"views": 500}] * 29
    steady = [{"views": 500}] * 59
    peaky_score = _wikimedia_intensity(peaky)
    steady_score = _wikimedia_intensity(steady)
    assert steady_score is not None and peaky_score is not None
    assert abs(steady_score - peaky_score) < 0.02
    peak_norm = (500 / 5000)  # legacy behaviour
    log_norm = math.log1p(500) / math.log1p(3000)
    assert steady_score > peak_norm
    assert abs(steady_score - round(min(1.0, log_norm), 4)) < 0.01