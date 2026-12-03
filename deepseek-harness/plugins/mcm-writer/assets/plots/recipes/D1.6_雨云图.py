# -*- coding: utf-8 -*-
"""
D1.6 雨云图

在一张图内并置三种分布读数：

    箱线    分位结构，读出中位数、四分位距与极端值范围
    散点    每一个原始观测，读出样本量与个体离散
    小提琴  密度的形状，读出数据集中在哪、是否双峰

三者互补。只看箱线会漏掉双峰，只看密度会漏掉离群点，小样本下只看散点又
读不出形状，故三者并置。

小提琴采用半幅，即密度曲线只向一侧鼓出，横向占用减半，便于嵌入其他图的
角落作为辅助面板。取 N_GROUPS 为一、STYLE_MODE 取 raincloud 时，本模板
可直接用作内嵌辅图，参见 D6.14。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D1.6_雨云图.svg"
PREVIEW_NAME = "D1.6_雨云图.png"

SEED = 42
N_GROUPS = 3              # 组数。取 1 时为单组，可作为内嵌辅图使用
N_PER_GROUP = 120         # 每组样本量

# 形态，取 raincloud、box 或 violin
#   raincloud 箱线、散点、半小提琴三者齐全，为默认形态
#   box       仅箱线与散点，适合版面很窄的场合
#   violin    仅半小提琴与散点，适合强调分布形态的场合
STYLE_MODE = "raincloud"

SHOW_MEDIAN = True        # 是否在箱线旁标注中位数数值
SHOW_MEAN = False         # 是否以短横线标出均值
BANDWIDTH = None          # 核密度带宽。None 时按 Silverman 规则自动确定
KDE_POINTS = 160          # 密度曲线的采样点数，越大越平滑

# 组名占位，替换为实际研究的组名即可
GROUP_NAMES = ["组别甲", "组别乙", "组别丙"]

LABEL_Y = "数值"

FIG_WIDTH = 6.89          # 通栏（多组）
FIG_HEIGHT = 3.60


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0

# 组间配色，低饱和撞色，数量不超过五类
C_GROUP = ["#b5443c", "#3f9d95", "#1e6b66", "#2e4d75", "#dda478"]
C_BOX_FILL = "#e8e8e8"
C_EDGE = "#3d3d3d"
C_GRID = "#e2e2e2"

# 三类元素的横向位置，以组中心为零点，单位为组间距
BOX_DX = 0.20             # 箱线中心相对组中心的偏移
BOX_W = 0.15              # 箱线高度
PT_DX = 0.50              # 散点中心相对组中心的偏移
PT_JITTER = 0.085         # 散点抖动半宽
VIO_DX = 0.70             # 小提琴平边相对组中心的偏移，密度向右侧鼓出
VIO_W = 0.26              # 小提琴最大鼓出宽度

MS_POINT = 6
ALPHA_POINT = 0.55
ALPHA_VIO = 0.55
LW_BOX = 0.9
LW_VIO = 0.8
LW_MEDIAN = 1.4
LW_AXIS = 0.8
plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_groups=N_GROUPS, n_per=N_PER_GROUP):
    """生成模拟的分组数据。

    各组采用不同分布形态，使三种读数各自的用处都能显现：
    第一组近正态，箱线与密度结论一致；第二组右偏并带若干离群点，
    只看箱线会低估其右尾；第三组双峰，只报中位数会完全掩盖其结构。

    返回各组数值的列表。
    """
    rng = np.random.default_rng(seed)

    a = rng.normal(0.0, 1.0, n_per)
    b = rng.lognormal(0.0, 0.62, n_per) + rng.normal(0.0, 0.25, n_per)
    c1 = rng.normal(-0.85, 0.42, n_per // 2)
    c2 = rng.normal(0.95, 0.38, n_per - n_per // 2)
    c = np.concatenate([c1, c2])

    pool = [a, b, c]
    return [pool[i % len(pool)] for i in range(n_groups)]


def kde_curve(values, grid, bandwidth=None):
    """高斯核密度估计。

    带宽按 Silverman 规则自动确定：取样本量与样本标准差的函数，样本量越大
    带宽越窄。手工实现而不依赖外部统计库，使本模板可独立运行。

    参数:
        values     样本
        grid       求值网格
        bandwidth  核带宽。None 时自动确定

    返回与 grid 等长的密度数组。
    """
    v = np.asarray(values, dtype=float)
    n = v.size
    if n < 2:
        return np.zeros_like(grid, dtype=float)

    sd = float(np.std(v, ddof=1))
    # 四分位距对离群点稳健，仅在它不为零时参与，避免偏态数据带宽被高估
    q1, q3 = np.percentile(v, [25.0, 75.0])
    iqr = float(q3 - q1)
    scale = min(sd, iqr / 1.349) if iqr > 0.0 else sd
    if scale <= 0.0:
        scale = max(abs(float(np.mean(v))) * 0.1, 1e-6)

    if bandwidth is None:
        bw = 0.9 * scale * n ** (-0.2)
    else:
        bw = float(bandwidth)
    bw = max(bw, 1e-9)

    d = (grid[:, None] - v[None, :]) / bw
    dens = np.exp(-0.5 * d ** 2).sum(axis=1)
    dens /= (n * bw * np.sqrt(2.0 * np.pi))
    return dens


def style_axis(ax, n_groups):
    """统一坐标轴外观。"""
    ax.grid(True, axis="y", color=C_GRID, linewidth=0.6, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    centers = np.arange(n_groups, dtype=float)
    ax.set_xticks(centers)
    ax.set_xticklabels(GROUP_NAMES[:n_groups], fontsize=FS_TICK)
    ax.tick_params(axis="x", length=0.0)
    ax.tick_params(axis="y", labelsize=FS_TICK, length=3.0, width=0.7)


def draw_raincloud(ax, groups, mode=None):
    """按选中形态绘制雨云图。

    每组占一个组间距的横向范围。组内的三类元素自左向右排列：
    箱线、散点、半小提琴，与原图的读序一致。

    参数:
        ax     坐标轴
        groups 各组数值的列表
        mode   形态，raincloud、box 或 violin。None 时取模块参数 STYLE_MODE。
               不把 STYLE_MODE 直接写作默认值，否则默认值在函数定义时即绑定，
               后续修改模块参数不再生效

    返回:
        坐标轴
    """
    if mode is None:
        mode = STYLE_MODE

    rng = np.random.default_rng(SEED + 1)
    n_groups = len(groups)

    draw_box = mode in ("raincloud", "box")
    draw_vio = mode in ("raincloud", "violin")

    for j, v in enumerate(groups):
        v = np.asarray(v, dtype=float)
        color = C_GROUP[j % len(C_GROUP)]
        base = float(j)

        # ---- 小提琴：半幅，自平边向右侧鼓出 ----
        if draw_vio:
            lo, hi = float(v.min()), float(v.max())
            pad = (hi - lo) * 0.12 if hi > lo else 0.5
            grid = np.linspace(lo - pad, hi + pad, KDE_POINTS)
            dens = kde_curve(v, grid, BANDWIDTH)
            peak = float(dens.max())
            if peak > 0.0:
                width = VIO_W * dens / peak
            else:
                width = np.zeros_like(dens)

            x_base = base + VIO_DX
            ax.fill_betweenx(grid, x_base, x_base + width,
                             facecolor=color, alpha=ALPHA_VIO,
                             edgecolor=color, linewidth=LW_VIO, zorder=2)

        # ---- 箱线：竖向，数值在纵轴，箱体占一个横向位 ----
        # 本图数值在纵轴，故箱线必须竖向。若误用横向，箱体将躺在床上，
        # 横向延伸至相邻组的位置
        if draw_box:
            ax.boxplot([v], positions=[base + BOX_DX], widths=BOX_W,
                       patch_artist=True, showfliers=False,
                       boxprops=dict(facecolor=C_BOX_FILL,
                                     edgecolor=C_EDGE,
                                     linewidth=LW_BOX),
                       whiskerprops=dict(color=C_EDGE,
                                         linewidth=LW_BOX),
                       capprops=dict(color=C_EDGE, linewidth=LW_BOX),
                       medianprops=dict(color=color,
                                        linewidth=LW_MEDIAN),
                       zorder=3)

            med = float(np.median(v))
            if SHOW_MEDIAN:
                ax.text(base + BOX_DX + BOX_W * 0.5 + 0.020, med,
                        "%.2f" % med, fontsize=FS_ANNO, color=C_EDGE,
                        ha="left", va="center", zorder=6)
            if SHOW_MEAN:
                mu = float(np.mean(v))
                half = BOX_W * 0.42
                ax.plot([base + BOX_DX - half, base + BOX_DX + half],
                        [mu, mu], color=C_EDGE, linewidth=LW_MEDIAN,
                        linestyle=":", zorder=5)

        # ---- 散点：竖直抖动，抖动幅度按组内样本量适度收缩 ----
        jit = PT_JITTER * min(1.0, np.sqrt(N_PER_GROUP / max(v.size, 1)))
        ax.scatter(base + PT_DX + rng.uniform(-jit, jit, v.size), v,
                   s=MS_POINT, color=color, alpha=ALPHA_POINT,
                   linewidths=0.0, zorder=4)

    x_lo = 0.06
    x_hi = (n_groups - 1) + VIO_DX + VIO_W + 0.06
    if not draw_vio:
        x_hi = (n_groups - 1) + PT_DX + PT_JITTER + 0.06
    ax.set_xlim(x_lo, x_hi)

    style_axis(ax, n_groups)
    ax.set_ylabel(LABEL_Y, fontsize=FS_AXIS)

    return ax


def plot_raincloud(groups, mode=None):
    """绘制单组或多组雨云图。

    mode 为 None 时取模块参数 STYLE_MODE。
    """
    if mode is None:
        mode = STYLE_MODE

    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    # 各组共用纵轴范围，使组间可比。取分位而非极值，避免个别离群点
    # 把其余组压成一线
    allv = np.concatenate([np.asarray(g, dtype=float) for g in groups])
    lo = float(np.percentile(allv, 1.0))
    hi = float(np.percentile(allv, 99.0))
    pad = (hi - lo) * 0.08
    ax.set_ylim(lo - pad, hi + pad)

    draw_raincloud(ax, groups, mode)

    # 图例说明三类元素的含义。单组时元素已由坐标轴标题说明，可省略
    if len(groups) > 1:
        handles = [Line2D([], [], marker="o", linestyle="none",
                          markersize=5.0, markerfacecolor="#7a7a7a",
                          markeredgecolor="none", alpha=ALPHA_POINT,
                          label="原始观测")]
        if mode in ("raincloud", "box"):
            handles.insert(0, Patch(facecolor=C_BOX_FILL, edgecolor=C_EDGE,
                                    linewidth=LW_BOX, label="分位结构"))
        if mode in ("raincloud", "violin"):
            handles.append(Patch(facecolor="#9a9a9a", edgecolor="#9a9a9a",
                                 alpha=ALPHA_VIO, label="密度形态"))
        ax.legend(handles=handles, loc="upper right", fontsize=FS_ANNO,
                  frameon=False, handlelength=1.2, handletextpad=0.45,
                  borderpad=0.3, labelspacing=0.35, borderaxespad=0.6)

    fig.tight_layout(pad=0.8)
    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    groups = make_data()
    fig = plot_raincloud(groups)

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
