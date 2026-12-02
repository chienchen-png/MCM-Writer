# -*- coding: utf-8 -*-
"""
图5-3 理论分组下的个体效应分布。

本图对应第五章5.4.1，按产权性质、行业碳强度、市场阶段和区域绿色政策四个维度
展示个体效应分布。箱体、散点和半小提琴分别呈现四分位结构、个体观测和密度形态。

脚本仅输出四张独立SVG，不拼接、不在图内加入面板编号：

    图5-3_a_产权性质.svg
    图5-3_b_行业碳强度.svg
    图5-3_c_市场阶段.svg
    图5-3_d_区域绿色政策.svg
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from scipy.stats import gaussian_kde


# ============================================================================
# 参数区
# ============================================================================

SCRIPT_DIR = Path(__file__).resolve().parent


def find_project_root(start):
    for candidate in (start, *start.parents):
        if (candidate / "2_数据分析").is_dir():
            return candidate
    raise FileNotFoundError(f"自 {start} 上溯未找到包含2_数据分析的选题根目录")


PROJECT_ROOT = find_project_root(SCRIPT_DIR)
TABLE_DIR = PROJECT_ROOT / "2_数据分析" / "分析结果" / "tables"
TAU_CSV = TABLE_DIR / "tau_i.csv"

# 数据读取工具在项目的 tools 目录下。用 SCRIPT_DIR 逐级上溯而不用
# Path(__file__).resolve().parents[n]——后者把文件名也算作一级，同一下标会错一层
sys.path.insert(0, str(PROJECT_ROOT / "2_数据分析" / "tools"))

OUT = {
    "a": SCRIPT_DIR / "图5-3_a_产权性质.svg",
    "b": SCRIPT_DIR / "图5-3_b_行业碳强度.svg",
    "c": SCRIPT_DIR / "图5-3_c_市场阶段.svg",
    "d": SCRIPT_DIR / "图5-3_d_区域绿色政策.svg",
}

# 保留纵轴标题的面板。四幅按 2×2 组图后，左列在外侧、右列在中间，纵轴标题
# 「个体处理效应（百分点）」为全组共享的量纲说明，按组图规范只保留一份，
# 置于外侧的左列；右列若也写上，同一句话会在图中出现两次
Y_LABEL_PANELS = ("a", "c")

# 样本口径。掩码为「结果变量非缺失且处理变量非缺失」，与因果森林脚本一致
EXPECTED_N = 7620
EXPECTED_GREEN = 1887

# 四个维度与各自的组。组序与表5-6一致，先写的那组画在左侧。
# 第三项为表5-6载明的组内观测数，用于核对分组变量与个体效应的对齐
PANELS = (
    ("a", "R1_SOE", "产权性质", (("国有", "国企", 1.0, 2728), ("非国有", "民企", 0.0, 560))),
    ("b", "R3_HighCarbon", "高碳行业", (("高碳", "高碳", 1, 651), ("低碳", "低碳", 0, 6969))),
    ("c", "R4_Early", "市场阶段", (("2015至2019年", "早期(2016-19)", 1, 1163), ("2020至2025年", "后期(2020-25)", 0, 6457))),
    ("d", "R5_GreenPolicy", "省份政策", (("有政策", "有政策", 1.0, 696), ("无政策", "无政策", 0.0, 2069))),
)


# 纵向范围与刻度。四幅共用。上界比数据最高值（0.2110）略高，下界比最低值
# （−1.1763）低出一点，使极值点不贴边框
YLIM = (-1.25, 0.28)
Y_TICKS = (-1.2, -0.8, -0.4, 0.0)
Y_LABEL = r"$\widehat{\tau}(X_i)$（百分点）"

# 组内各元素的横向位置与尺寸，以组中心为零点，单位为组间距。三类元素
# 收拢成一个紧凑单元，使横轴标签对应整组分布，而非某个局部元素。
BOX_DX = -0.200
BOX_W = 0.155
PT_DX = 0.015
PT_JITTER = 0.055
VIO_DX = 0.120
VIO_W = 0.175
CAP_W = 0.055

# 组内容的横向跨度，由各元素的位置推出，供定轴范围使用
SPAN_LO = BOX_DX - BOX_W / 2.0
SPAN_HI = VIO_DX + VIO_W

KDE_POINTS = 400

# 全样本均值，用于图注与参考线。由脚本从数据算出，此处仅作文档记录
MEAN_ALL = -0.3158


# ============================================================================
# 样式区
# ============================================================================

FONT_CN = "SimSun"
FONT_EN = "Times New Roman"

FS_AXIS = 8.0           # 轴标题
FS_TICK = 8.0           # 刻度标签
FS_ROW = 8.0            # 行标签
FS_ANNO = 7.0           # 图内标注
FS_FORMULA_AXIS = 9.2   # 数学符号字面较小，单独放大以匹配中文轴标题

# 配色沿用第五章数据图的统一色阶，不另取色：
#
#   五种主色按 深蓝→蓝→米白→珊瑚→酒红 连成发散色阶，米白在中点，
#   冷端与暖端对立，便于和后续机器学习异质性图保持统一。
#
#   中性色也一并搬来：全图文字与轴线用石墨灰，网格用浅灰，零参考线用中灰。
C_WINE = "#74152D"
C_CORAL = "#C56F5D"
C_PAPER = "#EEEAE2"
C_BLUE = "#537A91"
C_BLUE_DARK = "#234E68"
C_GRAPHITE = "#333333"
C_GRID = "#D9D9D9"
C_ZERO = "#919191"

CMAP = LinearSegmentedColormap.from_list(
    "deep_collision",
    [C_BLUE_DARK, C_BLUE, C_PAPER, C_CORAL, C_WINE],
)

# 两组的颜色在色阶上对称取样，不另定色值，以保证全章图形同源。
# 取样点取 0.12 与 0.88 而不取 0.25 与 0.75：后者算出的蓝是 #547A91，
# 与全文固定指代偏好渠道的 #537A91 几乎同色，两组色会被读成渠道；
# 内移至 0.12 与 0.88 后蓝侧为 #3A637B，与渠道蓝的色距拉开到可辨的程度。
# 取色偏深另有一个好处：本图幅面小，淡色在缩小印刷后容易泛白，深色更站得住
GROUP_LEVELS = (0.12, 0.88)
C_GROUP = tuple(CMAP(level) for level in GROUP_LEVELS)

# 中性色沿用同一组米白、石墨灰和浅灰。
C_BOX_FILL = C_PAPER
C_BOX_EDGE = C_GRAPHITE
C_AXIS = C_GRAPHITE

MS_POINT = 1.8
ALPHA_POINT = 0.12
ALPHA_VIO = 0.55

LW_BOX = 0.90
LW_MED = 1.40
LW_WHISK = 0.80
LW_VIO = 0.70
LW_ZERO = 0.70
LW_AXIS = 0.75

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS

# 图幅。7.00 × 4.60 厘米，四幅按 2×2 组图后通栏 14.64 厘米，恰为正文有效宽度
FIG_W = 7.00 / 2.54
FIG_H = 4.60 / 2.54

# 画布四周留白。左侧容纵轴标题与四位刻度标签，下方只用容两行（组名与观测数）
MARGIN = dict(left=0.195, right=0.975, bottom=0.245, top=0.970)


# ============================================================================
# 数据区
# ============================================================================

def read_effects():
    """读取个体效应与分组变量，按因果森林脚本的掩码对齐。

    因果森林脚本在筛过的 DataFrame 上估计，保存的 tau_i 只有序号没有债券号，
    故此处必须复现同一道掩码。掩码规则取自该脚本：Y1_Spread 非缺失且 D1 非缺失。
    """
    if not TAU_CSV.exists():
        raise FileNotFoundError(f"找不到个体效应文件：{TAU_CSV}")

    from load_data import load_base

    tau = pd.read_csv(TAU_CSV)["tau_i"].to_numpy(dtype=float)
    frame = load_base()
    y = pd.to_numeric(frame["Y1_Spread"], errors="coerce")
    treat = pd.to_numeric(frame["D1"], errors="coerce")
    mask = y.notna() & treat.notna()
    if int(mask.sum()) != len(tau):
        raise ValueError(
            f"掩码行数为{int(mask.sum())}，个体效应为{len(tau)}个，两者不符，"
            f"分组变量与个体效应无法对齐"
        )
    if int(treat[mask].sum()) != EXPECTED_GREEN:
        raise ValueError(f"绿色债券数为{int(treat[mask].sum())}，与口径{EXPECTED_GREEN}不符")
    return tau, frame.loc[mask].reset_index(drop=True)


def collect(tau, frame):
    """按四个维度切分个体效应，并核对每组观测数与表5-6一致。"""
    panels = []
    for key, var, dim_name, groups in PANELS:
        rows = []
        for name, dml_group, value, expect_n in groups:
            series = pd.to_numeric(frame[var], errors="coerce")
            picked = tau[(series == value).to_numpy()]
            if picked.size != expect_n:
                raise ValueError(
                    f"{var}的{name}组有{picked.size}只，表5-6载明{expect_n}只，"
                    f"分组变量与个体效应对齐有误"
                )
            rows.append((name, picked))
        panels.append((key, var, rows))
    return panels


# ============================================================================
# 绘图区
# ============================================================================

def density_curve(values, y_grid):
    """半幅密度的鼓出宽度，在峰值处归一化到 VIO_W。

    核密度取 scott 带宽，与图5-1面板a 同一算法。归一化到峰值而非面积，是为了
    让各组的鼓出幅度可比：若按面积归一，样本量大的组会因为分布展宽而变矮，读
    者会把样本量差异当成形态差异。
    """
    dens = gaussian_kde(values, bw_method="scott")(y_grid)
    peak = float(dens.max())
    return VIO_W * dens / peak if peak > 0.0 else np.zeros_like(dens)


def draw_group(ax, values, center, color, rng):
    """在组中心 center 处画一组雨云：箱线、散点、半小提琴自左向右并排。"""
    v = np.asarray(values, dtype=float)

    # ---- 散点。大样本下点会叠成带，带的深浅即密度，故不抽样、不聚合 ----
    x_pt = center + PT_DX + rng.uniform(-PT_JITTER, PT_JITTER, v.size)
    ax.scatter(x_pt, v, s=MS_POINT, color=color, alpha=ALPHA_POINT,
               linewidths=0.0, zorder=3)

    # ---- 半小提琴。数值在纵轴，故密度沿横向鼓出 ----
    y_grid = np.linspace(v.min(), v.max(), KDE_POINTS)
    width = density_curve(v, y_grid)
    x_base = center + VIO_DX
    ax.fill_betweenx(y_grid, x_base, x_base + width, facecolor=color,
                     alpha=ALPHA_VIO, edgecolor=color, linewidth=LW_VIO, zorder=2)

    # ---- 箱线。showfliers 关掉：离群点已由散点带逐点画出，再画一遍是重复 ----
    q1, med, q3 = np.percentile(v, [25.0, 50.0, 75.0])
    iqr = q3 - q1
    lo = max(float(v.min()), q1 - 1.5 * iqr)
    hi = min(float(v.max()), q3 + 1.5 * iqr)
    x_box = center + BOX_DX
    ax.add_patch(Rectangle((x_box - BOX_W / 2.0, q1), BOX_W, q3 - q1,
                           facecolor=C_BOX_FILL, edgecolor=C_BOX_EDGE,
                           linewidth=LW_BOX, zorder=4))
    ax.plot([x_box - BOX_W / 2.0, x_box + BOX_W / 2.0], [med, med],
            color=color, linewidth=LW_MED, zorder=6)
    ax.plot([x_box, x_box], [lo, q1], color=C_BOX_EDGE,
            linewidth=LW_WHISK, zorder=4)
    ax.plot([x_box, x_box], [q3, hi], color=C_BOX_EDGE,
            linewidth=LW_WHISK, zorder=4)
    for y_end in (lo, hi):
        ax.plot([x_box - CAP_W / 2.0, x_box + CAP_W / 2.0], [y_end, y_end],
                color=C_BOX_EDGE, linewidth=LW_WHISK, zorder=4)


def plot_panel(rows, show_ylabel):
    """画一幅图：该维度的两组各占一组间距，组内元素自左向右并排。

    show_ylabel 控制是否写纵轴标题。四幅的纵轴量纲相同，组图后只应保留一份，
    故右列两幅传 False。留白位置不随之变动，四幅的图幅与绘图区尺寸因而完全一致，
    组图时能严丝合缝地对接
    """
    n_groups = len(rows)
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), facecolor="white")
    rng = np.random.default_rng(5401)

    # 横向浅灰网格，使读者能顺着网格读出任一高度处的取值
    ax.grid(True, axis="y", color=C_GRID, linewidth=0.6, alpha=0.9, zorder=0)
    ax.set_axisbelow(True)

    # 零效应参考线。母版无此线，但本图的研究问题是「效应是否普遍为负」，
    # 没有零线就读不出「各组是否整体落在零的同一侧」，故此线不可省
    ax.axhline(0.0, color=C_ZERO, linewidth=LW_ZERO,
               linestyle=(0, (2.2, 2.2)), zorder=1)

    for j, (name, values) in enumerate(rows):
        draw_group(ax, values, float(j), C_GROUP[j % len(C_GROUP)], rng)

    ax.set_ylim(*YLIM)
    ax.set_yticks(Y_TICKS)
    # 轴范围按组内容的跨度对称外扩，刻度落在组中心即内容的视觉中心
    ax.set_xlim(SPAN_LO - 0.06, (n_groups - 1) + SPAN_HI + 0.06)
    ax.set_xticks(np.arange(n_groups, dtype=float))
    ax.set_xticklabels([name for name, _ in rows], fontsize=FS_TICK,
                       fontfamily=FONT_CN)
    ax.tick_params(axis="x", length=0.0, width=0.0, pad=3.5)
    # 横轴为组名，不是连续量，故刻度线一律不画。仅设 length 为 0 时，刻度线
    # 仍以默认线宽挂在轴上，需另行关掉 ticks_position
    ax.xaxis.set_ticks_position("none")
    ax.tick_params(axis="y", labelsize=FS_TICK, length=2.4, width=0.6,
                   colors=C_AXIS)
    for label in ax.get_yticklabels():
        label.set_fontfamily(FONT_EN)

    # 组内观测数。数字用 Times New Roman，故不并入上一行的中文标签，另起一行写
    for j, (_, values) in enumerate(rows):
        ax.text(float(j), -0.145, f"N={values.size:,}",
                transform=ax.get_xaxis_transform(), ha="center", va="top",
                fontsize=FS_ANNO, fontfamily=FONT_EN, color=C_AXIS)

    if show_ylabel:
        ax.set_ylabel(Y_LABEL, fontsize=FS_FORMULA_AXIS, fontfamily=FONT_CN,
                      color=C_AXIS, labelpad=2.0)

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(C_AXIS)
        ax.spines[side].set_linewidth(LW_AXIS)

    fig.subplots_adjust(**MARGIN)
    return fig


def save(fig, path):
    fig.savefig(path, format="svg", facecolor="white")
    plt.close(fig)
    print("[OK] " + path.name)


# ============================================================================
# 主程序区
# ============================================================================

def main():
    tau, frame = read_effects()
    panels = collect(tau, frame)

    print(f"[口径] 个体效应 {len(tau)} 只，其中绿色债券 {EXPECTED_GREEN} 只")
    print(f"[参考] 全样本均值 {tau.mean():.4f}，中位数 {np.median(tau):.4f}，"
          f"负值占比 {(tau < 0).mean() * 100:.2f}%")
    print("[口径] 图中仅展示个体效应分布，正式DML均值和组间差异见表5-6")

    for key, var, rows in panels:
        print(f"[分组] {OUT[key].stem}")
        for name, values in rows:
            print(f"         {name:<12} n={values.size:>5}  "
                  f"均值 {values.mean():>8.4f}  中位 {np.median(values):>8.4f}  "
                  f"负值 {(values < 0).mean() * 100:>6.2f}%  "
                  f"范围 [{values.min():>8.4f}, {values.max():>8.4f}]")
        save(plot_panel(rows, key in Y_LABEL_PANELS), OUT[key])

    print(f"[图幅] 每幅 {FIG_W * 2.54:.2f} x {FIG_H * 2.54:.2f} 厘米，"
          f"四幅按2×2组图后通栏 {FIG_W * 2.54 * 2 + 0.64:.2f} 厘米")
    print(f"[纵轴] 四幅共用 {YLIM[0]} 至 {YLIM[1]}，刻度 {list(Y_TICKS)}")
    print(f"[字号] 轴标题 {FS_AXIS:g} 磅，刻度 {FS_TICK:g} 磅，行标签 {FS_ROW:g} 磅，"
          f"标注 {FS_ANNO:g} 磅；中文宋体，西文 Times New Roman")
    print(f"[配色] 组色取统一色阶的 {GROUP_LEVELS[0]:.2f} 与 "
          f"{GROUP_LEVELS[1]:.2f} 处，"
          f"中性色用其米白 {C_PAPER} 与石墨灰 {C_GRAPHITE}")
    print("[图例] 图内不画图例，也不另出图例；三元素由栏内图形本身表达")
    print(f"[标题] 纵轴标题仅在 {'、'.join(Y_LABEL_PANELS)} 两幅保留，"
          f"右列两幅不写；四幅图幅与绘图区尺寸仍完全一致")
    print("[标注] 图中不写中位数数值；下方只留组名与观测数两行")
    print("[版式] 纵向雨云，组在横轴、组内元素自左向右并排，同 D1.6 母版；"
          "独立出图，不拼接、不加面板编号")


if __name__ == "__main__":
    main()
