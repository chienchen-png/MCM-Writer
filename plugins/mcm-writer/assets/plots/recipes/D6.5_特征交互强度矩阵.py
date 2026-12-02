# -*- coding: utf-8 -*-
"""
D6.5 特征交互强度矩阵

方阵网格，对角线留空。左下三角为交互强度数值与色块，右上三角为交互散点。
用于判断两个特征联合作用时对模型输出的影响强弱。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.colors import Normalize
from matplotlib import cm

# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.5_特征交互强度矩阵.svg"
PREVIEW_NAME = "D6.5_特征交互强度矩阵.png"

SEED = 42
N_FEATURES = 7
N_POINTS = 60             # 每个交互散点图的点数

FEATURE_NAMES = ["变量%02d" % (i + 1) for i in range(N_FEATURES)]

CBAR_LABEL = "交互强度"
SCATTER_CMAP = "RdBu_r"

FIG_WIDTH = 6.30          # 中至通栏宽度（方阵网格需较大画布）
FIG_HEIGHT = 5.90

# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0
FS_CELL = 6.5

CMAP = "Reds"
C_TEXT_DARK = "#1a1a1a"
C_TEXT_LIGHT = "#ffffff"
LW_AXIS = 0.8
LW_MAX = 1.0

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_features=N_FEATURES, n_points=N_POINTS):
    """生成模拟的交互强度矩阵与各特征对的散点数据。

    强度矩阵对称，取值落在零至一之间，并按特征序号设置梯度，
    使矩阵呈现自左上向右下递减的结构。
    """
    rng = np.random.default_rng(seed)

    strength = np.zeros((n_features, n_features))
    base_order = np.arange(n_features)

    # 特征越靠前，与其他特征的交互越强
    for i in range(n_features):
        for j in range(i + 1, n_features):
            decay = np.exp(-0.35 * (i + j))
            value = float(np.clip(rng.uniform(0.25, 1.0) * (0.55 + decay), 0.0, 1.0))
            strength[i, j] = value
            strength[j, i] = value

    # 每个特征对生成一组散点，强度越高散点的相关方向越一致
    scatter = {}
    for i in range(n_features):
        for j in range(i + 1, n_features):
            rho = 0.15 + 0.70 * strength[i, j]
            z = rng.normal(0, 1, (n_points, 2))
            x = z[:, 0]
            y = rho * x + np.sqrt(max(1.0 - rho ** 2, 0.0)) * z[:, 1]
            sign = 1.0 if (i + j) % 3 != 0 else -1.0
            scatter[(i, j)] = (x, sign * y)

    return strength, scatter


def plot_interaction_matrix(strength, scatter, names):
    """绘制双三角复合交互矩阵。"""
    n = len(names)

    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")
    gs = GridSpec(n, n, figure=fig, hspace=0.08, wspace=0.08)

    norm = Normalize(vmin=0.0, vmax=1.0)
    cmap = plt.get_cmap(CMAP)

    axes = np.empty((n, n), dtype=object)

    for i in range(n):
        for j in range(n):
            ax = fig.add_subplot(gs[i, j])
            axes[i, j] = ax
            ax.set_xticks([])
            ax.set_yticks([])

            if i == j:
                # 对角线留空：保留坐标区以便首行首列的标签正常绘制
                ax.set_facecolor("white")
                for side in ("top", "right", "bottom", "left"):
                    ax.spines[side].set_visible(False)
                continue

            if i > j:
                # 左下三角：强度数值与色块
                val = strength[i, j]
                ax.set_facecolor(cmap(norm(val)))
                ax.text(0.5, 0.5, "%.2f" % val, transform=ax.transAxes,
                        ha="center", va="center", fontsize=FS_CELL,
                        color=C_TEXT_LIGHT if val > 0.55 else C_TEXT_DARK)
            else:
                # 右上三角：交互散点（单元格为第 i 行第 j 列，i 小于 j，键为 (i, j)）
                xs, ys = scatter[(i, j)]
                ax.scatter(xs, ys, s=3.2, c=xs, cmap=SCATTER_CMAP,
                           alpha=0.75, edgecolors="none")
                ax.set_xlim(-3.1, 3.1)
                ax.set_ylim(-3.1, 3.1)

            for side in ("top", "right", "bottom", "left"):
                ax.spines[side].set_linewidth(0.55)
                ax.spines[side].set_color("#8c8c8c")

    # 顶部与左侧标签
    for j in range(n):
        axes[0, j].set_title(names[j], fontsize=FS_TICK, pad=3.0)
    for i in range(n):
        axes[i, 0].set_ylabel(names[i], fontsize=FS_TICK,
                              rotation=0, ha="right", va="center",
                              labelpad=8.0)

    # 独立色条，横向置于矩阵下方并居中
    panel_axes = [axes[i, j] for i in range(n) for j in range(n) if i != j]
    sm = cm.ScalarMappable(norm=norm, cmap=cmap)
    cbar = fig.colorbar(sm, ax=panel_axes, orientation="horizontal",
                        fraction=0.042, pad=0.055, aspect=38)
    cbar.set_label(CBAR_LABEL, fontsize=FS_ANNO, labelpad=3.0)
    cbar.ax.tick_params(labelsize=FS_TICK)
    cbar.outline.set_linewidth(LW_AXIS)

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    strength, scatter = make_data()
    fig = plot_interaction_matrix(strength, scatter, FEATURE_NAMES)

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
