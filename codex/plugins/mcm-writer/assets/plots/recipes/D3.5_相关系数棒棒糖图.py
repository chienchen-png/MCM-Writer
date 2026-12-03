# -*- coding: utf-8 -*-
"""
D3.5 相关系数棒棒糖图

把一个参照变量与多个对手变量的相关系数逐条展示。横轴为相关系数，茎自零点
向正负两侧展开，方向即符号；点的颜色表示显著性水平，不显著者用浅灰后退；
图幅右侧另起一列打印精确 p 值。行序按相关系数的绝对值降序，强弱两端最醒目。

与热图类图型的分工：热图用于一次展示全部两两关系，适用于变量不多的场合；
本图用于一个变量对多个变量的比较，把行序排开后可携带精确统计量与置信区间，
适用于对手变量较多、需要给出精度的场合。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
from statistics import NormalDist

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch
from scipy.special import betainc

# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D3.5_相关系数棒棒糖图.svg"
PREVIEW_NAME = "D3.5_相关系数棒棒糖图.png"

SEED = 42
N_OBS = 180               # 样本量
N_OPPONENTS = 12          # 对手变量个数

# 数值接口。置 None 时按 N_OBS 生成模拟观测，以便模板独立运行。
# 外部使用时的格式：{"参照": 一维数组, "对手": {"变量名": 一维数组, ...}}
# 各变量的观测须一一对应，即同为第 t 期的取值
DATA = None

# 行序。可选取 abs_desc、value_desc 或 given
ROW_ORDER = "abs_desc"

# 点的面积。none 表示各点等大；magnitude 表示大小随相关系数绝对值变化。
# 默认 none：横轴的位置已同时给出强弱与方向，大小再表同一变量属重复编码，
# 白白占去一个本可留给其他变量的通道。magnitude 供复现参考图使用
POINT_SIZE_BY = "none"
SIZE_POINT = 34.0         # 等大时的点面积
SIZE_MIN = 18.0           # 随大小变化时的下限
SIZE_MAX = 96.0           # 随大小变化时的上限

# 显著性分档，取双尾 p 值的上界。分档而不连续着色：显著性本就是分档判断，
# 连续色带会让读者在档界附近反复比较深浅，而实际结论并不因此改变
P_BINS = (0.01, 0.05, 0.10)

SHOW_P = True             # 是否在图幅右侧打印精确 p 值列
SHOW_CI = True            # 是否画相关系数的置信区间
CI_LEVEL = 0.95

LABEL_X = "相关系数 r"
LABEL_P = "p 值"

# 版式几何。高度随行数增长，每行占固定高度，故行数多时图幅自动加高，
# 排入文档时按最终宽度等比缩放
FIG_WIDTH = 6.30
ROW_HEIGHT = 0.315        # 每行的纵向占位，单位为英寸
FIG_HEIGHT_MIN = 2.60
PAD_TOP = 1.05            # 顶部为列标题预留的行数
PAD_BOTTOM = 0.50         # 末行之下预留的半行
MARGIN_BOTTOM = 0.80      # 底部为刻度、轴标题与图例预留的高度
MARGIN_TOP = 0.14

# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_P = 7.0
FS_HEADER = 7.5
FS_LEGEND = 6.5

C_STEM = "#cccccc"        # 茎用浅灰，把颜色通道让给表示显著性的点
C_CI = "#4a4a4a"          # 置信区间的线，中性深灰，不与点的色相争
C_ZERO = "#333333"
C_GRID = "#e6e6e6"
C_ROW = "#f4f4f4"
C_AXIS = "#4a4a4a"
C_TEXT = "#1f1f1f"
C_PT_EDGE = "#3a3a3a"
C_NS = "#e2e2e2"          # 不显著。用浅灰使不显著的项后退，视线落在显著项上

# 显著性由强到弱的三档配色，逐级变浅。取蓝系而非红黄系，理由有两条：
# 一是低饱和，符合克制的要求；二是同色相渐变的深浅次序比跳色相容易读。
#
# 最浅一档不能取太浅。不显著用的是浅灰，若最浅的显著档也接近浅灰，
# 读者就分不出「弱显著」与「不显著」，而这两者的结论完全不同。
# 本组配色下最浅显著档与不显著灰的对比度约为一点九，能分开；
# 改动配色后，脚本会把这个对比度打印出来，低于约一点三即应加深色档
CMAP_SIG = ["#08519c", "#3182bd", "#6baed6"]

LW_STEM = 1.30
LW_CI = 0.85
LW_ZERO = 0.90
LW_AXIS = 0.80
CAP_HALF = 0.14           # 置信区间端帽的半高，单位为行

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_obs=N_OBS, n_opponents=N_OPPONENTS):
    """生成一对多的演示观测。

    直接生成参照变量与各对手变量的观测值，再由观测值算出相关系数与 p 值。
    这样做而不直接给定 r 与 p，是为了使图上的数值彼此一致：给定数值时容易
    出现 r 与 p 互相矛盾的情形，而由观测算出的结果不会。

    各对手变量与参照变量的目标相关强度沿一条自正到负的序列铺开，并打乱
    变量编号的次序。打乱是为了让输出顺序与排序结果不同，排序这一步在图上
    才看得出来。
    """
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0, 1.0, n_obs)
    targets = np.linspace(0.70, -0.42, n_opponents)
    order = rng.permutation(n_opponents)

    ymat = np.empty((n_obs, n_opponents))
    names = []
    for k in range(n_opponents):
        rho = float(targets[order[k]])
        z = rng.normal(0.0, 1.0, n_obs)
        ymat[:, k] = rho * x + np.sqrt(max(1.0 - rho * rho, 0.0)) * z
        names.append("变量%02d" % (k + 1))
    return x, ymat, names


def load_data():
    """取观测数据，返回参照序列、对手矩阵与对手名称。"""
    if DATA is None:
        return make_data()
    x = np.asarray(DATA["参照"], dtype=float)
    ys = DATA["对手"]
    names = list(ys.keys())
    return x, np.column_stack([np.asarray(ys[k], dtype=float) for k in names]), names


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


def fisher_ci(r, n, level=CI_LEVEL):
    """算相关系数的置信区间，用 Fisher z 变换。

    相关系数先经反双曲正切变换，变换后的量近似正态，标准误为根号下 n 减三
    的倒数。在变换后的尺度上取区间再变回相关系数尺度，故区间不对称。
    样本量小于四时近似不成立，返回 None。

    区间比星号更有用：星号只说是否显著，区间还给出精度，读者可自行复核。
    """
    if n < 4 or abs(r) >= 1.0:
        return None
    z = float(np.arctanh(r))
    se = 1.0 / np.sqrt(n - 3.0)
    zc = NormalDist().inv_cdf(0.5 + level / 2.0)
    return float(np.tanh(z - zc * se)), float(np.tanh(z + zc * se))


def order_rows(r, mode=None):
    """按指定方式给出行序，返回索引。

    默认按绝对值降序。不用按数值降序：数值降序会把强的负相关排到末尾，
    与真正最弱的项混在一起，正负两类都在时的读序就乱了。
    """
    mode = ROW_ORDER if mode is None else mode
    if mode == "abs_desc":
        return np.argsort(-np.abs(r), kind="stable")
    if mode == "value_desc":
        return np.argsort(-r, kind="stable")
    return np.arange(len(r))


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
    """按 p 值给出星号。

    星号只是冗余标注，精确值由图幅右侧的 p 值列承担，故本图的星号不追求
    唯一可读，读者不看星号也能得到完整的显著性信息。
    """
    bins = P_BINS if bins is None else bins
    k = bin_index(p, bins)
    return "*" * (len(bins) - k) if k < len(bins) else ""


def format_p(p):
    """p 值的显示文字。小于千分之一者只给上界，避免打印一串零。"""
    if p < 0.001:
        return "<0.001"
    return "%.3f" % p


def fmt_num(v):
    """刻度数值的显示文字，去掉多余的零。"""
    s = "%.2f" % v
    s = s.rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def rel_luminance(color):
    """算 sRGB 颜色的相对亮度，用于对比度的计算。

    须先对每个通道做伽马校正再按感知权重加权。直接用通道值加权会在
    高饱和色上误判。
    """
    c = to_rgb(color) if isinstance(color, str) else color
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
           for v in c[:3]]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(c1, c2):
    """算两色之间的对比度，取值自一至二十一。"""
    l1, l2 = rel_luminance(c1), rel_luminance(c2)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def text_width_pt(s, fs):
    """估算文字的显示宽度，单位为磅。

    中文与全角字符的宽度约等于字号，西文与数字约为字号的一半略多。版式
    需要据此预留左侧的行名宽度与右侧的 p 值列宽度，用字数代替宽度估算会
    在中文与西文混排时偏差很大。
    """
    w = 0.0
    for ch in s:
        w += fs if ord(ch) > 0x2E80 else fs * 0.56
    return w


def draw_ci(ax, y, ci):
    """画相关系数的置信区间，并加端帽。

    端帽不可省。只有一段横线时，读者无法判断线端是区间的界还是线本身画到
    那里为止；端帽用一小段垂直线使线端成为明确的符号。
    """
    for yi, iv in zip(y, ci):
        if iv is None:
            continue
        lo, hi = iv
        ax.plot([lo, hi], [yi, yi], color=C_CI, lw=LW_CI, zorder=3,
                solid_capstyle="butt")
        for e in (lo, hi):
            ax.plot([e, e], [yi - CAP_HALF, yi + CAP_HALF], color=C_CI,
                    lw=LW_CI, zorder=3, solid_capstyle="butt")


def plot_lollipop(r, p, ci, names):
    """绘制棒棒糖图，并组装 p 值列与图例。"""
    n = len(r)
    idx = order_rows(r, ROW_ORDER)
    r = r[idx]
    p = p[idx]
    names = [names[i] for i in idx]
    if ci is not None:
        ci = [ci[i] for i in idx]

    # p 值列的文字，星号并排在后。列外的文字落在纸面上而非色块上，
    # 故固定用深色，不适用压在色块上按对比度择色的规则
    p_texts = [format_p(v) + (" " + star_for(v) if star_for(v) else "")
               for v in p]

    # ---- 版式：先按内容算出左右所需的宽度与整图高度 ----
    left_in = 0.12 + text_width_pt(max(names, key=len), FS_TICK) / 72.0
    right_in = 0.10
    if SHOW_P:
        widest = max([LABEL_P] + p_texts, key=lambda s: text_width_pt(s, FS_P))
        right_in += text_width_pt(widest, FS_P) / 72.0 + 0.12

    units = (n - 0.5 + PAD_BOTTOM) + PAD_TOP
    axes_h_in = units * ROW_HEIGHT
    fig_h = max(FIG_HEIGHT_MIN, MARGIN_TOP + axes_h_in + MARGIN_BOTTOM)
    axes_w_in = FIG_WIDTH - left_in - right_in

    fig = plt.figure(figsize=(FIG_WIDTH, fig_h), facecolor="white")
    ax = fig.add_axes([left_in / FIG_WIDTH, MARGIN_BOTTOM / fig_h,
                       axes_w_in / FIG_WIDTH, axes_h_in / fig_h])

    y = np.arange(n, dtype=float)

    # ---- 坐标范围与参考线 ----
    lo = min(0.0, float(r.min())) - 0.09
    hi = max(0.0, float(r.max())) + 0.09
    ax.set_xlim(lo, hi)
    ax.set_ylim(n - 0.5 + PAD_BOTTOM, -PAD_TOP)   # 反向，首行在上

    for gx in (-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0):
        if lo < gx < hi:
            ax.axvline(gx, color=C_GRID, lw=0.7, zorder=0)
    if lo < 0.0 < hi:
        ax.axvline(0.0, color=C_ZERO, lw=LW_ZERO, zorder=1)

    # 行分隔线，便于把左端的行名与右端的 p 值对到同一行
    for yi in y:
        ax.axhline(yi, color=C_ROW, lw=0.6, zorder=0)

    # ---- 区间、茎、点 ----
    if ci is not None:
        draw_ci(ax, y, ci)

    ax.hlines(y, 0.0, r, color=C_STEM, lw=LW_STEM, zorder=2)

    if POINT_SIZE_BY == "magnitude":
        amax = max(float(np.max(np.abs(r))), 1e-9)
        sizes = SIZE_MIN + (SIZE_MAX - SIZE_MIN) * np.abs(r) / amax
    else:
        sizes = np.full(n, SIZE_POINT)

    for yi, ri, pi, si in zip(y, r, p, sizes):
        ax.scatter([ri], [yi], s=float(si), c=[bin_color(bin_index(pi))],
                   edgecolor=C_PT_EDGE, linewidth=0.45, zorder=4)

    # ---- 刻度与轴 ----
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=FS_TICK)
    ax.tick_params(axis="y", length=0, pad=4.0)

    xticks = [g for g in (-0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0)
              if lo <= g <= hi]
    ax.set_xticks(xticks)
    ax.set_xticklabels([fmt_num(t) for t in xticks], fontsize=FS_TICK)
    ax.tick_params(axis="x", length=2.6, width=0.7, color=C_AXIS, pad=2.6)
    ax.set_xlabel(LABEL_X, fontsize=FS_AXIS, labelpad=4.0)

    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(C_AXIS)
    ax.spines["bottom"].set_linewidth(LW_AXIS)

    # ---- 图幅右侧的 p 值列 ----
    if SHOW_P:
        # 纵坐标用数据坐标，横坐标用坐标区的相对坐标，逐行与棒棒糖对齐。
        # 用相对坐标而非数据坐标，列的位置才不会随相关系数的取值范围移动
        tr = ax.get_yaxis_transform()
        xf = 1.0 + 0.12 / axes_w_in
        for yi, t in zip(y, p_texts):
            ax.text(xf, yi, t, transform=tr, fontsize=FS_P, color=C_TEXT,
                    ha="left", va="center", clip_on=False)
        ax.text(xf, -PAD_TOP + 0.40, LABEL_P, transform=tr, fontsize=FS_HEADER,
                color=C_TEXT, fontweight="bold", ha="left", va="center",
                clip_on=False)

    # ---- 图例置于图幅底部，用整图坐标锚定，不随行数变化 ----
    handles, labels = [], []
    if ci is not None:
        # 区间借误差棒的图例符号。自造图形（如一线加两端帽）在缩小后
        # 会糊成十字，而误差棒的符号是读者已在其他图型上熟悉的约定
        hb = ax.errorbar([np.nan], [np.nan], xerr=[[0.1], [0.1]],
                         color=C_CI, lw=LW_CI, capsize=1.8, capthick=LW_CI)
        handles.append(hb)
        labels.append("%d%% 置信区间" % round(CI_LEVEL * 100))
    for k in range(len(P_BINS) + 1):
        handles.append(Patch(facecolor=bin_color(k), edgecolor=C_PT_EDGE,
                             linewidth=0.45))
        labels.append(bin_label(k))

    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.012),
               ncol=len(handles), frameon=False, fontsize=FS_LEGEND,
               handlelength=0.95, handleheight=0.95, columnspacing=1.05,
               handletextpad=0.38, borderaxespad=0.0)

    return fig


def print_table(r, p, ci, names):
    """在控制台打印相关系数表，供核对图上的数值。"""
    idx = order_rows(r, ROW_ORDER)
    print("   %-12s %9s %10s %-5s %s"
          % ("对手变量", "r", "p", "星号", "置信区间"))
    for i in idx:
        iv = "-" if ci is None or ci[i] is None else "[%+.3f, %+.3f]" % ci[i]
        print("   %-12s %+9.3f %10s %-5s %s"
              % (names[i], r[i], format_p(p[i]), star_for(p[i]), iv))


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    x, ymat, names = load_data()
    n_opp = ymat.shape[1]

    r = np.empty(n_opp)
    p = np.empty(n_opp)
    for k in range(n_opp):
        r[k], p[k] = pearson(x, ymat[:, k])

    ci = [fisher_ci(r[k], x.size, CI_LEVEL) for k in range(n_opp)] \
        if SHOW_CI else None

    fig = plot_lollipop(r, p, ci, names)

    out_path = os.path.join(OUT_DIR, OUT_NAME)
    fig.savefig(out_path, format="svg", bbox_inches="tight", facecolor="white")

    preview_path = os.path.join(OUT_DIR, PREVIEW_NAME)
    fig.savefig(preview_path, format="png", dpi=600,
                bbox_inches="tight", facecolor="white")
    plt.close(fig)

    print("     样本量 %d，对手变量 %d，行序 %s"
          % (x.size, n_opp, ROW_ORDER))
    print("     相关系数 %.3f 至 %.3f，绝对值最小 %.3f"
          % (r.min(), r.max(), np.abs(r).min()))
    print("     点大小 %s，%s，置信区间 %s"
          % (POINT_SIZE_BY,
             "含 p 值列" if SHOW_P else "不含 p 值列",
             "含" if ci is not None else "无"))

    # 配色自检：最浅的显著档必须与不显著的浅灰分得开，否则读者会把
    # 「弱显著」与「不显著」混为一谈，而这两者的结论完全不同
    if P_BINS:
        c_weak = CMAP_SIG[min(len(P_BINS) - 1, len(CMAP_SIG) - 1)]
        cr = contrast_ratio(c_weak, C_NS)
        flag = "" if cr >= 1.30 else "  [告警] 低于 1.30，应加深最浅的显著档"
        print("     最浅显著档 %s 与不显著灰 %s 的对比度 %.2f%s"
              % (c_weak, C_NS, cr, flag))

    print_table(r, p, ci, names)

    print("[OK] svg: " + OUT_NAME)
    print("[OK] png: " + PREVIEW_NAME)
    print("     dir: " + OUT_DIR)


if __name__ == "__main__":
    main()
