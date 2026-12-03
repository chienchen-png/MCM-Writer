# -*- coding: utf-8 -*-
"""
D6.4 主效应与交互效应分解图

把各特征对模型输出的平均绝对贡献拆分为两部分：
主效应（单个特征自身的影响）与交互效应（特征之间联合产生的影响）。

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
OUT_NAME = "D6.4_主效应与交互效应分解图.svg"
PREVIEW_NAME = "D6.4_主效应与交互效应分解图.png"

SEED = 42
N_FEATURES = 10

# 特征名占位，替换为实际研究的变量名即可
FEATURE_NAMES = ["变量%02d" % (i + 1) for i in range(N_FEATURES)]

LABEL_X = "特征"
LABEL_Y = "平均绝对贡献"
LABEL_MAIN = "主效应"
LABEL_INTER = "交互效应"

FIG_WIDTH = 4.50          # 中宽（类别数多，单栏宽度不足以安放标签）
FIG_HEIGHT = 3.05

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

C_MAIN = "#2c7fb8"        # 主效应色
C_INTER = "#d95f02"       # 交互效应色

BAR_WIDTH = 0.68
LW_AXIS = 0.8
C_GRID = "#d9d9d9"

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_features=N_FEATURES):
    """生成模拟的平均绝对贡献分解数据。

    总量按降序排列，主效应占比在各特征之间略有差异，其余归为交互效应。
    """
    rng = np.random.default_rng(seed)

    # 总量递减，从 15 附近降至 2 附近
    total = np.linspace(15.0, 2.0, n_features)
    total = total * rng.normal(1.0, 0.05, n_features)
    total = np.sort(total)[::-1]

    # 主效应占比在 0.50 至 0.75 之间波动
    ratio_main = rng.uniform(0.50, 0.75, n_features)
    main_effect = total * ratio_main
    interaction = total - main_effect

    return total, main_effect, interaction


def style_axis(ax):
    """统一坐标轴外观。"""
    ax.grid(True, axis="y", color=C_GRID, linewidth=0.6, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def plot_effect_decomposition(total, main_effect, interaction, names):
    """绘制堆叠柱状图，两段分别为主效应与交互效应。"""
    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    x = np.arange(len(names))

    ax.bar(x, main_effect, width=BAR_WIDTH, color=C_MAIN,
           edgecolor="white", linewidth=0.5, label=LABEL_MAIN, zorder=3)
    ax.bar(x, interaction, width=BAR_WIDTH, bottom=main_effect, color=C_INTER,
           edgecolor="white", linewidth=0.5, label=LABEL_INTER, zorder=3)

    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=45, ha="right", fontsize=FS_TICK)
    ax.set_xlabel(LABEL_X, fontsize=FS_AXIS)
    ax.set_ylabel(LABEL_Y, fontsize=FS_AXIS)
    ax.tick_params(axis="y", labelsize=FS_TICK)
    ax.set_ylim(0, float(np.max(total)) * 1.14)
    ax.set_xlim(-0.7, len(names) - 0.3)
    style_axis(ax)

    ax.legend(loc="upper right", fontsize=FS_LEGEND, frameon=True,
              facecolor="white", edgecolor="#cccccc", framealpha=0.92,
              handlelength=1.1, handletextpad=0.5, borderpad=0.4,
              labelspacing=0.35)

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    total, main_effect, interaction = make_data()
    fig = plot_effect_decomposition(total, main_effect, interaction, FEATURE_NAMES)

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
