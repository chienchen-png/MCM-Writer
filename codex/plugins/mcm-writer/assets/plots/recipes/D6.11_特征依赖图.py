# -*- coding: utf-8 -*-
"""
D6.11 特征依赖图

单变量局部归因图。横轴为特征的实际取值，纵轴为样本在该特征上的贡献值，
每个点为一个样本；叠加一条局部加权平滑曲线，用于呈现效应方向、非线性
形态与拐点位置；曲线外的浅色带为局部波动带，零值处画灰色虚线参考线。

支持单面板与网格两种排布。网格排布时各面板共用同一形态，仅更换特征，
适合在组合图中并置展示多个关键特征。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.11_特征依赖图.svg"
PREVIEW_NAME = "D6.11_特征依赖图.png"

SEED = 42

N_PANELS = 6              # 面板数，取 1 时为单图
GRID_ROWS = 2
GRID_COLS = 3

N_SAMPLES = 320
SMOOTH_FRAC = 0.55        # 局部拟合窗口占样本比例，越大越平滑
BAND_SCALE = 1.6          # 波动带宽度系数
SHOW_BAND = False         # 是否绘制波动带
SHOW_FIT = True           # 是否绘制平滑曲线
SHOW_ZERO = True          # 是否绘制零参考线

# 散点着色模式，取 shap、feature 或 fixed
#   shap    按贡献值着色，与参考图一致，多面板共用一条色条
#   feature 按特征取值着色，可读出取值高低与贡献方向的关系
#   fixed   各面板用 C_PANEL 中的单色，不画色条
COLOR_BY = "fixed"

SHOW_LEGEND = True        # 是否绘制图例
LEGEND_ONCE = True        # 整组只绘一份图例。组图要求同类元素只保留一份
LEGEND_PANEL = 0          # 图例所在的面板序号。网格中有空位时可指向空位

# 纵轴是否共享范围。各面板的纵轴同为贡献值，量纲相同，共享后读者可跨面板比较
# 各特征的重要性。若目的只是看形态、量级由同图其他面板承担，可置 False，
# 让各面板各占自身范围。
SHARE_Y_AXIS = True

# 纵轴标题只在外侧列显示。标题文字是全组同义的量纲说明，重复书写无信息。
# 刻度数值的取舍与标题不同，另由 SHARE_Y_AXIS 决定：共享范围时各格刻度相同，
# 可只留外侧一份；不共享时各格刻度不同，必须每格都标，否则会被误读为同一尺度。
YLABEL_OUTER_ONLY = True

# 横轴不共享，各面板的特征量纲不同，必须保留各自的取值范围。

# 特征名占位，替换为实际研究的变量名即可
FEATURE_NAMES = ["变量%02d" % (i + 1) for i in range(N_PANELS)]

LABEL_X = "特征取值"
LABEL_Y = "贡献值"

FIG_WIDTH = 6.89          # 通栏（网格排布）
FIG_HEIGHT = 4.20


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0

# 面板主色，按面板序号循环使用，类别数不超过五类
C_PANEL = ["#b5443c", "#3f9d95", "#1e6b66", "#2e4d75", "#dda478"]

CMAP = "viridis"          # 着色模式下的连续色阶
C_DOT_REP = "#21918c"     # 图例中代表散点的颜色，取色阶中段，非色阶名
C_FIT = "#2f7d4f"         # 着色模式下的曲线颜色，须与散点色阶拉开区分

C_ZERO = "#808080"
C_GRID = "#e2e2e2"

MS_POINT = 6
ALPHA_POINT = 0.68
LW_FIT = 1.5
ALPHA_BAND = 0.16
LW_AXIS = 0.8

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_panel_data(seed=SEED, n_samples=N_SAMPLES, n_panels=N_PANELS):
    """生成模拟的依赖图数据。

    每个面板取一种典型效应形态，包括二次型、饱和型、单调型、折线型、
    倒 U 型与振荡型，覆盖实际研究中常见的非线性关系。
    """
    rng = np.random.default_rng(seed)

    forms = [
        lambda x: 0.32 * (x ** 2) - 0.32,
        lambda x: 0.55 * np.tanh(1.8 * x) + 0.05,
        lambda x: -0.48 * x + 0.10 * np.cos(2.0 * x),
        lambda x: 0.50 * np.abs(x + 0.3) - 0.32,
        lambda x: 0.50 - 0.22 * (x - 0.2) ** 2,
        lambda x: 0.34 * np.sin(2.2 * x) + 0.12 * x,
    ]

    panels = []
    for i in range(n_panels):
        form = forms[i % len(forms)]
        x = rng.normal(0.0, 1.0, n_samples)
        x = np.clip(x, -3.0, 3.0)
        y = form(x) + rng.normal(0.0, 0.11, n_samples)
        panels.append((x, y))

    return panels


def lowess_curve(x, y, x_grid, frac):
    """局部加权线性回归。

    对每个网格点取最近的若干样本，赋三次权后做加权最小二乘，得到平滑值；
    波动带由局部加权残差的均方根估计，用于呈现伴随不确定性，
    不是严格的统计置信区间。

    参数:
        x       自变量样本
        y       因变量样本
        x_grid  拟合网格点
        frac    参与局部拟合的样本比例

    返回:
        (拟合值数组, 波动带半宽数组)
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = x.size

    k = int(np.clip(np.ceil(frac * n), 5, n))
    fit = np.empty(x_grid.size)
    band = np.empty(x_grid.size)

    X = np.column_stack([np.ones(n), x])

    for i, x0 in enumerate(x_grid):
        d = np.abs(x - x0)
        h = float(np.sort(d)[k - 1])
        if h <= 0.0:
            h = 1e-9

        u = np.clip(d / h, 0.0, 1.0)
        w = (1.0 - u ** 3) ** 3          # 三次权重，远端衰减至零
        sw = float(w.sum())
        if sw <= 0.0:
            fit[i] = float(y.mean())
            band[i] = float(y.std())
            continue

        sw_ = np.sqrt(w)
        coef, *_ = np.linalg.lstsq(X * sw_[:, None], y * sw_, rcond=None)
        resid = y - (coef[0] + coef[1] * x)
        fit[i] = coef[0] + coef[1] * x0
        band[i] = np.sqrt(float(np.sum(w * resid ** 2)) / sw)

    return fit, band * BAND_SCALE


def build_colors(panels):
    """按着色模式构造各面板的着色数组与色阶范围。

    色阶在全部面板上统一计算，以符合组图跨面板共享色阶的要求。
    fixed 模式返回三个 None，由绘制函数改用单色。
    """
    if COLOR_BY == "fixed":
        return None, None, None

    if COLOR_BY == "shap":
        allv = np.concatenate([p[1] for p in panels])
        vmax = float(np.percentile(np.abs(allv), 99.0))
        return [p[1] for p in panels], -vmax, vmax

    allx = np.concatenate([p[0] for p in panels])
    lo, hi = float(allx.min()), float(allx.max())
    scale = [(p[0] - lo) / (hi - lo + 1e-9) for p in panels]
    return scale, 0.0, 1.0


def shared_y_range(panels):
    """求各面板贡献值的统一纵轴范围。

    取全部贡献值的零点二与九十九点八分位，两端各留余量。用分位而非极值，
    是因为特征取值经截断后偶有极端点，若以极值定范围会把其余面板压成平线；
    分位取值不宜过窄，否则平滑曲线在边界的尾部会被裁掉。
    """
    allv = np.concatenate([np.asarray(p[1], dtype=float) for p in panels])
    lo = float(np.percentile(allv, 0.2))
    hi = float(np.percentile(allv, 99.8))
    pad = (hi - lo) * 0.12
    if pad <= 0.0:
        pad = 0.1
    return lo - pad, hi + pad


def style_axis(ax):
    """统一坐标轴外观，保留左轴与下轴。"""
    ax.grid(True, axis="y", color=C_GRID, linewidth=0.6, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def add_legend(ax, dot_color, line_color):
    """在图内右上角添加图例，说明散点、曲线与零参考线的含义。"""
    handles = [
        Line2D([], [], marker="o", linestyle="none", markersize=3.4,
               markerfacecolor=dot_color, markeredgecolor="none",
               alpha=ALPHA_POINT, label="样本贡献值"),
        Line2D([], [], color=line_color, linewidth=LW_FIT,
               label="局部加权平滑曲线"),
    ]
    if SHOW_ZERO:
        handles.append(Line2D([], [], color=C_ZERO, linewidth=0.8,
                              linestyle="--", label="零参考线"))

    ax.legend(handles=handles, loc="upper right", fontsize=FS_ANNO,
              frameon=True, facecolor="white", edgecolor="#cccccc",
              framealpha=0.92, handlelength=1.2, handletextpad=0.45,
              borderpad=0.35, labelspacing=0.28, borderaxespad=0.35)


def plot_dependence(panels, names, colors=None, vmin=None, vmax=None):
    """绘制特征依赖图，支持单面板与网格排布。

    面板编排按 spec-composite 第四节执行：纵轴共享范围，纵轴标题与刻度数值
    只出现在最左列，图例整组只绘一份。各面板的特征名属面板专属信息，
    每格都要保留，不适用「同类元素只留一份」的规则。

    参数:
        panels       面板数据列表，每项为「特征取值, 贡献值」二元组
        names        各面板对应的特征名
        colors       着色数组列表，单色模式下传 None
        vmin, vmax   色阶范围

    返回:
        matplotlib 图形对象
    """
    fig, axes = plt.subplots(GRID_ROWS, GRID_COLS,
                             figsize=(FIG_WIDTH, FIG_HEIGHT),
                             facecolor="white")
    axes = np.atleast_1d(axes).ravel()

    if SHARE_Y_AXIS:
        y_lo, y_hi = shared_y_range(panels)
    else:
        y_lo, y_hi = None, None

    # 刻度数值只在共享范围时才可以只留外侧一份，标题与刻度分开判断
    tick_outer_only = SHARE_Y_AXIS

    colored = colors is not None and COLOR_BY != "fixed"

    # 图例只绘一份，其代表色取自图例所在面板
    legend_idx = int(np.clip(LEGEND_PANEL, 0, len(axes) - 1))
    if colored:
        legend_dot, legend_line = C_DOT_REP, C_FIT
    else:
        legend_dot = legend_line = C_PANEL[legend_idx % len(C_PANEL)]

    sc = None
    for i, ax in enumerate(axes):
        if i >= len(panels):
            ax.axis("off")
            continue

        x, y = panels[i]
        base_color = C_PANEL[i % len(C_PANEL)]
        line_color = C_FIT if colored else base_color
        _row, col = divmod(i, GRID_COLS)

        # 散点层，置于底层
        if colored:
            sc = ax.scatter(x, y, c=colors[i], cmap=CMAP,
                            vmin=vmin, vmax=vmax, s=MS_POINT,
                            alpha=ALPHA_POINT, linewidths=0.0, zorder=2)
        else:
            ax.scatter(x, y, s=MS_POINT, color=base_color,
                       alpha=ALPHA_POINT, linewidths=0.0, zorder=2)

        if SHOW_FIT:
            x_grid = np.linspace(float(x.min()), float(x.max()), 120)
            fit, band = lowess_curve(x, y, x_grid, SMOOTH_FRAC)
            if SHOW_BAND:
                ax.fill_between(x_grid, fit - band, fit + band,
                                color=line_color, alpha=ALPHA_BAND,
                                linewidth=0.0, zorder=1)
            ax.plot(x_grid, fit, color=line_color, linewidth=LW_FIT, zorder=3)

        # 零值参考线，与数据线区分
        if SHOW_ZERO:
            ax.axhline(0.0, color=C_ZERO, linewidth=0.8,
                       linestyle="--", zorder=4)

        # 横轴标题为面板专属的特征名，每格都标
        ax.set_xlabel(names[i], fontsize=FS_AXIS)

        if y_lo is not None:
            ax.set_ylim(y_lo, y_hi)
        if not (YLABEL_OUTER_ONLY and col > 0):
            ax.set_ylabel(LABEL_Y, fontsize=FS_AXIS)

        ax.tick_params(labelsize=FS_TICK, length=3.0, width=0.7)
        if tick_outer_only and col > 0:
            ax.tick_params(axis="y", labelleft=False)

        style_axis(ax)

        if SHOW_LEGEND:
            if LEGEND_ONCE:
                if i == legend_idx:
                    add_legend(ax, legend_dot, legend_line)
            else:
                add_legend(ax, C_DOT_REP if colored else base_color, line_color)

    fig.tight_layout(pad=0.9, w_pad=1.1, h_pad=1.3)

    # 着色模式下整组共用一条色条，置于网格下方
    if sc is not None:
        label = "贡献值" if COLOR_BY == "shap" else "特征取值"
        cbar = fig.colorbar(sc, ax=axes.tolist(), orientation="horizontal",
                            fraction=0.040, pad=0.070, aspect=42)
        cbar.set_label(label, fontsize=FS_ANNO)
        cbar.ax.tick_params(labelsize=FS_TICK, length=2.2, width=0.6)
        cbar.outline.set_linewidth(0.6)

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    panels = make_panel_data()
    colors, vmin, vmax = build_colors(panels)
    fig = plot_dependence(panels, FEATURE_NAMES, colors=colors,
                          vmin=vmin, vmax=vmax)

    out_path = os.path.join(OUT_DIR, OUT_NAME)
    fig.savefig(out_path, format="svg", bbox_inches="tight", facecolor="white")

    preview_path = os.path.join(OUT_DIR, PREVIEW_NAME)
    fig.savefig(preview_path, format="png", dpi=600,
                bbox_inches="tight", facecolor="white")
    plt.close(fig)

    print("[OK] svg: " + OUT_NAME)
    print("[OK] png: " + PREVIEW_NAME)
    print("     dir: " + OUT_DIR)


if __name__ == "__main__":
    main()
