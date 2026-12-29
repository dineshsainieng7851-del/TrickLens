"""Shared matplotlib style for all TrickLens report figures (static PNGs, light mode).

Colours: validated default categorical slots in fixed order (slot 1 blue, slot 2 orange, ...);
text in neutral inks, recessive grid. One series -> SERIES[0], two -> SERIES[:2], never cycled.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

from src.config import FIGURES_DIR

SURFACE = "#ffffff"
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"
SERIES = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")


def apply_style() -> None:
    """Set rcParams once per notebook."""
    plt.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "axes.edgecolor": GRID,
            "axes.labelcolor": TEXT_SECONDARY,
            "axes.titlecolor": TEXT_PRIMARY,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelsize": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": TEXT_SECONDARY,
            "ytick.color": TEXT_SECONDARY,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.frameon": False,
            "legend.fontsize": 9,
            "font.size": 10,
            "figure.dpi": 110,
            "savefig.dpi": 160,
            "savefig.bbox": "tight",
        }
    )


def barh(ax, labels, values, color: str = SERIES[0], fmt: str = "{:,.0f}") -> None:
    """Horizontal bars, largest on top, value labels at the bar ends in text ink."""
    labels, values = list(labels)[::-1], list(values)[::-1]
    bars = ax.barh(labels, values, color=color, height=0.65, edgecolor=SURFACE, linewidth=2)
    ax.grid(axis="y", visible=False)
    vmax = max(values) if values else 0
    for bar, v in zip(bars, values, strict=True):
        ax.text(
            bar.get_width() + vmax * 0.01,
            bar.get_y() + bar.get_height() / 2,
            fmt.format(v),
            va="center",
            fontsize=8,
            color=TEXT_SECONDARY,
        )
    ax.set_xlim(0, vmax * 1.12 if vmax else 1)


def save(fig, name: str, folder: Path = FIGURES_DIR) -> Path:
    """Save to report/figures/<name>.png and return the path."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.png"
    fig.savefig(path)
    return path
