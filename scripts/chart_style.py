"""Cohesive matplotlib style for NI Yuletide Pulse report charts."""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import colors as mcolors
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch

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
            "font.size": 12,
            "axes.titlesize": 13,
            "axes.labelsize": 12,
            "xtick.labelsize": 12,
            "ytick.labelsize": 12,
            "legend.fontsize": 11,
            "figure.dpi": 160,
            "savefig.dpi": 280,
            "savefig.facecolor": CHART_BG,
        }
    )


# Fixed 0–100 score bands (same meaning on every demand chart)
SCORE_BAND_STRONG_MIN = 70.0
SCORE_BAND_MODERATE_MIN = 67.0
SCORE_BANDS: tuple[tuple[float, str, str], ...] = (
    (SCORE_BAND_STRONG_MIN, "Strong demand", "#007A5E"),
    (SCORE_BAND_MODERATE_MIN, "Moderate", "#C58800"),
    (0.0, "Weaker", "#A8B0BC"),
)
SCORE_BAND_CAPTION = (
    f"Score bands on 0–100 scale: Strong ≥{SCORE_BAND_STRONG_MIN:g}, "
    f"Moderate {SCORE_BAND_MODERATE_MIN:g}–{SCORE_BAND_STRONG_MIN - 0.01:.2f}, "
    f"Weaker <{SCORE_BAND_MODERATE_MIN:g}"
)


def score_band(value: float) -> tuple[str, str]:
    for floor, label, colour in SCORE_BANDS:
        if value >= floor:
            return label, colour
    return SCORE_BANDS[-1][1], SCORE_BANDS[-1][2]


def score_band_colour(value: float) -> str:
    return score_band(value)[1]


def score_heatmap_norm() -> tuple[mcolors.BoundaryNorm, mcolors.ListedColormap]:
    bounds = [0.0, SCORE_BAND_MODERATE_MIN, SCORE_BAND_STRONG_MIN, 100.01]
    cmap = mcolors.ListedColormap([SCORE_BANDS[2][2], SCORE_BANDS[1][2], SCORE_BANDS[0][2]])
    return mcolors.BoundaryNorm(bounds, cmap.N), cmap


def label_contrast_on_bar(colour: str) -> str:
    rgb = mcolors.to_rgb(colour)
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return "white" if lum < 0.52 else INK


def add_score_band_legend(fig: Figure, *, y: float = 0.835) -> None:
    ordered = list(reversed(SCORE_BANDS))
    handles = [Patch(facecolor=c, edgecolor="none", label=f"{lab} ({_band_range_text(f)})") for f, lab, c in ordered]
    fig.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(0.10, y),
        ncol=3,
        frameon=False,
        handleheight=1.1,
        handlelength=1.4,
        columnspacing=1.2,
    )


def _band_range_text(floor: float) -> str:
    if floor >= SCORE_BAND_STRONG_MIN:
        return f"≥{floor:g}"
    if floor >= SCORE_BAND_MODERATE_MIN:
        return f"{floor:g}–{SCORE_BAND_STRONG_MIN - 0.01:.1f}"
    return f"<{SCORE_BAND_MODERATE_MIN:g}"


def annotate_horizontal_bar_values(ax: Axes, bars, values: list[float]) -> None:
    xlim = ax.get_xlim()[1]
    for bar, val in zip(bars, values, strict=True):
        colour = bar.get_facecolor()
        if isinstance(colour, (tuple, list, np.ndarray)):
            fc = mcolors.to_hex(colour[:3]) if len(colour) >= 3 else score_band_colour(val)
        else:
            fc = score_band_colour(val)
        inside = val > xlim * 0.18
        x = val - 0.8 if inside else val + 0.6
        ha = "right" if inside else "left"
        ax.text(
            x,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.1f}",
            va="center",
            ha=ha,
            fontsize=13,
            fontweight="600",
            color=label_contrast_on_bar(fc) if inside else INK,
            zorder=5,
        )


def prepare_figure(
    figsize: tuple[float, float],
    title: str,
    subtitle: str | None = None,
    source: str | None = None,
    *,
    with_score_legend: bool = False,
) -> tuple[Figure, Axes]:
    """Figure with non-overlapping title block and bottom source footnote."""
    apply_chart_style()
    top = 0.72 if with_score_legend else 0.78
    bottom = 0.20 if source else 0.14
    fig, ax = plt.subplots(figsize=figsize)
    fig.subplots_adjust(top=top, bottom=bottom, left=0.12, right=0.96)
    fig.text(0.10, 0.94, title, fontsize=16, fontweight="bold", color=INK, ha="left", va="top")
    if subtitle:
        fig.text(0.10, 0.885, subtitle, fontsize=12, color=MUTED, ha="left", va="top")
    if with_score_legend:
        add_score_band_legend(fig)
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