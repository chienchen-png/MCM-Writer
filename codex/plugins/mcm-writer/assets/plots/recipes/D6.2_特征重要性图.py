# -*- coding: utf-8 -*-
"""
D6.2 特征重要性图

水平条形图，按贡献由大到小排列特征。提供两种着色形态：

    group   按特征所属类别着色，配分类图例。用于同时表达
            「哪些特征重要」与「重要特征集中在哪一类变量」。
    diverge 按贡献值发散着色，条形内嵌数值标签。用于强调量级差异，
            在带符号贡献下同时表达作用方向。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize, TwoSlopeNorm
from matplotlib.patches import Patch


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.2_特征重要性图.svg"
PREVIEW_NAME = "D6.2_特征重要性图.png"

SEED = 42
N_FEATURES = 12

# 着色形态，取 group 或 diverge
STYLE_MODE = "group"

# 特征名占位，替换为实际研究的变量名即可
FEATURE_NAMES = ["变量%02d" % (i + 1) for i in range(N_FEATURES)]

# 类别占位，类别数不超过五类。分类型配色遵循学术规范的上限
GROUP_NAMES = ["类别甲", "类别乙", "类别丙", "类别丁", "类别戊"]
N_GROUPS = 4

# 每个特征所属的类别索引，替换为实际归属关系
GROUP_OF_FEATURE = np.arange(N_FEATURES) % N_GROUPS

LABEL_X_GROUP = "平均绝对贡献"
LABEL_X_DIVERGE = "平均贡献值"
LABEL_LEGEND = "变量类别"

FIG_WIDTH = 4.50          # 中宽（特征名较长，单栏宽度不足以安放标签）
FIG_HEIGHT = 3.80


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0
FS_LEGEND = 7.0

# 分类配色，低饱和撞色，数量与 N_GROUPS 对应
C_GROUP = ["#b5443c", "#3f9d95", "#1e6b66", "#2e4d75", "#dda478"]

# 连续配色，冷暖对撞
CMAP = "RdBu_r"

C_EDGE = "#ffffff"
C_ZERO = "#808080"
LW_BAR = 0.5
BAR_HEIGHT = 0.66
LW_AXIS = 0.8

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(mode, seed=SEED, n_features=N_FEATURES):
    """生成模拟的贡献数据。

    group 形态返回非负的平均绝对贡献，diverge 形态返回带符号的平均贡献。
    两种情况均按绝对值降序排列，并同步返回排序索引以便重排特征名。
    """
    rng = np.random.default_rng(seed)

    if mode == "group":
        base = np.linspace(1.00, 0.08, n_features)
        values = base * rng.normal(1.0, 0.07, n_features)
        values = np.clip(values, 0.02, None)
    else:
        base = np.linspace(1.00, 0.12, n_features)
        values = base * rng.normal(1.0, 0.16, n_features)
        negative = rng.random(n_features) < 0.35
        values[negative] *= -1.0

    order = np.argsort(np.abs(values))[::-1]
    return values[order], order


def style_axis(ax, axis="x"):
    """统一坐标轴外观，按需保留浅灰网格。"""
    ax.grid(True, axis=axis, color="#d9d9d9", linewidth=0.6, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def plot_importance(values, names, groups, mode):
    """绘制特征重要性水平条形图。

    参数:
        values  贡献数值，已按绝对值降序排列
        names   特征名，顺序与 values 一致
        groups  特征所属类别索引，仅 group 形态使用
        mode    着色形态，group 或 diverge

    返回:
        matplotlib 图形对象
    """
    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    y = np.arange(len(names))

    if mode == "group":
        colors = [C_GROUP[g % len(C_GROUP)] for g in groups]
        bars = ax.barh(y, values, height=BAR_HEIGHT, color=colors,
                       edgecolor=C_EDGE, linewidth=LW_BAR, zorder=3)
        ax.set_xlabel(LABEL_X_GROUP, fontsize=FS_AXIS)

        # 分类图例，只列出实际出现的类别，顺序固定
        used = sorted(set(int(g) for g in groups))
        handles = [Patch(facecolor=C_GROUP[g % len(C_GROUP)],
                         edgecolor=C_EDGE, linewidth=LW_BAR,
                         label=GROUP_NAMES[g]) for g in used]
        ax.legend(handles=handles, loc="lower right", fontsize=FS_LEGEND,
                  frameon=True, facecolor="white", edgecolor="#cccccc",
                  framealpha=0.92, handlelength=1.0, handletextpad=0.5,
                  borderpad=0.4, labelspacing=0.32, title=None)
        ax.set_xlim(0.0, float(np.max(values)) * 1.06)
    else:
        vmax = float(np.max(np.abs(values)))
        norm = TwoSlopeNorm(vmin=-vmax, vcenter=0.0, vmax=vmax)
        colors = plt.get_cmap(CMAP)(norm(values))
        bars = ax.barh(y, values, height=BAR_HEIGHT, color=colors,
                       edgecolor=C_EDGE, linewidth=LW_BAR, zorder=3)
        ax.set_xlabel(LABEL_X_DIVERGE, fontsize=FS_AXIS)

        # 零参考线，与数据条区分
        ax.axvline(0.0, color=C_ZERO, linewidth=0.8, linestyle="--", zorder=4)

        # 条内数值标签，正负方向分别靠条端对齐
        span = float(np.max(values) - np.min(values))
        for yi, vi in zip(y, values):
            inside = abs(vi) > 0.16 * span
            if inside:
                ax.text(vi - 0.015 * span * np.sign(vi), yi,
                        "%.2f" % vi, fontsize=FS_ANNO, color="white",
                        ha="right" if vi > 0 else "left", va="center", zorder=5)
            else:
                ax.text(vi + 0.015 * span * np.sign(vi), yi,
                        "%.2f" % vi, fontsize=FS_ANNO, color="#333333",
                        ha="left" if vi > 0 else "right", va="center", zorder=5)

        pad = 0.10 * span
        ax.set_xlim(float(np.min(values)) - pad, float(np.max(values)) + pad)

        # 色条独立摆放于右侧，不覆盖数据区
        sm = ScalarMappable(cmap=CMAP, norm=Normalize(vmin=-vmax, vmax=vmax))
        sm.set_array([])
        cbar = fig.colorbar(sm, ax=ax, fraction=0.030, pad=0.02)
        cbar.set_label("贡献值", fontsize=FS_ANNO)
        cbar.ax.tick_params(labelsize=FS_TICK, length=2.0, width=0.6)
        cbar.outline.set_linewidth(0.6)

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=FS_TICK)
    ax.invert_yaxis()                       # 最重要的特征置于顶部
    ax.set_ylim(len(names) - 0.35, -0.65)
    ax.tick_params(axis="x", labelsize=FS_TICK)
    ax.tick_params(axis="y", length=0.0)
    style_axis(ax, axis="x")

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    values, order = make_data(STYLE_MODE)
    names = [FEATURE_NAMES[i] for i in order]
    groups = GROUP_OF_FEATURE[order]

    fig = plot_importance(values, names, groups, STYLE_MODE)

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
