import matplotlib as mpl

# ---------------- 配色（与 mcmplot.colors 一致） ----------------
SCHEME_A = {"blue": "#2B579A", "orange": "#E87722",
            "green": "#6B8E23", "purple": "#8B008B"}
SCHEME_B = {"red": "#C0392B", "blue": "#2980B9",
            "gold": "#F39C12", "green": "#27AE60"}
SCHEME_C = {"deep_blue": "#1A5276", "dark_green": "#117864",
            "deep_purple": "#7D3C98", "dark_red": "#B03A2E"}
SCHEME_D = {"red": "#E74C3C", "navy": "#3B4A6B", "teal": "#1C8C85"}

BLUE = SCHEME_A["blue"]
ORANGE = SCHEME_A["orange"]
GREEN = SCHEME_A["green"]
PURPLE = SCHEME_A["purple"]

_CJK = ["Microsoft YaHei", "SimHei", "SimSun", "KaiTi", "Noto Sans CJK SC"]
_SANS = ["Arial", "DejaVu Sans"]


def _first_available(names):
    from matplotlib import font_manager
    avail = {f.name for f in font_manager.fontManager.ttflist}
    for n in names:
        if n in avail:
            return n
    return None


def fig_style(fontsize=10.5, linewidth=0.9, dpi=300, **kwargs):
    cjk = _first_available(_CJK)
    latin = _first_available(_SANS)
    if cjk:
        mpl.rcParams["font.family"] = "sans-serif"
        mpl.rcParams["font.sans-serif"] = [cjk] + (["DejaVu Sans"] if latin else [])
    elif latin:
        mpl.rcParams["font.family"] = latin
    mpl.rcParams.update({
        "axes.unicode_minus": False,
        "font.size": fontsize,
        "axes.linewidth": linewidth,
        "axes.edgecolor": "#2b2b2b",
        "axes.labelcolor": "#2b2b2b",
        "xtick.direction": "out", "ytick.direction": "out",
        "xtick.color": "#2b2b2b", "ytick.color": "#2b2b2b",
        "xtick.labelsize": fontsize - 1.5, "ytick.labelsize": fontsize - 1.5,
        "legend.frameon": False, "legend.fontsize": fontsize - 2,
        "lines.linewidth": 1.8, "lines.markersize": 4,
        "axes.grid": False,
        "savefig.dpi": dpi, "savefig.bbox": "tight", "savefig.facecolor": "white",
    })
    return cjk
