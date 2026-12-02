# -*- coding: utf-8 -*-
"""
D5.4 处理时点趋势图

按日历时间并置若干分组的均值走势，并以一条竖直虚线标出处理时点。

本图服务于**平行趋势的可视化检验**，呈现的是原始分组均值，不是回归估计
结果。读者据此可自行判断三件事：处理前各组是否可比、分化是否恰始于处理
时点、效应是否持久。统计显著性由 D5.2 事件研究图或 D5.3 分年系数图给出。

叙事结构分四拍，每拍由一个视觉元素承担：

    拍一  处理前两条线几乎重合，建立起点可比性
    拍二  处理时点的竖虚线指出事件发生在哪一年
    拍三  处理后两组拉开，展示暴露强度与结果的分化
    拍四  缺口维持到样本末，说明效应持久

竖虚线是整个论证的支点。缺少它，读者只能说两组后来不一样了；有了它，
读者能看出分化恰好始于处理之后，这正是识别假设的可视化检验。

与同组其他模板的分工：D5.1 趋势线图是通用描述性走势，无事件时点；
D5.2 事件研究图与 D5.3 分年系数图给的是回归系数与置信区间。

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
OUT_NAME = "D5.4_处理时点趋势图.svg"
PREVIEW_NAME = "D5.4_处理时点趋势图.png"

SEED = 42
YEAR_START = 2003
YEAR_END = 2016
TREAT_PERIOD = 2006       # 处理时点，须落在年份区间内

N_GROUPS = 2              # 组数。直接标注宜用于四组以内

# 各组名占位，替换为实际研究的组名即可。顺序与 C_GROUP、GRAY_MAP 一致
# 直接标注宜用于四组以内，组数更多时改用图例
GROUP_NAMES = ["分组甲", "分组乙", "分组丙", "分组丁"]

# 关键统计量。用于双层标注的第二行，携带分组依据的取值
# 如按冲击强度分组时报各组平均冲击，按规模分组时报各组平均资产
STAT_VALUES = [2.9, 6.7, 4.1, 5.3]
STAT_NAME = "平均冲击"
STAT_DECIMALS = 1

# 标注方式，取 direct 或 legend
#   direct  文字与线同色、紧贴线端、置于线条的空白侧。两组时效果最佳
#   legend  常规图例。三组及以上时中间组的标注两侧都狭窄，压线难以避免，
#           此时应改用图例；四组以上一律用图例
LABEL_MODE = "direct"

LABEL_ANCHOR_FRAC = 0.62  # 标注锚点在时间轴上的相对位置
# 标注文字块与线条之间的间距，以行高的倍数计。行高由字号与坐标区实际高度
# 换算得到，不用纵轴跨度的比例估算：后者与字号、图高等变量脱钩，换字号后
# 标注就会压线或两行重叠
LABEL_GAP_LINES = 0.50
LABEL_LINE_SPACING = 1.30 # 行高相对字号的倍数
# 标注文字横向覆盖的时间宽度，取时间轴跨度的比例。用于取锚点邻域内的极值
# 定位标注：只按锚点单点的取值定位，文字块横向延伸后会碰到斜线段，
# 尤其是线在锚点附近上升或下降时
LABEL_SPAN_FRAC = 0.17
LABEL_LEAD_NAME = True    # 组名行是否加粗，与统计量行形成层级
LABEL_FONT_SCALE = 1.0    # 统计量行字号相对组名行的比例

# 标记点。None 时按点数自动判定：点数多则不加，使线更连贯
# 折线的标记点用于逐点读数，不用于装饰
SHOW_MARKERS = None
MARKER_AUTO_MAX = 10      # 点数超过该值时自动不加标记

# 缺口标注（可选）。在指定的年份上以双向箭头标出各组的纵向分化幅度
# 数据末点紧贴坐标区右边框，若直接在最末年份画箭头，箭头会被边框挤住。
# 故开启本项时须在时间轴右端预留余量，使箭头与数值都落在余量区内，
# 与数据末点保持清晰的距离。这与内嵌辅图所需的空白带是同一思路：
# 先腾出地方，再安置元素
SHOW_GAP_NOTE = False
GAP_YEAR = None            # 标注所在年份。None 取最后一年
GAP_X_RIGHT_EXTRA = 0.085  # 时间轴右端预留余量，取跨度比例
GAP_TEXT_PAD = 0.018       # 数值与箭头之间的间距，取跨度比例
GAP_MIN_SPAN_FRAC = 0.030  # 缺口小于纵轴跨度的该比例时不画箭头，只作告警
SHOW_GRID = True          # 是否绘制浅灰水平网格

XTICK_STEP = 3            # 横轴刻度间隔年数
Y_PAD_FRAC = 0.13         # 纵轴上下各留的余量比例，为标注留出空间

# 黑白印刷时的灰度替代，供核对。顺序与 C_GROUP 一致，数量不得少于组数，
# 否则循环取用会使不同组落到同一灰度，黑白印刷下无法区分
GRAY_MAP = ["#4a4a4a", "#c8c8c8", "#8a8a8a", "#e2e2e2"]

LABEL_X = "年份"
LABEL_Y = "指标值"          # 占位，替换为实际指标并在括号内加单位

FIG_WIDTH = 4.50          # 中宽（直接标注需横向空间）
FIG_HEIGHT = 3.40


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_LABEL = 7.0            # 直接标注的组名行
FS_LABEL_STAT = 6.5       # 直接标注的统计量行，降一级

# 分组配色，低饱和撞色。顺序须与 GROUP_NAMES、GRAY_MAP 一致
C_GROUP = ["#1b6ca8", "#c2570c", "#3f9188", "#8b76b8"]

C_GRID = "#e6e6e6"
C_AXIS = "#4d4d4d"

LW_LINE = 1.5
LW_EVENT = 1.0
MS_MARKER = 3.6
LW_AXIS = 0.8

# 事件标记线与数值参考线须用不同虚线段样式区分
# 事件标记线用长虚线，数值参考线（如零线）用短虚线
EVENT_DASH = (0, (5, 3))
ZERO_DASH = (0, (2, 2))

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=None, year_start=None, year_end=None,
              treat=None, n_groups=None):
    """生成模拟的分组时间序列。

    参数默认值一律取 None 并在函数体内解析为模块参数，而不把模块常量直接
    写作默认值。模块常量的值在函数定义时就已绑定，若写作默认值，之后修改
    模块参数将不再生效，且不会报错。

    处理前各组共用同一趋势，故几乎重合；处理后第二个及以后的组出现额外
    下降，且下降集中在处理时点之后的数年逐步显现，与实际政策或冲击的
    滞后效应相符。

    返回 (年份数组, 各组均值矩阵, 各组名, 各组统计量)。
    """
    seed = SEED if seed is None else seed
    year_start = YEAR_START if year_start is None else year_start
    year_end = YEAR_END if year_end is None else year_end
    treat = TREAT_PERIOD if treat is None else treat
    n_groups = N_GROUPS if n_groups is None else n_groups

    rng = np.random.default_rng(seed)

    years = np.arange(year_start, year_end + 1, dtype=float)
    t = (years - year_start) / max(year_end - year_start, 1)

    # 共同趋势：整体缓慢下行
    base = 845.0 - 100.0 * t

    # 处理效应：自处理时点起逐步显现，约五年后达峰
    span = max((year_end - treat) / max(year_end - year_start, 1), 0.05)
    ramp = np.clip((t - (treat - year_start) / max(year_end - year_start, 1))
                   / (span * 0.55), 0.0, 1.0)

    mat = np.zeros((n_groups, years.size))
    for k in range(n_groups):
        # 组序号越大，受冲击越强，故额外下降越多
        extra = 22.0 * k * ramp
        noise = rng.normal(0.0, 1.6, years.size)
        mat[k] = base - extra + noise

    # 处理前两条线须重合，以此建立起点可比性。处理当年一并纳入重合范围，
    # 因为效应的显现通常自处理之后的年度开始，处理当年尚无可观测分化。
    # 若把处理当年排除在外，两条线在该年就会因噪声而分开，削弱叙事的清晰度
    pre = years <= treat
    if pre.any():
        common = base[pre] + rng.normal(0.0, 1.2, int(pre.sum()))
        mat[:, pre] = common

    return years, mat, list(GROUP_NAMES[:n_groups]), list(STAT_VALUES[:n_groups])


def pick_label_side(y_self, y_others):
    """判定标注置于序列的上方还是下方。

    比较本序列到上方最近一组与到下方最近一组的纵向距离，标注放在更宽敞
    的一侧。仅按其余组的中位数判断不够稳：三组以上时中间那组会误放到紧邻
    另一组的一侧，文字块压到邻组的线上。

    组数多时两侧都可能狭窄，此时应改用图例，自检会给出告警。
    """
    above = [float(v) for v in y_others if v > y_self]
    below = [float(v) for v in y_others if v < y_self]
    d_up = (min(above) - y_self) if above else float("inf")
    d_dn = (y_self - max(below)) if below else float("inf")
    return "upper" if d_up >= d_dn else "lower"


def text_line_height(ax, fontsize, spacing=None):
    """求指定字号的单行文字在数据坐标下的高度。

    先把字号换算为英寸，再按坐标区的实际高度换算为数据单位。这条换算是
    双层标注不重叠的前提：行间距若用纵轴跨度的比例估算，会与字号和坐标区
    高度脱钩，改动任一都会导致两行相压或标注压线。
    """
    if spacing is None:
        spacing = LABEL_LINE_SPACING
    y_span = float(np.ptp(ax.get_ylim()))
    try:
        ax_h_in = ax.get_position().height * ax.figure.get_size_inches()[1]
    except Exception:
        ax_h_in = FIG_HEIGHT * 0.72
    ax_h_in = max(ax_h_in, 0.5)
    return (fontsize / 72.0 * spacing) * (y_span / ax_h_in)


def anchor_extreme(x_anchor, xs, ys, side):
    """取锚点邻域内该序列的极值，作为标注定位的基准。

    文字块有一定宽度，只按锚点单点的取值定位时，文字块的横向延伸部分会
    碰到斜线段。改取邻域内的极值：置于上方时取邻域最高点，置于下方时取
    邻域最低点，这样不论线段如何倾斜，文字块都不会碰线。
    """
    half = LABEL_SPAN_FRAC * (float(xs[-1]) - float(xs[0])) * 0.5
    win = np.abs(np.asarray(xs, dtype=float) - x_anchor) <= half
    if not win.any():
        return float(np.interp(x_anchor, xs, ys))
    sel = np.asarray(ys, dtype=float)[win]
    return float(sel.max()) if side == "upper" else float(sel.min())


def draw_direct_label(ax, x, y, name, stat_text, color, gap, line_h, side):
    """绘制双层直接标注，返回 (组名文字对象, 统计量文字对象)。

    两行的先后依惯例固定为「识别名在上、统计量在下」，不随标注方位翻转。
    读者扫读时先看到「这是什么」，再看「它的取值」。两行字重不同，使两级
    信息的层级更清楚。文字取所标序列的同色，读者无需借助图例即可把文字与
    线对应起来。

    side 取 upper 时文字块整体置于线上方，此时统计量行靠近线；取 lower 时
    文字块整体置于线下方，此时组名行靠近线。
    """
    va = "bottom" if side == "upper" else "top"
    sign = 1.0 if side == "upper" else -1.0
    fs_stat = FS_LABEL * LABEL_FONT_SCALE
    w_name = "bold" if LABEL_LEAD_NAME else "normal"

    if side == "upper":
        t_stat = ax.text(x, y + sign * gap, stat_text,
                         fontsize=fs_stat, color=color,
                         fontweight="normal", ha="center", va=va, zorder=7)
        t_name = ax.text(x, y + sign * (gap + line_h), name,
                         fontsize=FS_LABEL, color=color,
                         fontweight=w_name, ha="center", va=va, zorder=7)
    else:
        t_name = ax.text(x, y + sign * gap, name,
                         fontsize=FS_LABEL, color=color,
                         fontweight=w_name, ha="center", va=va, zorder=7)
        t_stat = ax.text(x, y + sign * (gap + line_h), stat_text,
                         fontsize=fs_stat, color=color,
                         fontweight="normal", ha="center", va=va, zorder=7)

    return t_name, t_stat


def draw_event_line(ax, x_event):
    """绘制处理时点的竖虚线。

    用长虚线，与零线等数值参考线的短虚线在样式上区分，读者一眼能分出
    「这是事件标记」与「这是数值基准」。
    """
    ax.axvline(x_event, color=C_AXIS, linestyle=EVENT_DASH,
               linewidth=LW_EVENT, zorder=1)


def label_boxes_data(ax, texts):
    """取各标注文字框在数据坐标下的范围。

    文字的实际占用尺寸只有在绘制之后才能取得，故本函数内部触发一次画布
    绘制。返回每项为 (左, 下, 右, 上)。
    """
    fig = ax.figure
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    inv = ax.transData.inverted()

    boxes = []
    for t in texts:
        bb = t.get_window_extent(renderer=rend)
        x0, y0 = inv.transform((bb.x0, bb.y0))
        x1, y1 = inv.transform((bb.x1, bb.y1))
        boxes.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
    return boxes


def count_hits(x0, y0, x1, y1, xs, ys):
    """统计折线落在给定矩形内的点数。

    折线是连续线段，仅检查数据顶点会漏判线段中段穿过矩形的情形，故同时
    检查每段的中点。
    """
    xa = np.asarray(xs, dtype=float)
    ya = np.asarray(ys, dtype=float)
    mx = 0.5 * (xa[:-1] + xa[1:])
    my = 0.5 * (ya[:-1] + ya[1:])
    px = np.concatenate([xa, mx])
    py = np.concatenate([ya, my])

    inside = (px >= x0) & (px <= x1) & (py >= y0) & (py <= y1)
    return int(inside.sum())


def check_labels(ax, texts, series, extra=()):
    """自检标注是否压住折线、互相重叠或越出坐标区，不静默通过。

    参数:
        texts  折线的分组标注，每项为 (组序号, 行序号, 文字对象)
        series 折线数据列表，每项为 (组序号, 横轴数组, 纵轴数组)
        extra  不隶属于任何一条折线的附加标注，每项为 (标签, 文字对象)。
               缺口数值等由此传入，与分组标注同等接受三项检查
    """
    items = [("第%d组标注第%d行" % (k + 1, row), obj)
             for k, row, obj in texts]
    items += [(lbl, obj) for lbl, obj in extra]

    boxes = label_boxes_data(ax, [obj for _lbl, obj in items])

    # 组数在三组及以上时，中间那组的标注两侧都狭窄，压线是几何上的固有
    # 结果，不是参数没调好。此时应改用图例，故告警文案随组数变化
    hint = ("，三组及以上时中间组的标注两侧均狭窄，建议改用图例"
            if len(series) >= 3 else "")

    # 任何标注都不得压住任何一条线，压到别的组同样影响阅读
    for idx, (lbl, _obj) in enumerate(items):
        x0, y0, x1, y1 = boxes[idx]
        for sk, xs, ys in series:
            n = count_hits(x0, y0, x1, y1, xs, ys)
            if n > 0:
                print("     [告警] %s 压住第%d组折线 %d 处，"
                      "请调大 LABEL_GAP_LINES 或 Y_PAD_FRAC%s"
                      % (lbl, sk + 1, n, hint))

    # 标注框两两相交检查
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            ax0, ay0, ax1, ay1 = boxes[a]
            bx0, by0, bx1, by1 = boxes[b]
            if min(ax1, bx1) > max(ax0, bx0) and min(ay1, by1) > max(ay0, by0):
                print("     [告警] %s 与 %s 重叠，"
                      "请调整 LABEL_ANCHOR_FRAC 或 GAP_TEXT_PAD"
                      % (items[a][0], items[b][0]))

    # 越界检查：标注越出坐标区时，导出后会被画布裁掉或压在轴标签上
    x_lo, x_hi = ax.get_xlim()
    y_lo, y_hi = ax.get_ylim()
    for idx, (lbl, _obj) in enumerate(items):
        x0, y0, x1, y1 = boxes[idx]
        if x0 < x_lo or x1 > x_hi or y0 < y_lo or y1 > y_hi:
            print("     [告警] %s 越出坐标区，请调小 LABEL_ANCHOR_FRAC、"
                  "GAP_X_RIGHT_EXTRA 或调大 Y_PAD_FRAC" % lbl)


def plot_trend(years, mat, names, stats):
    """绘制处理时点趋势图。"""
    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    n_groups = mat.shape[0]

    # 纵轴范围：取数据极值并上下各留余量。标注需要纵向空间，余量不可省
    d_lo = float(mat.min())
    d_hi = float(mat.max())
    span = d_hi - d_lo
    if span <= 0.0:
        span = 1.0
    ax.set_ylim(d_lo - span * Y_PAD_FRAC, d_hi + span * Y_PAD_FRAC)

    use_marker = SHOW_MARKERS
    if use_marker is None:
        use_marker = years.size <= MARKER_AUTO_MAX

    for k in range(n_groups):
        ax.plot(years, mat[k], color=C_GROUP[k % len(C_GROUP)],
                linewidth=LW_LINE,
                marker="o" if use_marker else None,
                markersize=MS_MARKER,
                markeredgewidth=0.0,
                label=names[k], zorder=4)

    draw_event_line(ax, TREAT_PERIOD)

    # ---- 坐标轴外观先定，再算行高，最后画标注 ----
    # 行高依赖坐标区的实际尺寸，故必须先完成布局再换算
    xticks = [int(p) for p in years
              if (int(p) - YEAR_START) % XTICK_STEP == 0]
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(v) for v in xticks], fontsize=FS_TICK)

    ax.set_xlabel(LABEL_X, fontsize=FS_AXIS)
    ax.set_ylabel(LABEL_Y, fontsize=FS_AXIS)
    ax.tick_params(axis="y", labelsize=FS_TICK, length=3.0, width=0.7)
    ax.tick_params(axis="x", length=3.0, width=0.7)

    # 横轴范围。开启缺口标注时在右端预留余量，否则数据末点紧贴右边框，
    # 双向箭头会被边框挤住。关闭时不留余量，保持图面紧凑
    x_lo = float(years[0])
    x_hi = float(years[-1])
    if SHOW_GAP_NOTE:
        x_hi += (x_hi - x_lo) * GAP_X_RIGHT_EXTRA
    ax.set_xlim(x_lo, x_hi)

    # 极简轴系统：仅保留左轴与下轴，网格为浅灰细线
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if SHOW_GRID:
        ax.grid(True, axis="y", color=C_GRID, linewidth=0.6, alpha=0.9)
        ax.set_axisbelow(True)

    fig.tight_layout(pad=0.7)

    # ---- 标注 ----
    x_anchor = float(years[0] + LABEL_ANCHOR_FRAC * (years[-1] - years[0]))
    y_anchor = np.array([float(np.interp(x_anchor, years, mat[k]))
                         for k in range(n_groups)])

    line_h = text_line_height(ax, FS_LABEL)
    gap = line_h * LABEL_GAP_LINES

    texts = []
    if LABEL_MODE == "direct":
        for k in range(n_groups):
            others = np.delete(y_anchor, k)
            side = pick_label_side(y_anchor[k], others)
            stat = "（%s %.*f）" % (STAT_NAME, STAT_DECIMALS, stats[k])

            # 定位基准取邻域极值而非锚点单点值，避免斜线段碰上文字块
            y_ref = anchor_extreme(x_anchor, years, mat[k], side)

            t_name, t_stat = draw_direct_label(
                ax, x_anchor, y_ref, names[k], stat,
                C_GROUP[k % len(C_GROUP)], gap, line_h, side)
            texts.append((k, 1, t_name))
            texts.append((k, 2, t_stat))
    else:
        ax.legend(loc="upper right", fontsize=FS_TICK, frameon=False,
                  handlelength=1.6, handletextpad=0.5, labelspacing=0.35,
                  borderaxespad=0.6)

    # ---- 末期缺口标注（可选）----
    gap_obj = None
    if SHOW_GAP_NOTE and n_groups >= 2:
        x_gap = float(years[-1] if GAP_YEAR is None else GAP_YEAR)
        if not (years[0] <= x_gap <= years[-1]):
            print("     [告警] 缺口标注年份 %.0f 不在时间区间内，已回退为末一年"
                  % x_gap)
            x_gap = float(years[-1])

        # 取全部组在标注年份的极值，而非只取首末两组。组数在三组以上时，
        # 首末之差并非最大分化，中间组可能更极端
        vals = np.array([float(np.interp(x_gap, years, mat[k]))
                         for k in range(n_groups)])
        y_top, y_bot = float(vals.max()), float(vals.min())

        # 取绝对值。末一组高于首一组时，相减得负值，带负号的缺口量级读起来
        # 别扭；方向上高下低已由双向箭头表达
        gap_val = y_top - y_bot
        print("     缺口标注 %.0f 年：最高 %.1f，最低 %.1f，分化 %.1f"
              % (x_gap, y_top, y_bot, gap_val))

        y_span = float(np.ptp(ax.get_ylim()))
        if gap_val < y_span * GAP_MIN_SPAN_FRAC:
            print("     [告警] 标注年份 %.0f 的纵向分化 %.1f 过小，"
                  "不足纵轴跨度的 %.0f%%，箭头与数值会拥挤，建议关闭缺口标注"
                  % (x_gap, gap_val, GAP_MIN_SPAN_FRAC * 100.0))

        ax.annotate("",
                    xy=(x_gap, y_top), xytext=(x_gap, y_bot),
                    arrowprops=dict(arrowstyle="<->", color=C_AXIS,
                                    linewidth=0.8,
                                    shrinkA=1.2, shrinkB=1.2),
                    zorder=6)

        # 数值置于箭头右侧的余量区内，与箭头紧邻而不压线。余量由
        # GAP_X_RIGHT_EXTRA 在设置横轴范围时预留
        gap_obj = ax.text(x_gap + (years[-1] - years[0]) * GAP_TEXT_PAD,
                          (y_top + y_bot) * 0.5,
                          "%.*f" % (STAT_DECIMALS, gap_val),
                          fontsize=FS_LABEL_STAT, color=C_AXIS,
                          ha="left", va="center", zorder=7)

    return fig, ax, texts, gap_obj


# ============================================================================
# 主程序区
# ============================================================================

def print_gray_map(names):
    """输出灰度映射，供作者核对黑白印刷下各组是否仍可区分。"""
    print("     灰度映射（供黑白印刷核对）")
    for k, nm in enumerate(names):
        print("       %s  %s  →  %s"
              % (nm, C_GROUP[k % len(C_GROUP)], GRAY_MAP[k % len(GRAY_MAP)]))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    years, mat, names, stats = make_data()

    if TREAT_PERIOD not in [int(v) for v in years]:
        print("     [告警] 处理时点 %d 不在年份区间内，竖虚线不会显示"
              % TREAT_PERIOD)

    # 先输出数据摘要，再绘图。绘图过程会打印缺口标注等图内元素的信息，
    # 两者顺序颠倒会让读者先看到图内元素、后才知道图描述的是什么
    print("     处理时点 %d，区间 %d 至 %d，共 %d 个观测年度"
          % (TREAT_PERIOD, YEAR_START, YEAR_END, years.size))
    for k, nm in enumerate(names):
        print("       %s  处理前均值 %.1f  末期 %.1f"
              % (nm, float(mat[k, years < TREAT_PERIOD].mean()), mat[k, -1]))
    print_gray_map(names)

    fig, ax, texts, gap_obj = plot_trend(years, mat, names, stats)

    # 自检。缺口标注不隶属任何一条折线，单独作为附加项传入，与分组标注
    # 同等接受压线、重叠与越界三项检查
    if LABEL_MODE == "direct" or gap_obj is not None:
        series = [(k, years, mat[k]) for k in range(mat.shape[0])]
        extra = [("缺口标注", gap_obj)] if gap_obj is not None else []
        check_labels(ax, texts, series, extra=extra)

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
