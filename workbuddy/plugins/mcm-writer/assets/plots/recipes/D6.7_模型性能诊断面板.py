# -*- coding: utf-8 -*-
"""
D6.17 模型性能诊断面板

用于评估监督学习模型的拟合能力与泛化能力，由四个部分组合而成：
主散点（真实值对预测值）、顶部边缘分布、右侧边缘分布、下方残差散点。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from mpl_toolkits.axes_grid1 import make_axes_locatable

# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.7_模型性能诊断面板.svg"
PREVIEW_NAME = "D6.7_模型性能诊断面板.png"

SEED = 42
N_TRAIN = 300
N_TEST = 120

X_LABEL = "真实值"
Y_LABEL = "预测值"
RES_LABEL = "残差"
GROUP_TRAIN = "训练集"
GROUP_TEST = "测试集"

FIG_WIDTH = 5.60
FIG_HEIGHT = 6.40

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

C_TRAIN = "#2c7fb8"
C_TEST = "#d95f02"
C_FIT = "#4d4d4d"
C_IDENT = "#000000"
C_GRID = "#d9d9d9"

LW_AXIS = 0.8
LW_FIT = 1.2
LW_IDENT = 1.2
MS_POINT = 12
ALPHA_POINT = 0.65

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS
plt.rcParams["xtick.major.width"] = LW_AXIS
plt.rcParams["ytick.major.width"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_train=N_TRAIN, n_test=N_TEST):
    """生成模拟的真实值与预测值。真实值取自偏态分布，预测值由线性关系加异方差噪声生成。

    测试集噪声略高于训练集，用于模拟分布偏移下的泛化差距。
    """
    rng = np.random.default_rng(seed)
    n = n_train + n_test

    # 真实值：右偏分布，落在 0 至 10 区间
    actual = rng.gamma(shape=4.0, scale=0.85, size=n)
    actual = np.clip(actual, 0.2, 10.5)

    # 预测值：真实值的线性映射加噪声，噪声随真实值增大而增大（异方差）
    noise_scale = 0.35 + 0.10 * actual
    noise_scale[n_train:] *= 1.55          # 测试集分布偏移
    predicted = 0.55 + 0.82 * actual + rng.normal(0, 1, n) * noise_scale

    group = np.array([GROUP_TRAIN] * n_train + [GROUP_TEST] * n_test)
    return actual, predicted, group


def r2_score(y_true, y_pred):
    """决定系数。"""
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")


def rmse(y_true, y_pred):
    """均方根误差。"""
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def mae(y_true, y_pred):
    """平均绝对误差。"""
    return float(np.mean(np.abs(y_true - y_pred)))


def style_axis(ax, grid_axis="both"):
    """统一坐标轴外观：浅灰网格、细边框、无上右边框。"""
    ax.grid(True, axis=grid_axis, color=C_GRID, linewidth=0.6, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def plot_diagnostic_panel(actual, predicted, group):
    """绘制四部分组合的性能诊断面板。

    主面板与残差面板上下排列，边缘分布用 subgridspec 与主面板对齐，
    通过调整画布与格子比例使主面板接近正方形，一比对线呈 45 度。
    """
    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    outer = GridSpec(2, 1, figure=fig, height_ratios=[4.0, 1.05], hspace=0.50)
    top_block = outer[0].subgridspec(
        2, 2, width_ratios=[5.0, 1.05], height_ratios=[1.0, 5.6],
        hspace=0.06, wspace=0.08,
    )

    ax_top = fig.add_subplot(top_block[0, 0])
    ax_main = fig.add_subplot(top_block[1, 0])
    ax_right = fig.add_subplot(top_block[1, 1])
    ax_corner = fig.add_subplot(top_block[0, 1])
    ax_res = fig.add_subplot(outer[1])

    ax_corner.set_visible(False)

    is_train = group == GROUP_TRAIN
    is_test = group == GROUP_TEST
    resid = predicted - actual

    # --- 主散点 ---
    lim_lo = min(actual.min(), predicted.min()) - 0.6
    lim_hi = max(actual.max(), predicted.max()) + 0.6

    ax_main.plot([lim_lo, lim_hi], [lim_lo, lim_hi], color=C_IDENT,
                 linestyle="--", linewidth=LW_IDENT, label="一比对线", zorder=2)

    coef = np.polyfit(actual, predicted, 1)
    x_line = np.linspace(lim_lo, lim_hi, 100)
    ax_main.plot(x_line, np.polyval(coef, x_line), color=C_FIT,
                 linewidth=LW_FIT, label="拟合线", zorder=3)

    ax_main.scatter(actual[is_train], predicted[is_train], s=MS_POINT,
                    color=C_TRAIN, alpha=ALPHA_POINT, edgecolors="none",
                    label=GROUP_TRAIN, zorder=4)
    ax_main.scatter(actual[is_test], predicted[is_test], s=MS_POINT,
                    color=C_TEST, alpha=ALPHA_POINT, edgecolors="none",
                    label=GROUP_TEST, zorder=4)

    ax_main.set_xlim(lim_lo, lim_hi)
    ax_main.set_ylim(lim_lo, lim_hi)
    ax_main.set_xlabel(X_LABEL, fontsize=FS_AXIS)
    ax_main.set_ylabel(Y_LABEL, fontsize=FS_AXIS)
    ax_main.tick_params(labelsize=FS_TICK)
    style_axis(ax_main)

    # 左上角指标注释框
    txt = (
        f"模型：梯度提升树\n"
        f"$R^2_{{train}}$ = {r2_score(actual[is_train], predicted[is_train]):.2f}，"
        f"$R^2_{{test}}$ = {r2_score(actual[is_test], predicted[is_test]):.2f}\n"
        f"RMSE = {rmse(actual[is_test], predicted[is_test]):.2f}，"
        f"MAE = {mae(actual[is_test], predicted[is_test]):.2f}"
    )
    ax_main.text(0.03, 0.97, txt, transform=ax_main.transAxes,
                 fontsize=FS_ANNO, va="top", ha="left",
                 bbox=dict(boxstyle="round,pad=0.35", facecolor="white",
                           edgecolor="#cccccc", linewidth=0.7))

    ax_main.legend(loc="lower right", fontsize=FS_LEGEND, frameon=True,
                   facecolor="white", edgecolor="#cccccc", framealpha=0.92,
                   markerscale=1.2, handletextpad=0.5, borderpad=0.45)

    # --- 顶部边缘分布（预测值） ---
    bins = np.linspace(lim_lo, lim_hi, 26)
    ax_top.hist(predicted[is_train], bins=bins, color=C_TRAIN,
                alpha=0.55, edgecolor="white", linewidth=0.4)
    ax_top.hist(predicted[is_test], bins=bins, color=C_TEST,
                alpha=0.55, edgecolor="white", linewidth=0.4)
    ax_top.set_xlim(lim_lo, lim_hi)
    ax_top.set_xticks([])
    ax_top.set_yticks([])
    for side in ("top", "right", "left", "bottom"):
        ax_top.spines[side].set_visible(False)

    # --- 右侧边缘分布（真实值） ---
    ax_right.hist(actual[is_train], bins=bins, orientation="horizontal",
                  color=C_TRAIN, alpha=0.55, edgecolor="white", linewidth=0.4)
    ax_right.hist(actual[is_test], bins=bins, orientation="horizontal",
                  color=C_TEST, alpha=0.55, edgecolor="white", linewidth=0.4)
    ax_right.set_ylim(lim_lo, lim_hi)
    ax_right.set_xticks([])
    ax_right.set_yticks([])
    for side in ("top", "right", "left", "bottom"):
        ax_right.spines[side].set_visible(False)

    # --- 下方残差散点 ---
    ax_res.axhline(0.0, color=C_IDENT, linestyle="--",
                   linewidth=LW_IDENT, zorder=2)
    ax_res.scatter(actual[is_train], resid[is_train], s=MS_POINT,
                   color=C_TRAIN, alpha=ALPHA_POINT, edgecolors="none",
                   label=GROUP_TRAIN, zorder=3)
    ax_res.scatter(actual[is_test], resid[is_test], s=MS_POINT,
                   color=C_TEST, alpha=ALPHA_POINT, edgecolors="none",
                   label=GROUP_TEST, zorder=3)
    ax_res.set_xlim(lim_lo, lim_hi)
    ax_res.set_xlabel(X_LABEL, fontsize=FS_AXIS)
    ax_res.set_ylabel(RES_LABEL, fontsize=FS_AXIS)
    ax_res.tick_params(labelsize=FS_TICK)
    style_axis(ax_res)

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    actual, predicted, group = make_data()
    fig = plot_diagnostic_panel(actual, predicted, group)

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
