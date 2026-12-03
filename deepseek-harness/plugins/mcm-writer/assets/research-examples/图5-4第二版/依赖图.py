# -*- coding: utf-8 -*-
"""绘制图5-4第二版的三个SHAP依赖图。

期限和发行规模使用弱化的逐样本散点、LOWESS趋势及Bootstrap 95%置信带；
发行年份按年份报告均值与Bootstrap 95%置信区间。三图只输出独立SVG，
组图装配由同目录的拼装脚本另行完成。
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator
from statsmodels.nonparametric.smoothers_lowess import lowess


SCRIPT_DIR = Path(__file__).resolve().parent
CACHE_FILE = SCRIPT_DIR / "SHAP高密度热图数据.npz"

OUT = {
    "maturity": SCRIPT_DIR / "b_依赖_期限.svg",
    "amount": SCRIPT_DIR / "c_依赖_发行规模.svg",
    "year": SCRIPT_DIR / "d_依赖_发行年份.svg",
}

DEPENDENCE = (
    ("maturity", "C2_Maturity", "期限（年）", (2, 4, 6, 8, 10)),
    ("amount", "C1_LnAmount", r"$\ln$(发行金额/亿元)", None),
    ("year", "C9_IssueYear", "发行年份（年）", (2016, 2019, 2022, 2025)),
)

MM = 1.0 / 25.4
FIG_W_MM = 60.0
FIG_H_MM = 26.5

FONT_CN = "SimSun"
FONT_EN = "Times New Roman"
FS_AXIS = 7.0
FS_TICK = 6.0

C_WINE = "#74152D"
C_CORAL = "#C56F5D"
C_BLUE_DARK = "#234E68"
C_GRAPHITE = "#333333"
C_ZERO = "#919191"

RAW_SIZE = 4.5
RAW_ALPHA = 0.20
TREND_WIDTH = 1.05
CI_ALPHA = 0.16
ZERO_WIDTH = 0.65
AXIS_WIDTH = 0.75
LOWESS_FRAC = 0.42
BOOTSTRAPS = 350
RANDOM_STATE = 42

MARGINS = dict(left=0.168, right=0.985, bottom=0.275, top=0.970)

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = AXIS_WIDTH


def load_data():
    if not CACHE_FILE.exists():
        raise FileNotFoundError(f"找不到SHAP缓存：{CACHE_FILE}")
    cached = np.load(CACHE_FILE, allow_pickle=False)
    features = list(cached["features"])
    return cached["shap"], cached["values"], features


def style_axis(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(C_GRAPHITE)
    ax.spines["bottom"].set_color(C_GRAPHITE)
    ax.spines["left"].set_linewidth(AXIS_WIDTH)
    ax.spines["bottom"].set_linewidth(AXIS_WIDTH)
    ax.tick_params(
        axis="both", labelsize=FS_TICK, length=2.4, width=0.6,
        colors=C_GRAPHITE, pad=2.0,
    )
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontfamily(FONT_EN)


def jitter(values, seed, discrete=False):
    """只用于显示的确定性横向扰动，不参与趋势与区间估计。"""
    values = np.asarray(values, dtype=float)
    unique = np.unique(values)
    span = float(values.max() - values.min())
    if unique.size < 2 or span <= 0:
        return values.copy()
    if discrete:
        amplitude = 0.10
    else:
        spacing = np.diff(unique)
        spacing = spacing[spacing > 0]
        typical = float(np.median(spacing)) if spacing.size else span
        amplitude = max(typical * 0.18, span * 0.004)
        amplitude = min(amplitude, span * 0.008)
    rng = np.random.default_rng(seed)
    return values + rng.uniform(-amplitude, amplitude, len(values))


def lowess_on_grid(x, y, grid):
    fitted = lowess(y, x, frac=LOWESS_FRAC, it=1, return_sorted=True)
    fit_x = fitted[:, 0]
    fit_y = fitted[:, 1]
    unique_x, inverse = np.unique(fit_x, return_inverse=True)
    if len(unique_x) != len(fit_x):
        totals = np.bincount(inverse, weights=fit_y)
        counts = np.bincount(inverse)
        fit_y = totals / counts
        fit_x = unique_x
    return np.interp(grid, fit_x, fit_y)


def lowess_interval(x, y, grid, seed):
    """对样本行重抽样，计算LOWESS曲线的95%点置信带。"""
    rng = np.random.default_rng(seed)
    draws = np.empty((BOOTSTRAPS, len(grid)), dtype=float)
    n = len(x)
    for i in range(BOOTSTRAPS):
        index = rng.integers(0, n, n)
        draws[i] = lowess_on_grid(x[index], y[index], grid)
    return np.quantile(draws, 0.025, axis=0), np.quantile(draws, 0.975, axis=0)


def set_limits(ax, x, y, extra_y=None):
    x_lo, x_hi = np.quantile(x, [0.005, 0.995])
    x_pad = max((x_hi - x_lo) * 0.04, 0.02)
    ax.set_xlim(x_lo - x_pad, x_hi + x_pad)

    visible = (x >= x_lo) & (x <= x_hi)
    values = y[visible]
    if extra_y is not None:
        values = np.concatenate([values, np.asarray(extra_y, dtype=float).ravel()])
    y_lo, y_hi = np.quantile(values, [0.004, 0.996])
    y_pad = max((y_hi - y_lo) * 0.10, 0.5)
    ax.set_ylim(y_lo - y_pad, y_hi + y_pad)


def base_figure(xlabel):
    fig, ax = plt.subplots(
        figsize=(FIG_W_MM * MM, FIG_H_MM * MM), facecolor="white"
    )
    ax.axhline(
        0.0, color=C_ZERO, linewidth=ZERO_WIDTH,
        linestyle=(0, (2.2, 2.2)), zorder=1,
    )
    ax.set_xlabel(
        xlabel, fontsize=FS_AXIS, fontfamily=FONT_CN,
        color=C_GRAPHITE, labelpad=3.0,
    )
    ax.set_ylabel(
        "SHAP 值（基点）", fontsize=FS_AXIS, fontfamily=FONT_CN,
        color=C_GRAPHITE, labelpad=3.0,
    )
    style_axis(ax)
    fig.subplots_adjust(**MARGINS)
    return fig, ax


def plot_continuous(x, y, xlabel, ticks, seed):
    fig, ax = base_figure(xlabel)
    x_lo, x_hi = np.quantile(x, [0.005, 0.995])
    grid = np.linspace(x_lo, x_hi, 180)
    trend = lowess_on_grid(x, y, grid)
    lower, upper = lowess_interval(x, y, grid, seed)

    ax.scatter(
        jitter(x, seed + 100), y,
        s=RAW_SIZE, color=C_BLUE_DARK, alpha=RAW_ALPHA,
        edgecolors="none", zorder=2,
    )
    ax.fill_between(
        grid, lower, upper, color=C_CORAL, alpha=CI_ALPHA,
        linewidth=0.0, zorder=3,
    )
    ax.plot(
        grid, trend, color=C_WINE, linewidth=TREND_WIDTH,
        solid_capstyle="round", zorder=4,
    )
    set_limits(ax, x, y, extra_y=np.concatenate([lower, upper]))
    if ticks is not None:
        ax.set_xticks(ticks)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
    return fig


def bootstrap_group_mean(values, rng):
    n = len(values)
    draws = np.empty(BOOTSTRAPS, dtype=float)
    for i in range(BOOTSTRAPS):
        draws[i] = values[rng.integers(0, n, n)].mean()
    return values.mean(), np.quantile(draws, 0.025), np.quantile(draws, 0.975)


def plot_year(x, y, xlabel, ticks, seed):
    fig, ax = base_figure(xlabel)
    rng = np.random.default_rng(seed)
    years = np.unique(x)
    means, lower, upper = [], [], []
    for year in years:
        mean, lo, hi = bootstrap_group_mean(y[x == year], rng)
        means.append(mean)
        lower.append(lo)
        upper.append(hi)
    means = np.asarray(means)
    lower = np.asarray(lower)
    upper = np.asarray(upper)

    ax.scatter(
        jitter(x, seed + 100, discrete=True), y,
        s=RAW_SIZE, color=C_BLUE_DARK, alpha=RAW_ALPHA,
        edgecolors="none", zorder=2,
    )
    ax.plot(
        years, means, color=C_WINE, linewidth=0.90,
        solid_capstyle="round", zorder=4,
    )
    ax.errorbar(
        years, means,
        yerr=np.vstack([means - lower, upper - means]),
        fmt="o", markersize=2.8, markerfacecolor=C_WINE,
        markeredgecolor="white", markeredgewidth=0.45,
        ecolor=C_CORAL, elinewidth=0.75, capsize=1.8,
        capthick=0.65, zorder=5,
    )
    set_limits(ax, x, y, extra_y=np.concatenate([lower, upper]))
    ax.set_xticks(ticks)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
    return fig


def save(fig, path):
    fig.savefig(path, format="svg", facecolor="white")
    plt.close(fig)
    print(f"[OK] {path.name}")


def main():
    shap_values, feature_values, features = load_data()
    for offset, (key, feature, xlabel, ticks) in enumerate(DEPENDENCE):
        column = features.index(feature)
        x = feature_values[:, column].astype(float)
        y = shap_values[:, column].astype(float)
        if key == "year":
            fig = plot_year(x, y, xlabel, ticks, RANDOM_STATE + offset)
        else:
            fig = plot_continuous(
                x, y, xlabel, ticks, RANDOM_STATE + offset
            )
        save(fig, OUT[key])
        print(
            f"     {feature}: {len(x)}个样本，{np.unique(x).size}个不同取值"
        )


if __name__ == "__main__":
    main()
