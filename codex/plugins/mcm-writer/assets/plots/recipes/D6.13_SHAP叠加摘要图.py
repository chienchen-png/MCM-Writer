# -*- coding: utf-8 -*-
"""
D6.13 SHAP 叠加摘要图

在同一个坐标系内叠加两层信息：

    背景层  各特征贡献绝对值的平均值，以水平浅灰条呈现，走上方副横轴。
    前景层  各样本的贡献值，以蜜蜂散点呈现，走下方主横轴。

两套量纲共用一个纵轴（特征），因此「哪些特征重要」与「重要特征上的贡献
如何分布、朝哪个方向推动」在同一面板内读出，无需在两个面板之间往返。

与 D6.1 的分工：D6.1 只画蜜蜂散点，形制轻；本图多一层背景条形与一条副横轴，
信息密度高，适合作为组合图的主面板。若只需呈现分布，用 D6.1。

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


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.13_SHAP叠加摘要图.svg"
PREVIEW_NAME = "D6.13_SHAP叠加摘要图.png"

SEED = 42
N_FEATURES = 8
N_SAMPLES = 1500

# 着色依据，取 shap、feature 或 fixed
#   shap    按贡献值着色，与参考图一致。色条标签为贡献值
#   feature 按特征取值着色，为 SHAP 领域的通行做法。可读出「特征值高则贡献为正」
#           的方向性，但需额外提供特征值矩阵
#   fixed   全部点用同一单色，不画色条。适合只需呈现分布形态的场合
COLOR_BY = "shap"

SHOW_CBAR = True          # 是否绘制色条
SHOW_ZERO = True          # 是否绘制零参考线

# 背景条占据副横轴宽度的比例。副横轴的右端取最长条除以该比例，
# 使最长条约占六成宽度，短条仍有辨识度；若取满宽度则条形会被散点完全遮住
BAR_SPAN_FRAC = 0.62

# 特征名占位，替换为实际研究的变量名即可
FEATURE_NAMES = ["变量%02d" % (i + 1) for i in range(N_FEATURES)]

LABEL_X = "贡献值（对模型输出的影响）"
LABEL_X_TOP = "平均绝对贡献"
CBAR_LABEL_SHAP = "贡献值"
CBAR_LABEL_FEATURE = "特征取值"

FIG_WIDTH = 3.05          # 单栏（作为组合图主面板时按实际列宽调整）
FIG_HEIGHT = 4.30


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0

CMAP = "viridis"          # 连续色阶，用于按贡献值或按特征值着色
C_FIXED = "#2e4d75"       # fixed 模式的单色
C_BAR = "#d6d6d6"         # 背景条颜色，须足够浅以免压过前景散点
C_ZERO = "#808080"

BAR_HEIGHT = 0.54
MS_POINT = 4
ALPHA_POINT = 0.55
MAX_JITTER = 0.30
LW_AXIS = 0.8
NBINS_SWARM = 140         # 蜜蜂分箱数，越大点云越细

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

    把横轴按 bin_width 分箱，同一箱内的点按 0、+1、-1、+2、-2 的顺序上下交替排列，
    再把偏移归一化到 max_offset 以内，形成两端尖、中间厚的堆叠效果。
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


def make_data(seed=SEED, n_features=N_FEATURES, n_samples=N_SAMPLES):
    """生成模拟的特征取值矩阵与贡献值矩阵。

    先抽取特征取值，再按效应形态库中的非线性函数算出贡献值，并加独立噪声。
    这样各特征的贡献分布会因函数形态不同而呈现不同的偏态与宽度，与真实
    SHAP 结果一致；若直接抽正态贡献值，各特征的形态会彼此雷同。

    返回的四个值按平均绝对贡献降序排列，第 0 项为最重要特征。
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
        shap_j = w * form(x) + rng.normal(0.0, 0.22, n_samples)

        feat_matrix[j] = x
        shap_matrix[j] = shap_j

    mean_abs = np.mean(np.abs(shap_matrix), axis=1)
    order = np.argsort(mean_abs)[::-1]

    return shap_matrix[order], feat_matrix[order], mean_abs[order], order


def color_values(shap_matrix, feat_matrix, mode):
    """按着色模式返回着色矩阵与色阶范围。

    fixed 模式返回 (None, None, None)，由调用方改用单色。
    """
    if mode == "shap":
        vmax = float(np.percentile(np.abs(shap_matrix), 99.0))
        return shap_matrix, -vmax, vmax
    if mode == "feature":
        return feat_matrix, 0.0, 1.0
    return None, None, None


def plot_layered_summary(shap_matrix, colors, mean_abs, names,
                         vmin=None, vmax=None, mode=COLOR_BY):
    """绘制叠加摘要图。

    参数:
        shap_matrix 贡献值矩阵，形状为特征数乘样本数，行序为重要性降序
        colors      着色矩阵，与 shap_matrix 同形；单色模式下传 None
        mean_abs    各特征的平均绝对贡献，用于背景条长度
        names       特征名，顺序与矩阵行一致
        vmin, vmax  色阶范围
        mode        着色模式

    返回:
        matplotlib 图形对象
    """
    n_features = shap_matrix.shape[0]

    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    # 主横轴范围：按百分位裁掉极端离群点，两端各留少量余量
    flat = shap_matrix.ravel()
    x_lo = float(np.percentile(flat, 0.5))
    x_hi = float(np.percentile(flat, 99.5))
    span = x_hi - x_lo
    x_lo -= span * 0.05
    x_hi += span * 0.05
    ax.set_xlim(x_lo, x_hi)

    # 纵轴：第 0 行重要性最高，置于最上方
    y_pos = np.arange(n_features)[::-1]
    ax.set_ylim(-0.78, n_features - 0.22)

    # ---- 背景层：上方副横轴 + 水平浅灰条 ----
    # 主坐标轴的白色底板必须关闭，否则会盖住下层副坐标轴上的背景条
    ax.patch.set_visible(False)

    # 副横轴的左端取零，条形自左向右伸展，与参考图的版式一致。
    # 置于主坐标轴之下，避免盖住散点。
    ax_top = ax.twiny()
    ax_top.set_zorder(ax.get_zorder() - 1)
    ax_top.patch.set_visible(False)
    ax_top.set_xlim(0.0, float(np.max(mean_abs)) / BAR_SPAN_FRAC)
    ax_top.barh(y_pos, mean_abs, left=0.0, height=BAR_HEIGHT,
                color=C_BAR, edgecolor="none", zorder=0)
    ax_top.set_xlabel(LABEL_X_TOP, fontsize=FS_AXIS, labelpad=3.0)
    ax_top.tick_params(axis="x", labelsize=FS_TICK, length=3.0, width=0.7)
    for side in ("bottom", "left", "right"):
        ax_top.spines[side].set_visible(False)

    # ---- 前景层：主横轴上的蜜蜂散点 ----
    bin_width = (x_hi - x_lo) / float(NBINS_SWARM)

    if SHOW_ZERO:
        ax.axvline(0.0, color=C_ZERO, linestyle="--", linewidth=0.9, zorder=1)

    sc = None
    for j in range(n_features):
        jitter = beeswarm_offsets(shap_matrix[j], bin_width)
        yj = y_pos[j] + jitter

        if mode == "fixed" or colors is None:
            ax.scatter(shap_matrix[j], yj, s=MS_POINT, color=C_FIXED,
                       alpha=ALPHA_POINT, linewidths=0.0, zorder=3)
        else:
            sc = ax.scatter(shap_matrix[j], yj, c=colors[j], cmap=CMAP,
                            vmin=vmin, vmax=vmax, s=MS_POINT,
                            alpha=ALPHA_POINT, linewidths=0.0, zorder=3)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=FS_TICK)
    ax.set_xlabel(LABEL_X, fontsize=FS_AXIS)
    ax.tick_params(axis="x", labelsize=FS_TICK, length=3.0, width=0.7)
    ax.tick_params(axis="y", length=0.0)

    # 主面板不画网格，背景条已承担纵向的分行指引
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    # ---- 色条 ----
    if SHOW_CBAR and sc is not None:
        label = CBAR_LABEL_SHAP if mode == "shap" else CBAR_LABEL_FEATURE
        cbar = fig.colorbar(sc, ax=ax, fraction=0.032, pad=0.018)
        cbar.set_label(label, fontsize=FS_ANNO)
        cbar.ax.tick_params(labelsize=FS_TICK, length=2.2, width=0.6)
        cbar.outline.set_linewidth(0.6)

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    shap_matrix, feat_matrix, mean_abs, order = make_data()
    names = [FEATURE_NAMES[i] for i in order]
    colors, vmin, vmax = color_values(shap_matrix, feat_matrix, COLOR_BY)

    fig = plot_layered_summary(shap_matrix, colors, mean_abs, names,
                               vmin=vmin, vmax=vmax, mode=COLOR_BY)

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
