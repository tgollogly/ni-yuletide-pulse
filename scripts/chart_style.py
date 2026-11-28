"""Cohesive matplotlib style for NI Yuletide Pulse report charts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.axes import Axes

from src.config import LGD_REGISTRY, STATUS_COLORS

REPO = Path(__file__).resolve().parent.parent
FONT_DIR = REPO / "assets" / "fonts"

CHART_BG = "#F8FAFC"
GRID = "#E2E8F0"
INK = "#0F172A"
MUTED = "#64748B"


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
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "text.color": INK,
            "font.family": "Inter",
            "font.size": 10,
            "figure.dpi": 160,
            "savefig.dpi": 280,
            "savefig.facecolor": CHART_BG,
        }
    )


def prepare_figure(
    figsize: tuple[float, float],
    title: str,
    subtitle: str | None = None,
    source: str | None = None,
) -> tuple[Figure, Axes]:
    """Figure with non-overlapping title block and bottom source footnote."""
    apply_chart_style()
    bottom = 0.20 if source else 0.14
    fig, ax = plt.subplots(figsize=figsize)
    fig.subplots_adjust(top=0.78, bottom=bottom, left=0.10, right=0.96)
    fig.text(0.10, 0.94, title, fontsize=15, fontweight="bold", color=INK, ha="left", va="top")
    if subtitle:
        fig.text(0.10, 0.885, subtitle, fontsize=10, color=MUTED, ha="left", va="top")
    if source:
        fig.text(0.10, 0.03, source, fontsize=8, color=MUTED, ha="left", va="bottom")
    ax.set_axisbelow(True)
    ax.grid(True, axis="y", color=GRID, linewidth=0.6, alpha=0.85)
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


def city_color_map() -> dict[str, str]:
    return {meta["name"]: meta["color"] for meta in LGD_REGISTRY.values()}


def status_color(status: str) -> str:
    return STATUS_COLORS.get(status, "#94A3B8")


GIFT_LINE_COLORS = [
    "#0072B2",
    "#D55E00",
    "#009E73",
    "#CC79A7",
    "#E69F00",
    "#56B4E9",
]