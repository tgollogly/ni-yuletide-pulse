"""Cohesive matplotlib style for NI Yuletide Pulse report charts."""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import colors as mcolors
from matplotlib.axes import Axes
from matplotlib.figure import Figure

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
SCORE_BAND_SHORT = (
    f"Bands: Strong ≥{SCORE_BAND_STRONG_MIN:g} · Moderate {SCORE_BAND_MODERATE_MIN:g}–69.9 · Weaker <{SCORE_BAND_MODERATE_MIN:g}"
)
GOLD_ACCENT = "#C9A227"

# Okabe–Ito (colour-blind safe)
OKABE_ITO: list[str] = [
    "#0072B2",  # blue
    "#E69F00",  # orange
    "#009E73",  # bluish green
    "#D55E00",  # vermillion
    "#CC79A7",  # reddish purple
    "#56B4E9",  # sky blue
]

GIFT_COLOUR_BY_SLUG: dict[str, str] = {
    "smart-home-speaker": OKABE_ITO[0],
    "board-games": OKABE_ITO[1],
    "craft-gin-set": OKABE_ITO[3],
    "experience-voucher": OKABE_ITO[4],
    "kids-stem-kit": OKABE_ITO[5],
    "thermal-mug": OKABE_ITO[2],
}

GIFT_COLOUR_BY_LABEL: dict[str, str] = {
    "Smart Home Speaker": GIFT_COLOUR_BY_SLUG["smart-home-speaker"],
    "Board Games": GIFT_COLOUR_BY_SLUG["board-games"],
    "Craft Gin Gift Set": GIFT_COLOUR_BY_SLUG["craft-gin-set"],
    "Local Experience Voucher": GIFT_COLOUR_BY_SLUG["experience-voucher"],
    "Kids STEM Kit": GIFT_COLOUR_BY_SLUG["kids-stem-kit"],
    "Insulated Thermal Mug": GIFT_COLOUR_BY_SLUG["thermal-mug"],
}

LIVE_SERIES_COLOUR = "#009E73"
PROXY_SERIES_COLOUR = "#D55E00"
COHORT_POP_COLOUR = "#0072B2"


def score_band(value: float) -> tuple[str, str]:
    for floor, label, colour in SCORE_BANDS:
        if value >= floor:
            return label, colour
    return SCORE_BANDS[-1][1], SCORE_BANDS[-1][2]


def score_band_colour(value: float) -> str:
    return score_band(value)[1]


def festive_score_cmap() -> mcolors.LinearSegmentedColormap:
    """Red → gold → green ramp tuned for ~64–72 score spread (colour-blind friendly)."""
    return mcolors.LinearSegmentedColormap.from_list(
        "yuletide_score",
        ["#B2182B", "#E8A317", "#1A9641"],
        N=256,
    )


def heatmap_text_for_value(value: float, cmap: mcolors.Colormap, vmin: float, vmax: float) -> str:
    t = (value - vmin) / max(vmax - vmin, 1e-6)
    rgba = cmap(np.clip(t, 0, 1))
    return label_contrast_on_bar(mcolors.to_hex(rgba))


def label_contrast_on_bar(colour: str) -> str:
    rgb = mcolors.to_rgb(colour)
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return "white" if lum < 0.52 else INK


def score_band_short_label(value: float) -> str:
    label, _ = score_band(value)
    return {"Strong demand": "Strong", "Moderate": "Moderate", "Weaker": "Weaker"}.get(label, label)


def gift_colour(label: str) -> str:
    return GIFT_COLOUR_BY_LABEL.get(label, OKABE_ITO[0])


def slug_colour(slug: str) -> str:
    return GIFT_COLOUR_BY_SLUG.get(slug, OKABE_ITO[0])


def draw_band_badge(
    ax: Axes,
    x: float,
    y: float,
    value: float,
    *,
    ha: str = "left",
    va: str = "center",
) -> None:
    _, band_colour = score_band(value)
    ax.text(
        x,
        y,
        score_band_short_label(value),
        ha=ha,
        va=va,
        fontsize=10,
        fontweight="700",
        color=INK,
        zorder=6,
        bbox={
            "boxstyle": "round,pad=0.22",
            "facecolor": "white",
            "edgecolor": band_colour,
            "linewidth": 2.0,
            "alpha": 0.95,
        },
    )


def annotate_horizontal_bar_values(ax: Axes, bars, values: list[float]) -> None:
    xlim = ax.get_xlim()[1]
    for bar, val in zip(bars, values, strict=True):
        colour = bar.get_facecolor()
        if isinstance(colour, (tuple, list, np.ndarray)):
            fc = mcolors.to_hex(colour[:3]) if len(colour) >= 3 else "#0072B2"
        else:
            fc = str(colour)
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
) -> tuple[Figure, Axes]:
    """Figure with non-overlapping title block and bottom source footnote."""
    apply_chart_style()
    bottom = 0.20 if source else 0.14
    fig, ax = plt.subplots(figsize=figsize)
    fig.subplots_adjust(top=0.78, bottom=bottom, left=0.12, right=0.96)
    fig.text(0.10, 0.94, title, fontsize=16, fontweight="bold", color=INK, ha="left", va="top")
    if subtitle:
        fig.text(0.10, 0.885, subtitle, fontsize=11, color=MUTED, ha="left", va="top")
    if source:
        fig.text(0.10, 0.03, source, fontsize=8, color=MUTED, ha="left", va="bottom")
    ax.set_axisbelow(True)
    ax.grid(True, axis="y", color=GRID, linewidth=0.6, alpha=0.85)
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


def gift_legend_handles() -> list[tuple[str, str]]:
    return [(label, gift_colour(label)) for label in GIFT_COLOUR_BY_LABEL]


def city_color_map() -> dict[str, str]:
    return {meta["name"]: meta["color"] for meta in LGD_REGISTRY.values()}


def status_color(status: str) -> str:
    return STATUS_COLORS.get(status, "#94A3B8")


GIFT_LINE_COLORS = [GIFT_COLOUR_BY_SLUG[s] for s in GIFT_COLOUR_BY_SLUG]