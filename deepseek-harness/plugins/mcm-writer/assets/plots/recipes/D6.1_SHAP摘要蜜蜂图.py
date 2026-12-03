# -*- coding: utf-8 -*-
"""
D6.1 SHAP 摘要蜜蜂图

全局特征贡献总览图。纵轴为按重要性排序的特征，横轴为样本的贡献值，
每个点为一个样本，点色映射该样本在该特征上的取值高低。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.1_SHAP摘要蜜蜂图.svg"
PREVIEW_NAME = "D6.1_SHAP摘要蜜蜂图.png"

SEED = 42
N_FEATURES = 10
N_SAMPLES = 800

# 特征名占位，与同组分析的其他图保持同一组顺序
FEATURE_NAMES = ["变量%02d" % (i + 1) for i in range(N_FEATURES)]

LABEL_X = "贡献值"
CBAR_LABEL = "特征值"

FIG_WIDTH = 6.89          # 通栏宽度（英寸）
FIG_HEIGHT = 4.35

# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_TITLE = 8.0
FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0
FS_LEGEND = 7.0

CMAP = "RdBu_r"           # 发散色带：高值暖色，低值冷色
C_ZERO = "#808080"
C_GRID = "#e0e0e0"

MS_POINT = 7
ALPHA_POINT = 0.72
LW_AXIS = 0.8

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def beeswarm_offsets(x, bin_width, max_offset=0.40):
    """计算蜜蜂图的纵向偏移。

    把横轴按 bin_width 分箱，同一箱内的点按 0、+1、-1、+2、-2 的顺序上下交替排列，
    再把偏移归一化到 max_offset 以内，形成堆叠效果。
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
    """生成模拟的贡献值矩阵与特征值矩阵。

    重要特征的贡献值分布更宽、中心偏移更大；特征值与该特征的贡献值正相关，
    以便散点的颜色呈现与参考图一致的分布梯度。
    """
    rng = np.random.default_rng(seed)

    shap_matrix = np.zeros((n_features, n_samples))
    feat_matrix = np.zeros((n_features, n_samples))

    # 重要性权重：从高到低排列
    weights = np.linspace(1.6, 0.20, n_features)

    for j in range(n_features):
        w = weights[j]
        # 贡献值分布：正态，宽度随重要性变化
        shap_j = rng.normal(0.0, w * 2.2, n_samples)

        # 部分特征中心偏移，形成不同方向的推动
        shift = w * 1.1 * (1.0 if j % 3 == 0 else (-0.6 if j % 3 == 1 else 0.15))
        shap_j = shap_j + shift

        # 特征值：与贡献值正相关，并加独立噪声
        fv = shap_j / (w * 2.2 + 1e-9) * 0.45 + rng.normal(0, 0.9, n_samples)
        # 归一化到 0 至 1
        fv = (fv - fv.min()) / (fv.max() - fv.min() + 1e-9)

        shap_matrix[j] = shap_j
        feat_matrix[j] = fv

    # 不做行序翻转：第 0 行重要性最高，绘制时置于图上方
    return shap_matrix, feat_matrix


def style_axis(ax):
    """统一坐标轴外观。"""
    ax.grid(True, axis="x", color=C_GRID, linewidth=0.55, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def plot_shap_summary(shap_matrix, feat_matrix, names):
    """绘制 SHAP 摘要蜜蜂图。"""
    n_features, n_samples = shap_matrix.shape

    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    all_values = shap_matrix.ravel()
    x_lo = float(np.percentile(all_values, 0.5))
    x_hi = float(np.percentile(all_values, 99.5))
    span = x_hi - x_lo
    x_lo -= span * 0.06
    x_hi += span * 0.06

    bin_width = span / 90.0

    ax.axvline(0.0, color=C_ZERO, linestyle="--", linewidth=1.0, zorder=1)

    sc = None
    y_positions = np.arange(n_features)[::-1]
    for j in range(n_features):
        jitter = beeswarm_offsets(shap_matrix[j], bin_width)
        sc = ax.scatter(
            shap_matrix[j], y_positions[j] + jitter,
            c=feat_matrix[j], cmap=CMAP, vmin=0.0, vmax=1.0,
            s=MS_POINT, alpha=ALPHA_POINT, edgecolors="none", zorder=3,
        )

    ax.set_yticks(y_positions)
    ax.set_yticklabels(names, fontsize=FS_TICK)
    ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(-0.75, n_features - 0.25)
    ax.set_xlabel(LABEL_X, fontsize=FS_AXIS)
    ax.tick_params(axis="x", labelsize=FS_TICK)
    style_axis(ax)

    cbar = fig.colorbar(sc, ax=ax, fraction=0.030, pad=0.018)
    cbar.set_label(CBAR_LABEL, fontsize=FS_ANNO)
    cbar.ax.tick_params(labelsize=FS_TICK)
    cbar.outline.set_linewidth(LW_AXIS)

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    shap_matrix, feat_matrix = make_data()
    fig = plot_shap_summary(shap_matrix, feat_matrix, FEATURE_NAMES)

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
