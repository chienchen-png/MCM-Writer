# -*- coding: utf-8 -*-
"""
D8.7 主图加网格（Python 一体化实现）

三栏组图：

    左栏    主面板，叠加摘要图，浅灰背景条配蜜蜂散点，上带副横轴
    中栏    竖直独立色条，为主面板与右栏网格共用
    右栏    依赖图网格，逐特征展开效应形态

版式几何按 `spec-composite.md` 第十节反推确定，各栏宽度、行列间距与图注预留
高度均由毫米值联立算出，不靠目测摆放。

散点的着色依据由 COLOR_BY 控制。取 feature 时按各特征取值组内归一后着色，
可读出取值高低与贡献方向的关系；取 shap 时按贡献值着色，与参考图一致，
但颜色与坐标重复编码同一信息。

本文件是 D8.7 的 Python 一体化实现，适用于各面板同源且需共享色条与严格对齐的
场合。若面板异源或需手工微调，改用同编号的 drawio 画布版本。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D8.7_主图加网格.svg"
PREVIEW_NAME = "D8.7_主图加网格.png"

SEED = 42
N_FEATURES = 8            # 主面板的特征行数
N_SAMPLES = 1500

GRID_ROWS = 3             # 右栏网格行数
GRID_COLS = 2             # 右栏网格列数
N_PANELS = GRID_ROWS * GRID_COLS

SMOOTH_FRAC = 0.55        # 局部拟合窗口占样本比例
SHOW_LEGEND = True        # 是否绘制图例
LEGEND_ONCE = True        # 整组只绘一份图例。组图要求同类元素只保留一份
SHOW_ZERO = True          # 是否绘制零参考线

# 网格纵轴是否共享范围。各面板的纵轴同为贡献值，量纲相同。本图的量级已由主面板
# 的背景条承担，网格只需呈现各特征的形态，故置 False 让各面板各占自身范围，
# 形态看得更清楚。若没有背景条这类量级载体，应置 True。
SHARE_Y_AXIS = False

# 纵轴标题只在外侧列显示。标题文字是全组同义的量纲说明，重复书写无信息。
# 刻度数值的取舍与标题不同，另由 SHARE_Y_AXIS 决定：共享范围时各格刻度相同，
# 可只留外侧一份；不共享时各格刻度不同，必须每格都标，否则会被误读为同一尺度。
YLABEL_OUTER_ONLY = True

# 横轴不共享，各特征量纲不同，保留各自的取值范围。

# 散点着色依据，取 shap 或 feature
#   shap    按贡献值着色。主面板横轴与网格纵轴都已是贡献值，此形态下颜色
#           与坐标重复编码同一信息
#   feature 按特征取值着色，可读出取值高低与贡献方向的关系，避免重复编码。
#           各特征量纲不同，原始取值无法共用一条色条，故按特征逐个归一化到
#           零至一，色条含义为「该特征取值在其自身分布中的高低」
COLOR_BY = "feature"

# 背景条占据副横轴宽度的比例。副横轴的右端取最长条除以该比例，
# 使最长条约占六成宽度，短条仍有辨识度；若取满宽度则条形会被散点完全遮住
BAR_SPAN_FRAC = 0.62

# 特征名占位，替换为实际研究的变量名即可
FEATURE_NAMES = ["变量%02d" % (i + 1) for i in range(N_FEATURES)]

LABEL_X = "贡献值（对模型输出的影响）"
LABEL_X_TOP = "平均绝对贡献"
LABEL_Y_GRID = "贡献值"
CBAR_LABEL_SHAP = "贡献值"
CBAR_LABEL_FEATURE = "特征取值"

# 版式几何，按 spec-composite 第十节反推。
# 通栏宽 6.89 英寸折合 175 毫米，外缘留白 3 毫米，列间距 6 毫米，
# 行间距 8 毫米，图注预留 10 毫米。下方四舍五入为英寸值。
FIG_WIDTH = 6.89          # 通栏
FIG_HEIGHT = 4.60

W_MAIN_BLOCK = [1.00, 2.55]      # 主面板与右侧区块的宽度比
W_CBAR_GRID = [0.055, 2.10]      # 色条与网格的宽度比
WSPACE_BLOCKS = 0.085            # 主面板与色条之间的间距
WSPACE_CBAR = 0.42               # 色条与网格之间的间距，须容纳网格左列的纵轴标题
WSPACE_GRID = 0.34               # 网格内部列间距
HSPACE_GRID = 0.62               # 网格内部行间距，须大于列间距以容纳横轴标签

MARGIN_LEFT = 0.062
MARGIN_RIGHT = 0.986
MARGIN_TOP = 0.898
MARGIN_BOTTOM = 0.082


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 7.0             # 组图面板窄，轴标题取字号区间下限
FS_TICK = 6.0
FS_ANNO = 6.0

CMAP = "viridis"          # 主面板与网格共用同一色阶
C_DOT_REP = "#21918c"     # 图例中代表散点的颜色，取色阶中段，非色阶名
C_BAR = "#d6d6d6"         # 背景条颜色，须足够浅
C_FIT = "#2f7d4f"         # 平滑曲线颜色，与色阶拉开区分
C_ZERO = "#808080"
C_GRID = "#e2e2e2"

BAR_HEIGHT = 0.54
MS_MAIN = 3
MS_GRID = 5
ALPHA_POINT = 0.55
MAX_JITTER = 0.30
LW_FIT = 1.3
LW_AXIS = 0.7
NBINS_SWARM = 140

# 效应形态库，供模拟数据使用。依次为二次型、饱和型、单调振荡型、
# 折线型、倒 U 型与振荡型，覆盖常见的非线性关系。
EFFECT_FORMS = [
    lambda x: 0.42 * (x ** 2) - 0.50,
    lambda x: 0.55 * np.tanh(1.8 * x) + 0.05,
    lambda x: -0.48 * x + 0.10 * np.cos(2.0 * x),
    lambda x: 0.50 * np.abs(x + 0.3) - 0.45,
    lambda x: 0.55 - 0.22 * (x - 0.2) ** 2,
    lambda x: 0.34 * np.sin(2.2 * x) + 0.12 * x,
]

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def beeswarm_offsets(x, bin_width, max_offset=MAX_JITTER):
    """计算蜜蜂图的纵向偏移。

    横轴分箱后，同一箱内的点按 0、+1、-1、+2、-2 的顺序上下交替排列，
    再归一化到 max_offset 以内，形成两端尖、中间厚的堆叠效果。
    """
    order = np.argsort(x, kind="stable")
    xs = x[order]
    bin_idx = np.floor(xs / bin_width).astype(np.int64)

    offsets = np.zeros(len(xs), dtype=float)
    counter = {}
    for i, b in enumerate(bin_idx):
        k = counter.get(b, 0)
        counter[b] = k + 1
        step = (k + 1) // 2
        sign = 1.0 if k % 2 == 0 else -1.0
        offsets[i] = sign * step

    peak = float(np.max(np.abs(offsets)))
    if peak > 0:
        offsets = offsets / peak * max_offset

    out = np.empty(len(x))
    out[order] = offsets
    return out


def lowess_curve(x, y, x_grid, frac):
    """局部加权线性回归，返回拟合值与波动带半宽。

    对每个网格点取最近的若干样本，赋三次权后做加权最小二乘。波动带由局部加权
    残差的均方根估计，用于呈现伴随不确定性，不是严格的统计置信区间。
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
        w = (1.0 - u ** 3) ** 3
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

    return fit, band


def make_data(seed=SEED, n_features=N_FEATURES, n_samples=N_SAMPLES):
    """生成模拟的特征取值矩阵与贡献值矩阵。

    先抽取特征取值，再按效应形态库中的非线性函数算出贡献值，并加独立噪声。
    依赖图需要横轴为特征取值、纵轴为贡献值，二者必须是两列不同的数据；
    若把贡献值同时当作横轴与纵轴，依赖图会退化为一条恒等直线。

    返回值按平均绝对贡献降序排列，第 0 行为最重要特征。
    """
    rng = np.random.default_rng(seed)

    weights = np.linspace(1.85, 0.55, n_features)
    shap_matrix = np.zeros((n_features, n_samples))
    feat_matrix = np.zeros((n_features, n_samples))

    for j in range(n_features):
        w = weights[j]
        center = np.array([-0.25, 0.35, 0.0])[j % 3]
        x = np.clip(rng.normal(center, 1.0, n_samples), -3.0, 3.0)

        form = EFFECT_FORMS[j % len(EFFECT_FORMS)]
        shap_matrix[j] = w * form(x) + rng.normal(0.0, 0.22, n_samples)
        feat_matrix[j] = x

    mean_abs = np.mean(np.abs(shap_matrix), axis=1)
    order = np.argsort(mean_abs)[::-1]

    return shap_matrix[order], feat_matrix[order], mean_abs[order], order


def build_color_data(shap_matrix, feat_matrix, mode):
    """按着色模式返回着色矩阵与色阶范围。

    shap    直接以贡献值着色，色阶为贡献值的实际范围，各面板可比。
    feature 按特征逐个归一化到零至一。各特征量纲不同，原始取值无法共用
            一条色条，故改用量纲无关的组内相对尺度。

    返回 (着色矩阵, 色阶下限, 色阶上限)。
    """
    if mode == "shap":
        vmax = float(np.percentile(np.abs(shap_matrix), 99.0))
        return shap_matrix, -vmax, vmax

    c = np.empty_like(feat_matrix, dtype=float)
    for j in range(feat_matrix.shape[0]):
        lo = float(feat_matrix[j].min())
        hi = float(feat_matrix[j].max())
        c[j] = (feat_matrix[j] - lo) / (hi - lo + 1e-9)
    return c, 0.0, 1.0


def shared_range(values):
    """求统一的坐标范围。

    取零点二与九十九点八分位，两端各留余量。用分位而非极值，是因为特征取值
    经截断后偶有极端点，若以极值定范围会把其余面板压成平线；分位取值不宜过窄，
    否则平滑曲线在边界的尾部会被裁掉。
    """
    v = np.asarray(values, dtype=float)
    lo = float(np.percentile(v, 0.2))
    hi = float(np.percentile(v, 99.8))
    pad = (hi - lo) * 0.12
    if pad <= 0.0:
        pad = 0.1
    return lo - pad, hi + pad


def style_grid_axis(ax):
    """统一网格面板的坐标轴外观。"""
    ax.grid(True, axis="y", color=C_GRID, linewidth=0.55, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def add_grid_legend(ax):
    """在网格面板内添加图例，说明散点、曲线与零参考线。"""
    handles = [
        Line2D([], [], marker="o", linestyle="none", markersize=3.0,
               markerfacecolor=C_DOT_REP, markeredgecolor="none",
               alpha=ALPHA_POINT, label="样本贡献值"),
        Line2D([], [], color=C_FIT, linewidth=LW_FIT, label="平滑曲线"),
    ]
    if SHOW_ZERO:
        handles.append(Line2D([], [], color=C_ZERO, linewidth=0.8,
                              linestyle="--", label="零参考线"))

    ax.legend(handles=handles, loc="upper right", fontsize=FS_ANNO,
              frameon=True, facecolor="white", edgecolor="#cccccc",
              framealpha=0.92, handlelength=1.1, handletextpad=0.4,
              borderpad=0.3, labelspacing=0.24, borderaxespad=0.3)


def draw_main_panel(ax, shap_matrix, color_matrix, mean_abs, names, norm, cmap):
    """绘制左栏主面板：背景条走副横轴，蜜蜂散点走主横轴。

    shap_matrix  贡献值矩阵，决定散点的横坐标
    color_matrix 着色矩阵，决定散点的颜色，按 COLOR_BY 选定
    mean_abs     各特征的平均绝对贡献，决定背景条长度
    """
    n_features = shap_matrix.shape[0]

    flat = shap_matrix.ravel()
    x_lo = float(np.percentile(flat, 0.5))
    x_hi = float(np.percentile(flat, 99.5))
    span = x_hi - x_lo
    ax.set_xlim(x_lo - span * 0.05, x_hi + span * 0.05)

    y_pos = np.arange(n_features)[::-1]
    ax.set_ylim(-0.78, n_features - 0.22)

    # 主坐标轴的白色底板必须关闭，否则会盖住下层副坐标轴上的背景条
    ax.patch.set_visible(False)

    # 背景条走副横轴，左端取零，置于主坐标轴之下以免盖住散点
    ax_top = ax.twiny()
    ax_top.set_zorder(ax.get_zorder() - 1)
    ax_top.patch.set_visible(False)
    ax_top.set_xlim(0.0, float(np.max(mean_abs)) / BAR_SPAN_FRAC)
    ax_top.barh(y_pos, mean_abs, left=0.0, height=BAR_HEIGHT,
                color=C_BAR, edgecolor="none", zorder=0)
    ax_top.set_xlabel(LABEL_X_TOP, fontsize=FS_AXIS, labelpad=2.5)
    ax_top.tick_params(axis="x", labelsize=FS_TICK, length=2.6, width=0.6)
    for side in ("bottom", "left", "right"):
        ax_top.spines[side].set_visible(False)

    # 蜜蜂散点
    bin_width = (x_hi - x_lo) / float(NBINS_SWARM)

    if SHOW_ZERO:
        ax.axvline(0.0, color=C_ZERO, linestyle="--",
                   linewidth=0.8, zorder=1)

    for j in range(n_features):
        jitter = beeswarm_offsets(shap_matrix[j], bin_width)
        ax.scatter(shap_matrix[j], y_pos[j] + jitter,
                   c=color_matrix[j], cmap=cmap, norm=norm,
                   s=MS_MAIN, alpha=ALPHA_POINT, linewidths=0.0, zorder=3)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=FS_TICK)
    ax.set_xlabel(LABEL_X, fontsize=FS_AXIS)
    ax.tick_params(axis="x", labelsize=FS_TICK, length=2.6, width=0.6)
    ax.tick_params(axis="y", length=0.0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def draw_dependence_panel(ax, x, y, c, name, norm, cmap,
                          with_legend, col, y_range):
    """绘制右栏网格中的单个依赖图面板。

    x, y        横轴为特征取值，纵轴为贡献值，二者取自不同矩阵
    c           着色值，按 COLOR_BY 选定
    name        面板专属的特征名，每格都要标
    with_legend 是否在本格绘图例
    col         本格在网格中的列序号，用于判断是否为外侧列
    y_range     共享纵轴范围；为 None 时各面板自动缩放

    纵轴标题只在外侧列显示，刻度数值的取舍另由 SHARE_Y_AXIS 决定：共享范围时
    各格刻度相同，可只留外侧一份；不共享时各格刻度不同，必须每格都标。
    """
    ax.scatter(x, y, c=c, cmap=cmap, norm=norm, s=MS_GRID,
               alpha=ALPHA_POINT, linewidths=0.0, zorder=2)

    x_grid = np.linspace(float(x.min()), float(x.max()), 120)
    fit, _ = lowess_curve(x, y, x_grid, SMOOTH_FRAC)
    ax.plot(x_grid, fit, color=C_FIT, linewidth=LW_FIT, zorder=3)

    if SHOW_ZERO:
        ax.axhline(0.0, color=C_ZERO, linewidth=0.75,
                   linestyle="--", zorder=4)

    if y_range is not None:
        ax.set_ylim(y_range[0], y_range[1])

    # 横轴标题为面板专属的特征名，每格都标
    ax.set_xlabel(name, fontsize=FS_AXIS, labelpad=2.0)

    is_outer = (col == 0)
    if is_outer or not YLABEL_OUTER_ONLY:
        ax.set_ylabel(LABEL_Y_GRID, fontsize=FS_AXIS, labelpad=2.0)

    ax.tick_params(labelsize=FS_TICK, length=2.6, width=0.6)
    if SHARE_Y_AXIS and not is_outer:
        ax.tick_params(axis="y", labelleft=False)

    style_grid_axis(ax)

    if with_legend:
        add_grid_legend(ax)


def plot_composite(shap_matrix, feat_matrix, mean_abs, names):
    """绘制三栏组合图。"""
    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    # 第一层：主面板与右侧区块
    outer = fig.add_gridspec(
        1, 2, width_ratios=W_MAIN_BLOCK, wspace=WSPACE_BLOCKS,
        left=MARGIN_LEFT, right=MARGIN_RIGHT,
        top=MARGIN_TOP, bottom=MARGIN_BOTTOM,
    )

    # 全组共用一个色阶，主面板与网格面板据此可横向比较
    color_matrix, vmin, vmax = build_color_data(shap_matrix, feat_matrix, COLOR_BY)
    norm = Normalize(vmin=vmin, vmax=vmax)
    cmap = plt.get_cmap(CMAP)

    # 左栏：主面板
    ax_main = fig.add_subplot(outer[0, 0])
    draw_main_panel(ax_main, shap_matrix, color_matrix, mean_abs, names, norm, cmap)

    # 第二层：色条与网格
    right = outer[0, 1].subgridspec(1, 2, width_ratios=W_CBAR_GRID,
                                    wspace=WSPACE_CBAR)

    cax = fig.add_subplot(right[0, 0])
    sm = ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, cax=cax)

    # 色条很窄，标签与刻度若同侧会互相挤压，故标签置于左侧、刻度置于右侧
    cbar.ax.yaxis.set_label_position("left")
    cbar.ax.yaxis.set_ticks_position("right")
    label = CBAR_LABEL_SHAP if COLOR_BY == "shap" else CBAR_LABEL_FEATURE
    cbar.set_label(label, fontsize=FS_ANNO, labelpad=4.0)
    cbar.ax.tick_params(labelsize=FS_TICK, length=2.0, width=0.6, pad=1.5)
    cbar.outline.set_linewidth(0.6)

    sub = right[0, 1].subgridspec(GRID_ROWS, GRID_COLS,
                                  wspace=WSPACE_GRID, hspace=HSPACE_GRID)

    n_panels = min(N_PANELS, shap_matrix.shape[0])

    if SHARE_Y_AXIS:
        y_range = shared_range(np.concatenate(
            [shap_matrix[k] for k in range(n_panels)]))
    else:
        y_range = None

    for k in range(GRID_ROWS * GRID_COLS):
        r, c = divmod(k, GRID_COLS)
        ax = fig.add_subplot(sub[r, c])

        if k >= n_panels:
            ax.axis("off")
            continue

        # 横轴为特征取值，纵轴为贡献值，两者取自不同矩阵
        draw_dependence_panel(
            ax, feat_matrix[k], shap_matrix[k], color_matrix[k],
            names[k], norm, cmap,
            with_legend=SHOW_LEGEND and (k == 0 or not LEGEND_ONCE),
            col=c, y_range=y_range,
        )

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    shap_matrix, feat_matrix, mean_abs, order = make_data()
    names = [FEATURE_NAMES[i] for i in order]

    fig = plot_composite(shap_matrix, feat_matrix, mean_abs, names)

    out_path = os.path.join(OUT_DIR, OUT_NAME)
    fig.savefig(out_path, format="svg")

    preview_path = os.path.join(OUT_DIR, PREVIEW_NAME)
    fig.savefig(preview_path, format="png", dpi=600)
    plt.close(fig)

    print("[OK] svg: " + OUT_NAME)
    print("[OK] png: " + PREVIEW_NAME)
    print("     dir: " + OUT_DIR)


if __name__ == "__main__":
    main()
