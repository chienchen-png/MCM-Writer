# -*- coding: utf-8 -*-
"""
D4.3 火山图

用一张散点图同时呈现大批对象的效应量与显著性，并按方向与显著性分区着色。

横轴为效应量，纵轴为显著性的负对数。二者成漏斗关系：效应越强的对象越容易
显著，因此密集区集中在效应接近零处，向两侧逐渐稀疏上扬。

两条阈值虚线把坐标区划为六块，其中三块有意义：左上为显著负向，右上为显著
正向，下方为不显著。不显著的点用极浅灰，显著的点才用彩色，使视线自动落在
有信息量的少数点上。

部分关键对象以名称标注，标注位置经自动避让，并以细引线连回对应散点。

适用场合：大批对象的效应筛查。组间比较场景下横轴取对数倍数变化，回归筛选
场景下横轴取标准化系数或弹性。若对象数在二十以内，改用 D4.1 森林图或 D4.2
系数点阵图，可同时给出区间。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
from math import erfc, sqrt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D4.3_火山图.svg"
PREVIEW_NAME = "D4.3_火山图.png"

SEED = 42
N_VARS = 2400             # 参与筛查的对象数

X_THRESHOLD = 1.00        # 效应量阈值，横轴虚线的位置
P_THRESHOLD = 0.05        # 显著性阈值，纵轴虚线位置取该值的负对数

LABELS_TOP_N = 16         # 标注的对象数，取显著对象中显著性最高者
LABEL_TEXT_W = 0.118      # 单个标注文字框的宽度，单位为坐标区宽度占比
LABEL_TEXT_H = 0.036      # 单个标注文字框的高度，单位为坐标区高度占比
LABEL_GAP_X = 0.010       # 文字框之间的最小横向间隙
LABEL_GAP_Y = 0.008       # 文字框之间的最小纵向间隙
LABEL_ITERS = 320         # 避让迭代次数，越大越充分
LABEL_PAD = 0.012         # 标注距坐标区边界的最小留白
LABEL_TOP_MAX = 0.955     # 标注中心距顶边的最大位置，防止文字越出边框
LABEL_ANCHOR_GAP = 0.013  # 文字框与锚点之间的最小间距，防止文字盖住自己的散点

# 纵轴上限相对最高点的余量。该值不宜过小：顶部标注若被顶边夹住，无法纵向
# 错开，只能横向互挤，会出现文字重叠。留足余量后，同一水平位置附近的多个
# 标注可以上下排开，各带一条短引线
Y_HEADROOM = 1.26

SHOW_BOX = True           # 是否绘制完整边框
SHOW_LEGEND = True        # 是否绘制图例

# 图例位置。置于图外上方，可彻底避开火山图左上与右上两处标注密集区，
# 也使坐标区完整用于数据。若改回图内，须同时把 LEGEND_BOX 设为图例的
# 占位矩形，否则标注与引线会压住图例。
LEGEND_OUTSIDE = True
LEGEND_BOX = None         # 图内图例的占位矩形，格式为四元组；图外图例置 None

# 对象名占位，替换为实际研究的变量名即可
VAR_NAMES = ["对象%04d" % (i + 1) for i in range(N_VARS)]

LABEL_LEGEND_DOWN = "显著负向"
LABEL_LEGEND_NODIFF = "不显著"
LABEL_LEGEND_UP = "显著正向"

LABEL_X = "效应量"
LABEL_Y = "-log10(P 值)"

FIG_WIDTH = 6.89          # 通栏（标注需要横向空间，单栏过窄）
FIG_HEIGHT = 5.30


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0
FS_LEGEND = 7.0

# 三色分组。不显著点用极浅灰，使密集区后退，突出少数显著点。
# 若目标期刊对色觉障碍有更严格要求，可把绿紫改为蓝橙这一对
C_DOWN = "#3f9188"
C_NODIFF = "#cccccc"
C_UP = "#8b76b8"

C_THR = "#303030"         # 阈值虚线颜色，须与数据点明显区分
C_LEADER = "#5a5a5a"
C_LABEL = "#1f1f1f"

MS_POINT = 7
ALPHA_POINT = 0.55
LW_AXIS = 0.8
LW_THR = 0.9
LW_LEADER = 0.55

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_vars=N_VARS):
    """生成模拟的效应量与显著性数据。

    先抽效应量与标准误，再用二者之比得到检验统计量并换算双侧 P 值。这样做
    而非直接抽 P 值，是为了让显著性由效应与标准误共同决定，从而自然形成
    火山图特有的漏斗形：效应强且估计精确的对象才会显著。

    效应量取双成分正态，多数对象幅度小，少数对象幅度明显，与实际筛查中
    大量变量无效应、个别变量效应突出的情形相符。

    返回 (效应量, 显著性负对数)。
    """
    rng = np.random.default_rng(seed)

    core = rng.normal(0.0, 1.00, n_vars)
    outl = rng.normal(0.0, 2.70, n_vars)
    pick = rng.random(n_vars) < 0.10
    effect = np.where(pick, outl, core)

    # 标准误取正值，估计精度在对象之间不同，精度差异是漏斗形张开的原因
    se = rng.uniform(0.38, 1.35, n_vars)

    z = np.abs(effect / se)
    # 双侧 P 值：P 等于余误差函数在统计量除以根号二处的取值
    p = np.array([erfc(v / sqrt(2.0)) for v in z])
    p = np.maximum(p, 1e-300)          # 防止取对数时为零

    y = -np.log10(p)
    return effect, y


def classify(effect, y, x_thr=X_THRESHOLD, p_thr=P_THRESHOLD):
    """按效应量阈值与显著性阈值把对象分为三组。

    返回布尔数组 (显著负向, 不显著, 显著正向)。
    """
    y_thr = -np.log10(p_thr)
    sig = y >= y_thr

    down = sig & (effect <= -x_thr)
    up = sig & (effect >= x_thr)
    nodiff = ~(down | up)

    return down, nodiff, up


def spread_labels(px, py, xlim, ylim):
    """自动避让标注位置。

    把标注当作有宽高的文字框处理，而非当作点。文字框的横向范围取决于文字
    紧贴锚点的哪一侧：框在锚点右侧则自锚点向右展开，反之向左展开，方向由
    当前框位相对锚点的位置决定，故每次迭代都重新计算。

    两两之间若相碰则沿所需位移较小的一侧互相推开；同时每个框受一个朝向其
    锚点的弱回复力约束，避免被推得过远而失去与散点的对应关系。此外强制文字
    框与锚点保持最小间距，防止文字盖住自己的散点。图例占位区可选避让。

    参数:
        px, py    标注的原始锚点，即对应散点的坐标
        xlim, ylim 坐标区范围，用于归一化

    返回 (标注框靠锚点一侧的横轴坐标, 标注中心纵轴坐标, 文字向右展开的标记)，
    横纵坐标为数据坐标。
    """
    rng = np.random.default_rng(SEED)
    n = len(px)
    if n == 0:
        return np.array([]), np.array([])

    x0, x1 = float(xlim[0]), float(xlim[1])
    y0, y1 = float(ylim[0]), float(ylim[1])
    xw = x1 - x0
    yh = y1 - y0

    ax_ = (np.asarray(px, dtype=float) - x0) / xw
    ay_ = (np.asarray(py, dtype=float) - y0) / yh

    # 初始框位在锚点基础上向外侧微移，再抬高少许并加抖动以打破对称
    outward = np.where(ax_ >= 0.5, 1.0, -1.0)
    nx = ax_ + outward * 0.012
    ny = ay_ + 0.014
    nx += rng.uniform(-0.005, 0.005, n)
    ny += rng.uniform(-0.003, 0.003, n)

    lo = LABEL_PAD
    hi = 1.0 - LABEL_PAD
    lo_r = LABEL_PAD + LABEL_TEXT_W
    hi_r = 1.0 - LABEL_PAD - LABEL_TEXT_W
    box = LEGEND_BOX

    for _ in range(LABEL_ITERS):
        # 文字框默认向背离锚点的一侧展开，若这样会越出坐标区则翻向另一侧
        right = nx >= ax_
        right = np.where(nx > hi_r, False, right)
        right = np.where(nx < lo_r, True, right)

        bx0 = np.where(right, nx, nx - LABEL_TEXT_W)
        bx1 = bx0 + LABEL_TEXT_W
        by0 = ny - LABEL_TEXT_H * 0.5
        by1 = ny + LABEL_TEXT_H * 0.5

        moved = False
        for a in range(n):
            for b in range(a + 1, n):
                ox = min(bx1[a], bx1[b]) - max(bx0[a], bx0[b]) + LABEL_GAP_X
                oy = min(by1[a], by1[b]) - max(by0[a], by0[b]) + LABEL_GAP_Y
                if ox <= 0.0 or oy <= 0.0:
                    continue

                moved = True
                # 沿所需位移较小的一侧推开，减少总位移
                if ox / LABEL_TEXT_W <= oy / LABEL_TEXT_H:
                    push = 0.5 * ox * (1.0 if nx[b] >= nx[a] else -1.0)
                    nx[a] -= push
                    nx[b] += push
                else:
                    push = 0.5 * oy * (1.0 if ny[b] >= ny[a] else -1.0)
                    ny[a] -= push
                    ny[b] += push

        # 避让图例占位区：移到该区右侧或下侧中较近的一侧
        if box is not None:
            for i in range(n):
                if box[0] <= nx[i] <= box[1] and box[2] <= ny[i] <= box[3]:
                    d_right = box[1] - nx[i]
                    d_bottom = ny[i] - box[2]
                    if d_bottom <= d_right:
                        ny[i] = box[2] - LABEL_TEXT_H
                    else:
                        nx[i] = box[1] + LABEL_GAP_X
                    moved = True

        # 向锚点弱回复，并约束在坐标区内。回复力不宜过弱，否则标注在
        # 反复推开的过程中会漂离散点，长引线横跨全图
        nx += (ax_ - nx) * 0.030
        ny += (ay_ - ny) * 0.030

        # 强制文字框与锚点保持最小间距。这是硬约束，须在推开之后施加，
        # 否则文字会盖住自己的散点，使读者找不到标注对应哪个点
        nx = np.where(right, np.maximum(nx, ax_ + LABEL_ANCHOR_GAP),
                      np.minimum(nx, ax_ - LABEL_ANCHOR_GAP))

        # 越界修正需按展开方向分别取值，否则约束后文字仍会伸出边框
        nx = np.where(right, np.clip(nx, lo, hi_r), np.clip(nx, lo_r, hi))
        np.clip(ny, lo, LABEL_TOP_MAX, out=ny)

        if not moved:
            break

    return nx * xw + x0, ny * yh + y0, right


def style_axis(ax, boxed=SHOW_BOX):
    """统一坐标轴外观。

    本图默认保留完整边框。阈值虚线把坐标区划分为若干区域，完整边框有助于
    读者确认各区域的边界与角落。其余图型通常隐藏上右边框，本图为例外。
    """
    if not boxed:
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    ax.tick_params(labelsize=FS_TICK, length=3.0, width=0.7)


def draw_thresholds(ax, x_thr, p_thr):
    """绘制两条阈值虚线。"""
    y_thr = -np.log10(p_thr)
    ax.axvline(-x_thr, color=C_THR, linestyle="--",
               linewidth=LW_THR, zorder=4)
    ax.axvline(x_thr, color=C_THR, linestyle="--",
               linewidth=LW_THR, zorder=4)
    ax.axhline(y_thr, color=C_THR, linestyle="--",
               linewidth=LW_THR, zorder=4)


def draw_labels(ax, idx, xs, ys, names):
    """标注选定的对象，并在位移较大时绘制引线。"""
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()

    lx, ly, right = spread_labels(xs[idx], ys[idx], xlim, ylim)

    for k, i in enumerate(idx):
        # 方位与避让结果保持一致，否则文字会背离预留的框位
        ha = "left" if right[k] else "right"

        # 引线恒画。文字框与锚点之间已强制留有间距，引线用于把两者连接起来，
        # 缺少引线时读者无法判断文字对应哪个散点
        ax.annotate(
            names[i],
            xy=(xs[i], ys[i]),
            xytext=(lx[k], ly[k]),
            fontsize=FS_ANNO, color=C_LABEL, ha=ha, va="center",
            zorder=6,
            arrowprops=dict(arrowstyle="-", color=C_LEADER,
                            linewidth=LW_LEADER, shrinkA=0.5, shrinkB=1.5),
        )


def plot_volcano(effect, y, down, nodiff, up):
    """绘制火山图。"""
    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    # 横轴取对称范围使两侧可比，纵轴自零起并留出顶部余量供标注使用
    x_hi = float(np.percentile(np.abs(effect), 99.6))
    y_hi = float(np.percentile(y, 99.5)) * Y_HEADROOM
    ax.set_xlim(-x_hi, x_hi)
    ax.set_ylim(0.0, y_hi)

    # 绘制次序：不显著点在底，显著点在面，避免少量显著点被密集灰点盖住
    for mask, color in ((nodiff, C_NODIFF), (down, C_DOWN), (up, C_UP)):
        ax.scatter(effect[mask], y[mask], s=MS_POINT, color=color,
                   alpha=ALPHA_POINT, linewidths=0.0, zorder=3)

    draw_thresholds(ax, X_THRESHOLD, P_THRESHOLD)

    ax.set_xlabel(LABEL_X, fontsize=FS_AXIS)
    ax.set_ylabel(LABEL_Y, fontsize=FS_AXIS)
    style_axis(ax)

    if SHOW_LEGEND:
        handles = [
            Line2D([], [], marker="o", linestyle="none", markersize=6.0,
                   markerfacecolor=C_DOWN, markeredgecolor="none",
                   alpha=ALPHA_POINT, label=LABEL_LEGEND_DOWN),
            Line2D([], [], marker="o", linestyle="none", markersize=6.0,
                   markerfacecolor=C_NODIFF, markeredgecolor="none",
                   alpha=ALPHA_POINT, label=LABEL_LEGEND_NODIFF),
            Line2D([], [], marker="o", linestyle="none", markersize=6.0,
                   markerfacecolor=C_UP, markeredgecolor="none",
                   alpha=ALPHA_POINT, label=LABEL_LEGEND_UP),
        ]
        common = dict(fontsize=FS_LEGEND, frameon=False, handlelength=0.9,
                      handletextpad=0.45, labelspacing=0.42)
        if LEGEND_OUTSIDE:
            ax.legend(handles=handles, loc="lower center",
                      bbox_to_anchor=(0.5, 1.008), ncol=len(handles),
                      columnspacing=1.8, borderpad=0.2, borderaxespad=0.0,
                      **common)
        else:
            ax.legend(handles=handles, loc="upper left",
                      borderpad=0.4, borderaxespad=0.7, **common)

    # 标注：取显著对象中显著性最高者
    sig = down | up
    cand = np.where(sig)[0]
    if cand.size > 0:
        order = cand[np.argsort(y[cand])[::-1]][:LABELS_TOP_N]
        draw_labels(ax, order, effect, y, VAR_NAMES)

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    effect, y = make_data()
    down, nodiff, up = classify(effect, y)

    print("     显著负向 %d，不显著 %d，显著正向 %d"
          % (int(down.sum()), int(nodiff.sum()), int(up.sum())))

    fig = plot_volcano(effect, y, down, nodiff, up)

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
