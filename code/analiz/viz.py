"""Ortak sekil stili (tum makaleler). Dergi bicimi: Arial 8 pt, panel harfleri, Okabe-Ito paleti
(renk korlugune dayanikli; dataviz dogrulayicisi 14 Ekim 2026: tum kontroller gecti), PNG 600 dpi + PDF.
Kategorik sira sabittir: 1 mavi, 2 vermilyon, 3 yesil-mavi, 4 turuncu, 5 pembe-mor, 6 acik mavi.
"""
import os
import string
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

SERIES = ["#0072B2", "#D55E00", "#009E73", "#E69F00", "#CC79A7", "#56B4E9", "#000000", "#999999"]
TEXT, TEXT2, GRID = "#000000", "#444444", "#d9d9d9"
FUEL, BEV, FLEET, REF = SERIES[1], SERIES[2], SERIES[0], SERIES[3]   # anlam bazli sabit renkler

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "legend.fontsize": 7.5,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
    "axes.edgecolor": TEXT, "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "xtick.color": TEXT, "ytick.color": TEXT, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 3, "ytick.major.size": 3, "xtick.direction": "out", "ytick.direction": "out",
    "axes.labelcolor": TEXT, "text.color": TEXT, "legend.frameon": False, "legend.handlelength": 2.0,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.4, "axes.axisbelow": True,
    "lines.linewidth": 1.4, "lines.markersize": 4.5, "lines.markeredgewidth": 0.6,
    "figure.dpi": 150, "savefig.dpi": 600, "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
    "pdf.fonttype": 42, "ps.fonttype": 42, "mathtext.default": "regular",
})
# Elsevier tek sutun 90 mm, 1,5 sutun 140 mm, cift sutun 190 mm
W1, W15, W2 = 3.54, 5.51, 7.48


def fig(w=W15, h=2.6, ncols=1, nrows=1, **kw):
    f, ax = plt.subplots(nrows, ncols, figsize=(w, h), **kw)
    return f, ax


def panel(ax, i, x=-0.12, y=1.04):
    """Panel harfi (a), (b), ... eksenin sol ustune."""
    ax.text(x, y, "(" + string.ascii_lowercase[i] + ")", transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom", ha="left")


def year_axis(ax, yrs):
    ax.set_xticks(yrs)
    ax.set_xticklabels([str(y) for y in yrs])
    ax.set_xlim(yrs[0] - 0.3, yrs[-1] + 0.3)


def int_axis(ax, axis="y"):
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_locator(MaxNLocator(integer=True))


def save(f, path):
    """PNG (600 dpi) ve PDF (vektor) olarak kaydet."""
    root, _ = os.path.splitext(path)
    f.savefig(root + ".png")
    f.savefig(root + ".pdf")
    plt.close(f)
