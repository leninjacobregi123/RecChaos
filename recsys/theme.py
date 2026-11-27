"""RecChaos chart theme: the brand palette from docs/brand.md for matplotlib.

Sky blue = baseline / healthy series, red = fault window or failing series only,
grey for everything else.
"""
import matplotlib.pyplot as plt

INK = "#0A0E17"
SKY = "#0EA5E9"
SKY_DEEP = "#0369A1"
RED = "#DC2626"
GREY = "#64748B"
LINE = "#E3E8EF"
SURFACE = "#FFFFFF"


def use_theme() -> None:
    """Apply the light (paper white) RecChaos style to all following plots."""
    plt.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "axes.edgecolor": LINE,
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.prop_cycle": plt.cycler(color=[SKY, GREY, INK]),
        "grid.color": LINE,
        "text.color": INK,
        "xtick.color": GREY,
        "ytick.color": GREY,
        "font.size": 11,
    })
