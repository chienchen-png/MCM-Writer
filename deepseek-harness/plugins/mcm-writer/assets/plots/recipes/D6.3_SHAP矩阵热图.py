# -*- coding: utf-8 -*-
"""
D6.3 SHAP 矩阵热图

把每个样本在每个特征上的贡献值同时展开。上行为模型输出的整体趋势线，
下行为贡献矩阵热图，两图共享横轴，便于对照整体趋势与局部贡献。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.3_SHAP矩阵热图.svg"
PREVIEW_NAME = "D6.3_SHAP矩阵热图.png"

SEED = 42
N_FEATURES = 10
N_SAMPLES = 500
N_GROUPS = 5              # 样本分块数，用于形成热图的成片结构

# 特征名占位，行序自上而下为重要性由高到低
FEATURE_NAMES = ["变量%02d" % (i + 1) for i in range(N_FEATURES)]

LABEL_X = "样本序号"
LABEL_LINE = "模型输出"
CBAR_LABEL = "贡献值"

FIG_WIDTH = 6.89          # 通栏宽度（英寸）
FIG_HEIGHT = 4.20

# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_TITLE = 8.0
FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0

CMAP = "RdBu_r"
C_LINE = "#4d4d4d"
LW_LINE = 0.8
LW_AXIS = 0.8

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_features=N_FEATURES, n_samples=N_SAMPLES, n_groups=N_GROUPS):
    """生成模拟的贡献值矩阵与模型输出序列。

    样本按连续分块，每块由少数特征主导，从而在热图上形成成片的结构；
    块内再叠加随机波动，形成细条纹理。
    """
    rng = np.random.default_rng(seed)

    base = rng.normal(0.0, 0.35, (n_features, n_samples))
    group_id = np.repeat(np.arange(n_groups), n_samples // n_groups)

    for g in range(n_groups):
        mask = group_id == g
        # 每块由两个特征主导，主导方向交替
        lead = [(g * 2) % n_features, (g * 2 + 1) % n_features]
        for k, j in enumerate(lead):
            sign = 1.0 if (g + k) % 2 == 0 else -1.0
            base[j, mask] += sign * rng.normal(1.30, 0.45, int(mask.sum()))

    shap_matrix = base

    # 模型输出为该样本全部特征贡献之和加常数项
    f_x = shap_matrix.sum(axis=0) + rng.normal(0.0, 0.20, n_samples)

    return shap_matrix, f_x


def style_axis(ax):
    """统一坐标轴外观。"""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(labelsize=FS_TICK)


def plot_shap_heatmap(shap_matrix, f_x, names):
    """绘制趋势线加贡献矩阵热图的复合图。"""
    n_features = shap_matrix.shape[0]

    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")
    gs = GridSpec(2, 2, figure=fig, height_ratios=[0.80, 3.60],
                  width_ratios=[50.0, 1.0], hspace=0.10, wspace=0.03)

    ax_line = fig.add_subplot(gs[0, 0])
    ax_heat = fig.add_subplot(gs[1, 0])
    ax_cbar = fig.add_subplot(gs[1, 1])

    n_samples = shap_matrix.shape[1]
    x_axis = np.arange(n_samples)

    # --- 上行：模型输出趋势线 ---
    ax_line.plot(x_axis, f_x, color=C_LINE, linewidth=LW_LINE)
    ax_line.axhline(0.0, color="#b0b0b0", linestyle="--", linewidth=0.7)
    ax_line.set_xlim(-0.5, n_samples - 0.5)
    ax_line.set_yticks([])
    ax_line.set_ylabel(LABEL_LINE, fontsize=FS_ANNO)
    ax_line.set_xticks([])
    for side in ("top", "right", "left", "bottom"):
        ax_line.spines[side].set_visible(False)
    ax_line.tick_params(left=False, bottom=False)

    # --- 下行：贡献值热图 ---
    vmax = float(np.percentile(np.abs(shap_matrix), 99.0))
    im = ax_heat.imshow(
        shap_matrix, aspect="auto", cmap=CMAP,
        vmin=-vmax, vmax=vmax, interpolation="nearest",
        extent=[-0.5, n_samples - 0.5, n_features - 0.5, -0.5],
    )

    ax_heat.set_yticks(np.arange(n_features))
    ax_heat.set_yticklabels(names, fontsize=FS_TICK)
    ax_heat.set_xlabel(LABEL_X, fontsize=FS_AXIS)
    ax_heat.set_ylabel("特征", fontsize=FS_AXIS)
    ax_heat.tick_params(labelsize=FS_TICK)
    for side in ("top", "right"):
        ax_heat.spines[side].set_visible(False)

    # 与上行共享横轴范围
    ax_heat.set_xlim(-0.5, n_samples - 0.5)

    # --- 独立色条 ---
    cbar = fig.colorbar(im, cax=ax_cbar)
    cbar.set_label(CBAR_LABEL, fontsize=FS_ANNO)
    cbar.ax.tick_params(labelsize=FS_TICK)
    cbar.outline.set_linewidth(LW_AXIS)

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    shap_matrix, f_x = make_data()
    fig = plot_shap_heatmap(shap_matrix, f_x, FEATURE_NAMES)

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
