# -*- coding: utf-8 -*-
"""D4.1 森林图通用模板。

运行方式：直接执行本脚本，无需外部数据。
输出：同目录 output/ 下的 SVG 与 PNG 预览。
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = Path(__file__).resolve().parent / "output"
OUT_SVG = OUT_DIR / "D4.1_森林图.svg"
OUT_PNG = OUT_DIR / "D4.1_森林图.png"

LABELS = ["样本甲", "样本乙", "样本丙", "样本丁", "样本戊"]
ESTIMATES = np.array([-0.28, -0.15, 0.03, 0.18, 0.31])
CI_LOW = np.array([-0.43, -0.29, -0.09, 0.04, 0.15])
CI_HIGH = np.array([-0.12, -0.01, 0.15, 0.33, 0.48])
GROUPS = ["甲", "甲", "乙", "乙", "乙"]

X_LABEL = "效应值"
X_LIMITS = (-0.55, 0.58)
X_TICKS = [-0.5, -0.25, 0, 0.25, 0.5]
FIG_SIZE = (3.35, 2.75)


# ============================================================================
# 样式区
# ============================================================================

FONT_CN = "SimSun"
FONT_EN = "Times New Roman"
FS_AXIS = 8.0
FS_TICK = 7.5
FS_ANNO = 7.0

GROUP_STYLE = {
    "甲": {"color": "#607D8B", "marker": "o"},
    "乙": {"color": "#A06B4F", "marker": "s"},
}
C_ZERO = "#969696"
C_AXIS = "#333333"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"


# ============================================================================
# 绘图区
# ============================================================================

def validate_data():
    """检查估计值、区间和分组字段。"""
    n = len(LABELS)
    if not (len(ESTIMATES) == len(CI_LOW) == len(CI_HIGH) == len(GROUPS) == n):
        raise ValueError("标签、估计值、区间与分组的长度必须一致")
    if not np.all(CI_LOW <= ESTIMATES) or not np.all(ESTIMATES <= CI_HIGH):
        raise ValueError("每个估计值必须位于对应置信区间内")
    unknown = sorted(set(GROUPS) - set(GROUP_STYLE))
    if unknown:
        raise ValueError("缺少分组样式：" + ", ".join(unknown))


def plot_forest():
    """绘制点估计、置信区间和零值参考线。"""
    validate_data()
    y = np.arange(len(LABELS))[::-1]
    fig, ax = plt.subplots(figsize=FIG_SIZE, facecolor="white")

    ax.axvline(0, color=C_ZERO, linewidth=0.75, linestyle=(0, (2.2, 2.2)), zorder=1)
    for yi, estimate, low, high, group in zip(
        y, ESTIMATES, CI_LOW, CI_HIGH, GROUPS
    ):
        style = GROUP_STYLE[group]
        ax.errorbar(
            estimate,
            yi,
            xerr=np.array([[estimate - low], [high - estimate]]),
            fmt=style["marker"],
            markersize=5.2,
            markerfacecolor=style["color"],
            markeredgecolor=style["color"],
            markeredgewidth=0.8,
            ecolor=style["color"],
            elinewidth=1.05,
            capsize=2.4,
            capthick=0.85,
            zorder=3,
        )
        ax.annotate(
            f"{estimate:.2f}",
            (high, yi),
            xytext=(4, 0),
            textcoords="offset points",
            va="center",
            ha="left",
            fontsize=FS_ANNO,
            fontfamily=FONT_EN,
            color=C_AXIS,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.15},
            zorder=4,
        )

    ax.set_xlim(*X_LIMITS)
    ax.set_xticks(X_TICKS)
    ax.set_ylim(-0.7, len(LABELS) - 0.3)
    ax.set_yticks(y)
    ax.set_yticklabels(LABELS, fontsize=FS_TICK, fontfamily=FONT_CN)
    ax.set_xlabel(X_LABEL, fontsize=FS_AXIS, fontfamily=FONT_CN)
    ax.tick_params(axis="x", direction="out", length=3.0, width=0.7,
                   labelsize=FS_TICK, colors=C_AXIS)
    ax.tick_params(axis="y", length=0, pad=4, colors=C_AXIS)
    for label in ax.get_xticklabels():
        label.set_fontfamily(FONT_EN)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(C_AXIS)
        ax.spines[side].set_linewidth(0.75)
    fig.subplots_adjust(left=0.26, right=0.96, bottom=0.20, top=0.95)
    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig = plot_forest()
    fig.savefig(OUT_SVG, format="svg", facecolor="white")
    fig.savefig(OUT_PNG, format="png", dpi=300, facecolor="white")
    plt.close(fig)
    print(f"[OK] {OUT_SVG}")
    print(f"[OK] {OUT_PNG}")
    print("[灰度] 甲组=灰蓝圆点；乙组=赭色方点，黑白打印仍可由点形区分")


if __name__ == "__main__":
    main()
