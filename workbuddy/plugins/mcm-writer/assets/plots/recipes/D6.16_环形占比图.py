# -*- coding: utf-8 -*-
"""
D6.16 环形占比图

以等半径环带呈现各类别的份额构成：**角度**编码份额，环带首尾相接构成一个整环。
与 D6.12 径向占比图的差别在编码通道：D6.12 等角度、以**半径**编码数值，不要求
各类别构成整体；本图要求数值构成整体，以**角度**编码份额，径向宽度固定，
从而把「份额」与「另一维度」同时放进一个环面：

    角度通道  份额。扇环的角度宽度正比于该类别的占比，可读出构成结构。
    颜色通道  第二变量，如各类别的特征均值或效应量，配内嵌色条读取。

两个通道分工明确，读者从一个环面即可读出「占多少」与「取值多少」两层信息。
若只需要份额一层，把 COLOR_BY 设为 "share"，颜色改由份额自身编码，
此时可关闭色条。

中空区域是本图与径向占比图在版面上的主要差别。中空不承载数据，用来安放色条，
否则会留下大片空白。若把本图作为内嵌辅图使用（见 spec-academic 第九节 9.6），
须缩小半径标注字号并去掉色条，仅保留环面与份额标注。

环带的两端相接处有一条缝，靠 START_ANGLE_DEG 与 GAP_DEG 控制。
两个常量配合即可让首尾两条数据落在读者先看到的位置，通常把份额最大的一条
放在正上方。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize, LinearSegmentedColormap
from matplotlib.patches import Wedge, Circle


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.16_环形占比图.svg"
PREVIEW_NAME = "D6.16_环形占比图.png"

SEED = 42

N_CATS = 15               # 类别数。超过二十条时扇环过窄，标注互相挤压，宜改分面
START_ANGLE_DEG = 90.0    # 首条数据的角度。九十为正上方，其后顺时针排布
GAP_DEG = 0.9             # 相邻扇环之间的角度间隔，留出缝以免两色相接难分

# 环带内外半径之比。中空区域由此确定，色条须放得进去
INNER_RATIO = 0.60
OUTER_RATIO = 1.00

# 着色依据，取 value 或 share
#   value  颜色编码第二变量，配色条。读法与 D6.11 依赖图一致，可跨图对照
#   share  颜色编码份额自身，此时份额由角度与颜色双重编码，色条可关
COLOR_BY = "value"

SHOW_CBAR = True          # 是否绘制色条。置于中空处，不占外部版面
SHOW_NAME = True          # 标注是否携带类别名。类别名已由图注给出时可关闭
SHOW_PCT = True           # 标注是否携带份额

# 标注距外沿的径向余量，取外圈半径的比例
LABEL_PAD_RATIO = 0.055

LIM_RATIO = 1.34          # 坐标范围相对外圈半径的倍数，为外圈标注留出余量

# 类别名占位，替换为实际研究的类别名即可
CAT_NAMES = ["变量%02d" % (i + 1) for i in range(N_CATS)]

LABEL_CBAR_VALUE = "特征取值"
LABEL_CBAR_SHARE = "占比（%）"

FIG_WIDTH = 4.50          # 中宽。环形图的半径受宽度与高度共同约束，不宜过窄
FIG_HEIGHT = 3.90


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_TICK = 7.0
FS_ANNO = 7.0

# 顺序色带，低端浅、高端深。低端取暖调浅棕而非近白：#F7F1EC 一类近白色
# 与纸面几乎无异，读者会把份额最小的一条误认为未填色，故按
# spec-academic 第二节的要求截去浅端
CMAP_NAME = "seq_brick"
CMAP_COLORS = ["#EFDCCF", "#E2AC8C", "#C4653F", "#8A2A18", "#6E180C"]

C_EDGE = "#ffffff"        # 扇环描边用白色，与纸面同色，使相邻扇环互不粘连
C_CENTER = "#ffffff"      # 中空区域填白，避免环内出现底色
C_TEXT = "#2b2b2b"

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
    """生成模拟的份额与第二变量。

    份额按幂律衰减，模拟少数类别贡献主要份额的典型情形；第二变量取份额的
    单调变换加噪声，使颜色与角度大体同向但留有差异，便于检验两个通道是否
    都能读出。
    """
    rng = np.random.default_rng(seed)

    raw = np.power(np.linspace(1.0, 0.06, n_cats), 1.5)
    raw = raw * rng.normal(1.0, 0.12, n_cats)
    raw = np.clip(raw, 1e-3, None)
    share = raw / raw.sum() * 100.0

    value = 0.2 + 1.3 * (share / share.max())
    value = value * rng.normal(1.0, 0.10, n_cats)
    value = np.clip(value, 0.0, None)

    return share, value


def label_rotation(angle_deg):
    """求标注文字的屏幕旋转角，保证文字正向可读。

    环形图的标注沿半径方向书写。角度落在左半周时文字会上下颠倒，
    故加转一百八十度把它翻正，再同步调整对齐方式。
    """
    a = (angle_deg + 180.0) % 360.0 - 180.0
    if a > 90.0:
        a -= 180.0
    elif a < -90.0:
        a += 180.0
    return a


def label_align(angle_deg, rot_deg):
    """按文字方向与径向的夹角决定对齐方式，使文字始终向环外延伸。"""
    outward = np.cos(np.deg2rad(angle_deg - rot_deg))
    return "left" if outward >= 0.0 else "right"


def draw_ring(ax, share, colors, r_out, r_in):
    """绘制扇环，并返回各扇环的中心角度。"""
    step = 360.0 / len(share)
    half = (step - GAP_DEG) / 2.0
    angles = []

    for i, pct in enumerate(share):
        angle = START_ANGLE_DEG - (i + 0.5) * step
        angles.append(angle)
        ax.add_patch(Wedge((0.0, 0.0), r_out,
                           theta1=angle - half, theta2=angle + half,
                           width=r_out - r_in,
                           facecolor=colors[i], edgecolor=C_EDGE,
                           linewidth=LW_EDGE, zorder=3))

    return angles


def draw_labels(ax, angles, share, names, r_out):
    """沿环外沿书写类别名与份额。"""
    for angle, pct, name in zip(angles, share, names):
        parts = []
        if SHOW_NAME:
            parts.append(name)
        if SHOW_PCT:
            parts.append("%.1f%%" % pct)
        if not parts:
            continue

        rr = r_out * (1.0 + LABEL_PAD_RATIO)
        rot = label_rotation(angle)
        ax.text(rr * np.cos(np.deg2rad(angle)),
                rr * np.sin(np.deg2rad(angle)),
                " ".join(parts),
                rotation=rot,
                rotation_mode="anchor",
                fontsize=FS_ANNO, color=C_TEXT,
                ha=label_align(angle, rot), va="center", zorder=5)


def draw_inner_cbar(fig, ax, norm, cmap, r_in, r_out, label):
    """在中空区域绘制竖直色条。

    中空半径换算到坐标轴比例后，色条取其中约六成高度并居中略偏左，
    右侧留给刻度数值。色条高度随中空自动伸缩，改 INNER_RATIO 时不必另调。
    """
    lim = r_out * LIM_RATIO
    hollow = (r_in / lim) / 2.0          # 中空半径占坐标轴半宽的比

    h = hollow * 1.20                    # 色条高度
    w = 0.028
    # 色条整体偏左，右侧依次留给刻度数值与轴标题。轴标题用 labelpad 与刻度
    # 数值拉开，二者同处中空而不相接
    cx = 0.50 - 0.125

    cax = ax.inset_axes([cx, 0.5 - h / 2.0, w, h], transform=ax.transAxes)
    sm = ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, cax=cax)
    cbar.set_label(label, fontsize=FS_ANNO, labelpad=3.0)
    cbar.ax.tick_params(labelsize=FS_TICK, length=2.0, width=0.6, pad=1.5)
    cbar.outline.set_linewidth(0.6)
    cbar.ax.yaxis.set_ticks_position("right")
    cbar.ax.yaxis.set_label_position("right")


def plot_ring(share, value, names):
    """绘制环形占比图。"""
    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")
    ax = fig.add_subplot(1, 1, 1)

    r_out = OUTER_RATIO
    r_in = INNER_RATIO

    if COLOR_BY == "share":
        color_data = share
        cmap_name, label = LABEL_CBAR_SHARE, "占比（%）"
    else:
        color_data = value
        cmap_name, label = LABEL_CBAR_VALUE, LABEL_CBAR_VALUE

    cmap = LinearSegmentedColormap.from_list(CMAP_NAME, CMAP_COLORS)
    norm = Normalize(vmin=float(np.min(color_data)),
                     vmax=float(np.max(color_data)))
    colors = [cmap(norm(float(v))) for v in color_data]

    # 中空填白，再叠环带，最后标数
    ax.add_patch(Circle((0.0, 0.0), r_in, facecolor=C_CENTER,
                        edgecolor="none", zorder=2))

    angles = draw_ring(ax, share, colors, r_out, r_in)
    draw_labels(ax, angles, share, names, r_out)

    if SHOW_CBAR:
        draw_inner_cbar(fig, ax, norm, cmap, r_in, r_out, label)

    # 环形图无笛卡尔轴，数值由标注与色条给出
    ax.set_aspect("equal", adjustable="box", anchor="C")
    ax.axis("off")

    lim = r_out * LIM_RATIO
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)

    if COLOR_BY == "share":
        print("     着色依据: 份额自身，色条含义与角度一致")
    else:
        print("     着色依据: 第二变量，角度与颜色分表份额与取值")

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    share, value = make_data()
    fig = plot_ring(share, value, CAT_NAMES)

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
