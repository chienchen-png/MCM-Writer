# -*- coding: utf-8 -*-
"""
D3.4 相关系数图（带显著性标记）

两组变量两两求相关，按行列排成矩阵，每格用一个几何图形表示相关系数，
并标注显著性。用于一次扫查两组变量之间的关联结构。

格内图形的通道分配是本图的关键：

    椭圆的长轴朝向   相关系数的符号（正相关自左下至右上，负相关反向）
    椭圆的长半轴     相关系数的绝对值
    填充的色相       显著性水平
    星号             显著性水平（冗余标注）

朝向给符号这一条最要紧。符号本可由色相区分，但色相在黑白印刷与色觉障碍下
会失效，朝向不依赖颜色，故符号多了一条独立通道。色相留给显著性之后，三个
通道各管一项，既没有一项被编码两次，也没有一项占用两个通道。

若读者更习惯「色相表示相关系数」的通行画法，把 COLOR_BY 改为 r 即可。此时
色相改表相关系数，显著性只由星号承担，椭圆的大小与朝向成为相关系数的冗余
编码——冗余并非浪费，而是换来印刷条件下的稳健。

显著性用星号标注，星号的颜色按所在格子的底色逐格选取，不固定用黑色。
深色格上的黑星不可见，而深色格恰是相关最强的格，正是读者最需要看清的。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import Normalize, to_rgb
from matplotlib.cm import ScalarMappable
from scipy.special import betainc

# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D3.4_相关系数图.svg"
PREVIEW_NAME = "D3.4_相关系数图.png"

SEED = 42
N_OBS = 200               # 样本量

# 数值接口。置 None 时生成模拟观测，以便模板独立运行。
# 格式：{"组A": {"变量名": 一维数组, ...}, "组B": {"变量名": 一维数组, ...}}
# 组A 为列、组B 为行。两个字典的变量名一致时即为自身相关矩阵
DATA = None

# 格内图形。可选取 ellipse（椭圆）、square（方块）、circle（圆）、pie（扇形）
# 默认椭圆：四者之中唯有它能把符号交给朝向这个颜色之外的通道
CELL_SHAPE = "ellipse"

# 色相表示什么。p 表示显著性，r 表示相关系数。
# 取 p 时三个通道各管一项，全无重复；取 r 则与通行的画法一致
COLOR_BY = "p"

# 椭圆的半长轴占格宽的比例，对应相关系数绝对值取一的情形。取零到该值之间的
# 比例。不必取到半格：长轴倾斜四十五度时，外框比长轴本身要宽一些
SEMI_MAJOR_MAX = 0.62
SEMI_MAJOR_MIN = 0.055    # 半长轴下限，避免相关系数接近零时图形消失

# 椭圆短半轴与长半轴之比。比值小则图形扁平，符号的朝向更醒目
AXIS_RATIO = 0.38

# 椭圆长轴的倾角。格内正相关斜向右上、负相关斜向右下。本图的纵轴是反向的
# （首行在上），数据坐标下的角度与屏幕所见相反，故正相关取负角度
ELLIPSE_ANGLE_POS = -45.0
ELLIPSE_ANGLE_NEG = 45.0

# 显著性分档，取双尾 p 值的上界
P_BINS = (0.01, 0.05, 0.10)

# 标注显著性。星号的字号取相邻数字字号的一点二至一点四倍：星号笔画极细，
# 同字号下的可辨识度低于汉字与数字，缩小或印刷时容易消失
SHOW_STARS = True
FS_STAR_BOOST = 1.30

# 不显著者在格内画叉，与星号互补。两者互斥：相关系数大于等于该值时画叉，
# 此时不再画星号，故不可能同时出现。置 None 则不画
NS_CROSS_LEVEL = None
C_CROSS = "#9a9a9a"

# 是否在格内写出相关系数的数值。数值与图形编码同一变量，属重复编码，
# 故默认关闭；需要读者逐个读数时再开启
SHOW_VALUES = False

LABEL_CBAR = "相关系数"

# 版式几何。格子取正方形：椭圆的长轴朝向只有在正方形格内才是四十五度，
# 格子变形会让读者对朝向的判断出现偏差。整图宽度随列数而定
TARGET_CELL = 0.78        # 每格的目标边长，单位为英寸
FIG_WIDTH_MIN = 3.20
FIG_WIDTH_MAX = 7.20
MARGIN_TOP = 0.10
MARGIN_BOTTOM = 0.10
LABEL_ROW_IN = 0.46       # 左侧行名的占位
LABEL_COL_IN = 0.30       # 顶部列名的占位
CBAR_GAP_IN = 0.10
CBAR_W_IN = 0.20
CBAR_TICK_IN = 0.42       # 色条右侧的刻度文字与轴标题的占位
LEGEND_IN = 0.30          # 底部的分档图例占位

# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_TICK = 7.0
FS_AXIS = 8.0
FS_STAR = 7.0             # 星号的基础字号，实际按 FS_STAR_BOOST 放大
FS_VALUE = 5.6
FS_LEGEND = 6.5

C_CELL_BG = "#fcfcfc"     # 格底。近白，只用于划出格子，不参与编码
C_CELL_EDGE = "#eeeeee"
C_TEXT = "#1f1f1f"
C_TEXT_LIGHT = "#ffffff"
C_SHAPE_EDGE = "#9a9a9a"  # 图形描边。取中灰，浅色与深色的填充下都可辨认
LW_SHAPE_EDGE = 0.35
C_AXIS = "#4a4a4a"
LW_AXIS = 0.8

# 相关系数的发散色带。零点居中，冷色为负、暖色为正
DIVERGING_CMAP = "RdBu_r"

# 按显著性着色时的四档配色，与 D3.5 一致，使同一批图放在一起时读法统一。
# 最浅的显著档不能取太浅：不显著用浅灰，若最浅的显著档也接近浅灰，读者就
# 分不出「弱显著」与「不显著」，而这两者的结论完全不同
CMAP_SIG = ["#08519c", "#3182bd", "#6baed6"]
C_NS = "#e2e2e2"

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_obs=N_OBS):
    """生成两组变量的演示观测。

    用三个潜在因子驱动全部变量，两组变量共享其中一个因子。于是两组之间的
    相关强度与符号取决于各自载荷之积，会自然形成成片的强弱结构，也会有
    载荷之积接近零的变量对，图上便同时出现显著与不显著的格子。

    若各组独立生成，相关系数会散乱无序，看不出结构，也体现不出本图型的用途。

    观测噪声的相对大小决定了相关系数的幅度：噪声大那么相关系数被压得偏低，
    格内图形全部挤在很小的尺寸上，图的用途也就显不出来。故噪声的标准差取
    得比因子载荷小一些，使相关系数能铺开到接近零点八。
    """
    rng = np.random.default_rng(seed)

    f1 = rng.normal(0.0, 1.0, n_obs)
    f2 = rng.normal(0.0, 1.0, n_obs)
    f3 = rng.normal(0.0, 1.0, n_obs)

    # 组A 的载荷：各列对两个因子的依赖强弱不一
    load_a = np.array([
        # f1     f2
        [0.90, 0.00],
        [0.78, 0.10],
        [0.62, 0.22],
        [0.18, 0.80],
        [0.00, 0.88],
        [0.30, -0.62],
    ])
    # 组B 的载荷：与组A 共享 f2，另有部分依赖 f1 与 f3。载荷之积接近零的
    # 变量对（如 B1 的 f1 载荷很小而 A4 的 f2 载荷很小）相关也接近零
    load_b = np.array([
        # f2     f1     f3
        [0.85, 0.20, 0.00],
        [0.58, 0.02, 0.30],
        [0.28, 0.05, 0.55],
        [0.06, 0.72, 0.00],
        [-0.50, 0.00, 0.62],
    ])

    name_a = ["指标A%d" % (k + 1) for k in range(load_a.shape[0])]
    name_b = ["指标B%d" % (k + 1) for k in range(load_b.shape[0])]

    ga, gb = {}, {}
    for k, nm in enumerate(name_a):
        v = load_a[k, 0] * f1 + load_a[k, 1] * f2 + rng.normal(0.0, 0.55, n_obs)
        ga[nm] = (v - v.mean()) / v.std(ddof=1)
    for k, nm in enumerate(name_b):
        v = (load_b[k, 0] * f2 + load_b[k, 1] * f1 + load_b[k, 2] * f3
             + rng.normal(0.0, 0.55, n_obs))
        gb[nm] = (v - v.mean()) / v.std(ddof=1)
    return ga, gb


def load_data():
    """取观测数据，返回列变量字典与行变量字典。"""
    if DATA is None:
        return make_data()
    return dict(DATA["组A"]), dict(DATA["组B"])


def pearson(x, y):
    """算 Pearson 相关系数与双尾 p 值。

    p 值用不完全贝塔函数直接算出，不经 t 分布的累积分布。对样本量 n 与
    相关系数 r，自由度 df 取 n 减二，双尾 p 等于不完全贝塔函数在
    df 除以 df 加 t 平方处的取值，其中 t 为相关系数对应的 t 统计量。
    """
    n = x.size
    xc = x - x.mean()
    yc = y - y.mean()
    denom = float(np.sqrt((xc ** 2).sum() * (yc ** 2).sum()))
    if denom <= 0.0:
        return 0.0, 1.0

    r = float(np.clip((xc * yc).sum() / denom, -1.0, 1.0))
    df = n - 2
    if df <= 0:
        return r, 1.0
    if abs(r) >= 1.0:
        return r, 0.0

    t2 = r * r * df / (1.0 - r * r)
    return r, float(betainc(df / 2.0, 0.5, df / (df + t2)))


def correlation_matrix(ga, gb):
    """算两组变量的交叉相关矩阵与 p 值矩阵。

    两个矩阵的行的次序取组B 的变量名顺序，列的次序取组A 的。
    """
    rows = list(gb.keys())
    cols = list(ga.keys())

    r = np.empty((len(rows), len(cols)))
    p = np.empty_like(r)
    for i, rn in enumerate(rows):
        y = np.asarray(gb[rn], dtype=float)
        for j, cn in enumerate(cols):
            r[i, j], p[i, j] = pearson(np.asarray(ga[cn], dtype=float), y)
    return r, p, rows, cols


def rel_luminance(color):
    """算 sRGB 颜色的相对亮度，用于对比度的计算。

    须先对每个通道做伽马校正再按感知权重加权。直接用通道值加权会在
    高饱和色上误判。
    """
    c = to_rgb(color) if isinstance(color, str) else color
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
           for v in c[:3]]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def text_color_for(face):
    """按底色选文字颜色，取对比度较高的一方。

    不用固定的亮度阈值：阈值随色带而异，在中等明度的底色上会选错。本图的
    底色横跨从近白到深蓝的整个范围，固定用一色必然有一端的文字不可读。
    """
    lum = rel_luminance(face)
    white = 1.05 / (lum + 0.05)
    black = (lum + 0.05) / 0.05
    return C_TEXT_LIGHT if white >= black else C_TEXT


def bin_index(p, bins=None):
    """p 值所属的分档序号，末档为不显著。"""
    bins = P_BINS if bins is None else bins
    for k, upper in enumerate(bins):
        if p < upper:
            return k
    return len(bins)


def bin_color(k, bins=None):
    """分档序号对应的填充色，不显著用浅灰。"""
    bins = P_BINS if bins is None else bins
    if k >= len(bins):
        return C_NS
    return CMAP_SIG[min(k, len(CMAP_SIG) - 1)]


def bin_label(k, bins=None):
    """分档序号对应的图例文字。"""
    bins = P_BINS if bins is None else bins
    if k >= len(bins):
        return "不显著"
    return "p < %.2f" % bins[k]


def star_for(p, bins=None):
    """按 p 值给出星号，不显著返回空串。"""
    bins = P_BINS if bins is None else bins
    k = bin_index(p, bins)
    return "*" * (len(bins) - k) if k < len(bins) else ""


def make_patch(shape, cx, cy, rval):
    """按相关系数造格内图形。

    中心坐标为 (cx, cy)，rval 为带符号的相关系数。四种图形都用同一个标度，
    故互换图形不必重设版式。填充色与描边由调用方设置。
    """
    mag = float(np.clip(abs(rval), 0.0, 1.0))

    if shape == "ellipse":
        half = max(SEMI_MAJOR_MAX * mag, SEMI_MAJOR_MIN)
        ang = ELLIPSE_ANGLE_POS if rval >= 0.0 else ELLIPSE_ANGLE_NEG
        return mpatches.Ellipse((cx, cy), width=2.0 * half,
                                height=2.0 * half * AXIS_RATIO, angle=ang)

    if shape == "square":
        half = 0.47 * mag
        return mpatches.Rectangle((cx - half, cy - half), 2.0 * half,
                                  2.0 * half)

    if shape == "circle":
        return mpatches.Circle((cx, cy),
                               radius=0.46 * max(mag, SEMI_MAJOR_MIN))

    # 扇形：填充的角度表示绝对值，填充的方向表示符号。正相关填右半侧，
    # 与椭圆斜向右上的朝向一致；两处读法不一致会让读者反复对照
    theta = 360.0 * mag
    if rval >= 0.0:
        return mpatches.Wedge((cx, cy), r=0.46, theta1=90.0 - theta,
                              theta2=90.0)
    return mpatches.Wedge((cx, cy), r=0.46, theta1=90.0,
                          theta2=90.0 + theta)


def draw_matrix(ax, r, p, fills, rows, cols, mask):
    """在坐标区上逐格绘制图形、星号与叉。"""
    n_row, n_col = r.shape

    for i in range(n_row):
        for j in range(n_col):
            # 格底只用于划出格子。近白且不参与编码，故不干扰颜色的判读
            ax.add_patch(mpatches.Rectangle(
                (j, i), 1.0, 1.0, facecolor=C_CELL_BG,
                edgecolor=C_CELL_EDGE, linewidth=0.5, zorder=0))

            if mask[i, j]:
                continue

            cx, cy = j + 0.5, i + 0.5
            face = fills[i, j]

            patch = make_patch(CELL_SHAPE, cx, cy, float(r[i, j]))
            patch.set_facecolor(face)
            patch.set_edgecolor(C_SHAPE_EDGE)
            patch.set_linewidth(LW_SHAPE_EDGE)
            patch.set_zorder(2)
            ax.add_patch(patch)

            pv = float(p[i, j])
            tc = text_color_for(face)

            if NS_CROSS_LEVEL is not None and pv >= NS_CROSS_LEVEL:
                # 画叉表示不显著。叉与星号互斥，故不会叠在一起
                d = 0.30
                for sx in (1.0, -1.0):
                    ax.plot([cx - d, cx + d], [cy - sx * d, cy + sx * d],
                            color=C_CROSS, lw=0.85, zorder=4,
                            solid_capstyle="round")
            elif SHOW_STARS:
                stars = star_for(pv)
                if stars:
                    ax.text(cx, cy, stars, fontsize=FS_STAR * FS_STAR_BOOST,
                            color=tc, ha="center", va="center", zorder=4)

            if SHOW_VALUES:
                ax.text(cx, cy - 0.28, "%+.2f" % r[i, j], fontsize=FS_VALUE,
                        color=tc, ha="center", va="center", zorder=4)

    ax.set_xlim(0.0, n_col)
    ax.set_ylim(n_row, 0.0)          # 反向，首行在上
    ax.set_aspect("equal")

    ax.set_xticks(np.arange(n_col) + 0.5)
    ax.set_xticklabels(cols, fontsize=FS_TICK)
    ax.xaxis.set_ticks_position("top")
    ax.set_yticks(np.arange(n_row) + 0.5)
    ax.set_yticklabels(rows, fontsize=FS_TICK)

    ax.tick_params(axis="both", length=0, pad=3.0)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)


def add_cbar(fig, rect, norm, cmap):
    """加连续色条，用于按相关系数着色。"""
    cax = fig.add_axes(rect)
    cbar = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax)
    cbar.ax.tick_params(labelsize=FS_TICK, length=2.2, width=0.6, pad=1.8)
    cbar.outline.set_linewidth(0.6)
    cbar.set_label(LABEL_CBAR, fontsize=FS_AXIS, labelpad=3.0)
    return cbar


def print_table(r, p, rows, cols):
    """在控制台打印相关系数与显著性的矩阵，供核对图上的取值。"""
    print("            " + "".join("%15s" % c for c in cols))
    for i, rn in enumerate(rows):
        cells = "".join("%15s" % ("%+.2f%s" % (r[i, j], star_for(p[i, j])))
                        for j in range(len(cols)))
        print("   %-8s " % rn + cells)
    thr = P_BINS[-1] if P_BINS else 0.05
    print("   单元 %d 个，其中 p 不小于 %.2f 者 %d 个，相关系数 %.2f 至 %.2f"
          % (r.size, thr, int(np.sum(p >= thr)), r.min(), r.max()))


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    ga, gb = load_data()
    r, p, rows, cols = correlation_matrix(ga, gb)
    n_row, n_col = r.shape

    # 掩码：行名与列名相同时即为自身相关，对角线的相关系数恒为一，无信息量
    mask = np.array([[rows[i] == cols[j] for j in range(n_col)]
                     for i in range(n_row)], dtype=bool)

    # ---- 填充色。按显著性着色时为四档离散，按相关系数着色时为连续发散 ----
    norm = None
    cmap = None
    amax = None
    if COLOR_BY == "r":
        amax = max(float(np.max(np.abs(r))), 0.1) * 1.02
        norm = Normalize(vmin=-amax, vmax=amax)
        cmap = plt.get_cmap(DIVERGING_CMAP)
        fills = np.array([[cmap(norm(r[i, j])) for j in range(n_col)]
                          for i in range(n_row)])
    else:
        fills = np.empty((n_row, n_col), dtype=object)
        for i in range(n_row):
            for j in range(n_col):
                fills[i, j] = bin_color(bin_index(float(p[i, j])))

    # ---- 版式：格子取正方形，整图宽度随列数而定 ----
    longest_row = max(len(s) for s in rows)
    label_row_in = max(LABEL_ROW_IN, 0.12 + FS_TICK * longest_row / 72.0)

    if COLOR_BY == "r":
        right_in = CBAR_GAP_IN + CBAR_W_IN + CBAR_TICK_IN
        bottom_in = MARGIN_BOTTOM
    else:
        # 分档着色时色条改为图幅底部的图例，右侧只需留一点余量
        right_in = 0.10
        bottom_in = LEGEND_IN

    fig_w = label_row_in + TARGET_CELL * n_col + right_in
    fig_w = float(np.clip(fig_w, FIG_WIDTH_MIN, FIG_WIDTH_MAX))
    cell = (fig_w - label_row_in - right_in) / n_col

    axes_w_in = cell * n_col
    axes_h_in = cell * n_row
    fig_h = MARGIN_TOP + LABEL_COL_IN + axes_h_in + bottom_in

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="white")
    ax = fig.add_axes([label_row_in / fig_w,
                       bottom_in / fig_h,
                       axes_w_in / fig_w,
                       axes_h_in / fig_h])

    draw_matrix(ax, r, p, fills, rows, cols, mask)

    if COLOR_BY == "r":
        add_cbar(fig, [(label_row_in + axes_w_in + CBAR_GAP_IN) / fig_w,
                       bottom_in / fig_h,
                       CBAR_W_IN / fig_w,
                       axes_h_in / fig_h], norm, cmap)
    else:
        handles = [mpatches.Patch(facecolor=bin_color(k),
                                  edgecolor=C_SHAPE_EDGE,
                                  linewidth=LW_SHAPE_EDGE)
                   for k in range(len(P_BINS) + 1)]
        labels = [bin_label(k) for k in range(len(P_BINS) + 1)]
        # 图例用整图坐标锚定在图幅底部，不随行数变化
        fig.legend(handles, labels, loc="lower center",
                   bbox_to_anchor=(0.5, 0.010), ncol=len(handles),
                   frameon=False, fontsize=FS_LEGEND, handlelength=0.95,
                   handleheight=0.95, columnspacing=1.05, handletextpad=0.38,
                   borderaxespad=0.0)

    fig.savefig(os.path.join(OUT_DIR, OUT_NAME), format="svg",
                bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, PREVIEW_NAME), format="png", dpi=600,
                bbox_inches="tight", facecolor="white")
    plt.close(fig)

    print("     样本量 %d，%d 行乘 %d 列，格内图形 %s，色相表 %s"
          % (N_OBS, n_row, n_col, CELL_SHAPE, COLOR_BY))
    if COLOR_BY == "r":
        print("     连续色条 %s，范围正负 %.2f" % (DIVERGING_CMAP, amax))
    else:
        print("     显著性分档 %s，星号按底色对比度择色"
              % "、".join("p<%.2f" % b for b in P_BINS))
    print_table(r, p, rows, cols)

    print("[OK] svg: " + OUT_NAME)
    print("[OK] png: " + PREVIEW_NAME)
    print("     dir: " + OUT_DIR)


if __name__ == "__main__":
    main()
