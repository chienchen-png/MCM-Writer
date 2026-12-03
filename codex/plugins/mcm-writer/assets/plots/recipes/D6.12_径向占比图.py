# -*- coding: utf-8 -*-
"""
D6.12 径向占比图

以等角度分布、径向长度映射数值的扇形柱呈现各类别的占比结构。
与笛卡尔坐标下的堆叠柱相比，本图不强调排序阅读，而强调
「由哪几类构成、各类份额相差多少」的整体结构感。

颜色按数值大小映射同一套连续色阶，色条独立摆放于图外；
若无色条需求，可关闭色条并将扇形改为同一单色。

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
from matplotlib.patches import Polygon, Circle


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.12_径向占比图.svg"
PREVIEW_NAME = "D6.12_径向占比图.png"

SEED = 42

N_CATS = 12               # 类别数，建议不超过 20
START_ANGLE_DEG = 0.0     # 起始角度，0 表示从正右方水平开始，最大扇形置于右侧
GAP_DEG = 5.0             # 相邻扇形之间的角度间隔
INNER_RATIO = 0.05        # 内圈半径占最大值的比例

# 百分比标注贴柱端排布，同时设最小半径下限。短扇形若标注紧随柱端，
# 会向中心聚拢并互相重叠，故无论扇形多短，标注半径不低于下限值
LABEL_PAD_RATIO = 0.030
LABEL_MIN_RATIO = 0.34

LIM_RATIO = 1.24          # 坐标范围相对最大值的倍数

SHOW_PCT = True           # 是否标注百分比
SHOW_CBAR = True          # 是否绘制色条
SHOW_CENTER = True        # 是否绘制中心圆点

# 类别名占位，替换为实际研究的类别名即可
CAT_NAMES = ["类别%02d" % (i + 1) for i in range(N_CATS)]

LABEL_CBAR = "占比（%）"

FIG_WIDTH = 4.50          # 中宽
FIG_HEIGHT = 3.70


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_TICK = 7.0
FS_ANNO = 7.0

CMAP = "RdBu_r"           # 连续色阶，冷暖对撞

C_EDGE = "#ffffff"
C_CENTER = "#3d3d3d"

LW_EDGE = 0.6
LW_AXIS = 0.8

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_cats=N_CATS):
    """生成模拟的占比数据。

    占比按幂律衰减，模拟少数类别贡献主要份额的典型情形。
    """
    rng = np.random.default_rng(seed)

    raw = np.power(np.linspace(1.0, 0.08, n_cats), 1.6)
    raw = raw * rng.normal(1.0, 0.10, n_cats)
    raw = np.clip(raw, 1e-3, None)

    return raw / raw.sum() * 100.0


def sector_polygon(angle_deg, half_deg, r0, r1, n_arc=14):
    """构造扇形多边形顶点。

    扇形由内圈半径 r0 起算、外沿半径 r1 收束，保留内圈留白使
    各扇形在视觉上汇于中心但不重叠。
    """
    a = np.deg2rad(np.linspace(angle_deg - half_deg, angle_deg + half_deg, n_arc))
    outer = np.column_stack([r1 * np.cos(a), r1 * np.sin(a)])
    inner = np.column_stack([r0 * np.cos(a[::-1]), r0 * np.sin(a[::-1])])
    return np.vstack([outer, inner])


def label_rotation(angle_deg):
    """求标注文字的屏幕旋转角，保证文字正向可读。"""
    a = (angle_deg + 180.0) % 360.0 - 180.0
    if a > 90.0:
        a -= 180.0
    elif a < -90.0:
        a += 180.0
    return a


def label_align(angle_deg, rot_deg):
    """按文字方向与径向的夹角决定对齐方式，使文字始终向扇形外侧延伸。"""
    outward = np.cos(np.deg2rad(angle_deg - rot_deg))
    return "left" if outward >= 0.0 else "right"


def plot_radial(values, names):
    """绘制径向占比图。"""
    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    if SHOW_CBAR:
        gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 0.030], wspace=0.03)
        ax = fig.add_subplot(gs[0, 0])
        cax = fig.add_subplot(gs[0, 1])
    else:
        ax = fig.add_subplot(1, 1, 1)
        cax = None

    vmin, vmax = float(np.min(values)), float(np.max(values))
    norm = Normalize(vmin=vmin, vmax=vmax)
    cmap = plt.get_cmap(CMAP)
    r0 = INNER_RATIO * vmax

    step = 360.0 / len(values)
    half = (step - GAP_DEG) / 2.0

    # 扇形层
    for i, v in enumerate(values):
        angle = START_ANGLE_DEG - (i + 0.5) * step
        pts = sector_polygon(angle, half, r0, float(v))
        ax.add_patch(Polygon(pts, closed=True, facecolor=cmap(norm(v)),
                             edgecolor=C_EDGE, linewidth=LW_EDGE, zorder=3))

    # 中心圆点，收束各扇形的视觉起点
    if SHOW_CENTER:
        ax.add_patch(Circle((0.0, 0.0), r0 * 0.60, facecolor=C_CENTER,
                            edgecolor="none", zorder=4))

    # 百分比标注贴柱端排布，短扇形受最小半径下限保护
    if SHOW_PCT:
        for i, v in enumerate(values):
            angle = START_ANGLE_DEG - (i + 0.5) * step
            rr = max(float(v) + LABEL_PAD_RATIO * vmax,
                     LABEL_MIN_RATIO * vmax)
            rot = label_rotation(angle)
            ax.text(rr * np.cos(np.deg2rad(angle)),
                    rr * np.sin(np.deg2rad(angle)),
                    "%.1f%%" % v,
                    rotation=rot,
                    rotation_mode="anchor",
                    fontsize=FS_ANNO, color="#2b2b2b",
                    ha=label_align(angle, rot), va="center", zorder=5)

    ax.set_aspect("equal")
    ax.axis("off")                       # 径向图无笛卡尔轴，数值由标注与色条给出

    # 留出标注所需的外圈余量
    lim = vmax * LIM_RATIO
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_anchor("C")                   # 等比例缩放时保持居中

    if cax is not None:
        sm = ScalarMappable(cmap=CMAP, norm=norm)
        sm.set_array([])
        cbar = fig.colorbar(sm, cax=cax)
        cbar.set_label(LABEL_CBAR, fontsize=FS_ANNO)
        cbar.ax.tick_params(labelsize=FS_TICK, length=2.0, width=0.6)
        cbar.outline.set_linewidth(0.6)

    # 类别名以图注形式给出，图内不重复书写
    print("     类别顺序: " + " / ".join(names))

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    values = make_data()
    fig = plot_radial(values, CAT_NAMES)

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
