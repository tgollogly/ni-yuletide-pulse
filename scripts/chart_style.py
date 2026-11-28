"""Cohesive matplotlib style for NI Yuletide Pulse report charts."""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

from src.config import LGD_REGISTRY, STATUS_COLORS

REPO = Path(__file__).resolve().parent.parent
FONT_DIR = REPO / "assets" / "fonts"

CHART_BG = "#F8FAFC"
GRID = "#E2E8F0"
INK = "#0F172A"
MUTED = "#64748B"
GOLD = "#C9A227"


def apply_chart_style() -> None:
    mpl.font_manager.fontManager.addfont(str(FONT_DIR / "Inter-Regular.ttf"))
    mpl.font_manager.fontManager.addfont(str(FONT_DIR / "LibreBaskerville-Bold.ttf"))
    plt.style.use("default")
    mpl.rcParams.update(
        {
            "figure.facecolor": CHART_BG,
            "axes.facecolor": CHART_BG,
            "axes.edgecolor": GRID,
            "axes.labelcolor": INK,
            "axes.titleweight": "normal",
            "axes.titlesize": 14,
            "axes.titlepad": 12,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.6,
            "grid.alpha": 0.8,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "text.color": INK,
            "font.family": "Inter",
            "font.size": 10,
            "figure.dpi": 160,
            "savefig.dpi": 280,
            "savefig.facecolor": CHART_BG,
            "savefig.bbox": "tight",
        }
    )


def chart_title(ax, title: str, subtitle: str | None = None, source: str | None = None) -> None:
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", color=INK, pad=10)
    y = 1.02
    if subtitle:
        ax.text(0, y, subtitle, transform=ax.transAxes, fontsize=10, color=MUTED, va="bottom")
        y += 0.05
    if source:
        ax.text(0, -0.14, source, transform=ax.transAxes, fontsize=8, color=MUTED, va="top")


def city_color_map() -> dict[str, str]:
    return {meta["name"]: meta["color"] for meta in LGD_REGISTRY.values()}


def status_color(status: str) -> str:
    return STATUS_COLORS.get(status, "#94A3B8")