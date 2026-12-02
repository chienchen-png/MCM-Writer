# -*- coding: utf-8 -*-
"""
D8.8 三栏带侧色条（量级加分布加结构）

三栏横排，围绕同一组特征给出三层信息：

    A  量级。水平条形按特征重要性降序排列，条端标数值，条色由自身数值映射，
       最左侧挂一条色条。图内左下角留出的空白区嵌入一枚小的环形占比图，
       给出"份额构成"的概览，读者在量级层即可看到结构。
    B  分布。蜜蜂散点给出各特征贡献的分布与推动方向，点色映射特征取值，
       最右侧挂一条色条。
    C  结构。环形占比图以角度编码份额，以颜色编码第二变量，色条内嵌于中空。

三栏的论证顺序是量级到分布再到结构：先回答"哪些特征重要、各多大"，再回答
"重要特征上的贡献如何分布、朝哪个方向推"，最后回答"这些重要性由哪些部分
构成、对应的取值水平如何"。三栏共用同一套特征顺序，读者可横向对照。

**色条为什么外挂而不内嵌。** A、B 两栏的色条挂在整图两端，不占面板宽度。
三栏若各内嵌色条，面板宽度会被切去三块，条与散点的可读宽度同时缩小；
挂到两端后，两条色条各占约二点六毫米，面板宽度几乎全部留给数据。

**A 栏为什么把横轴反向。** 条形自右向左生长，特征名置于右端，数值标在左端。
反向的用意有二：其一，数值与名称分处条端两侧，读序为数值、条形、名称，
不需在同一个位置叠两项文字；其二，条形按重要性降序排列后，短条集中在下部，
左下角天然空出一块，可安置嵌入环而不必另行预留空白带。

**类别名为什么只写一份。** A 与 B 共用同一套类别，未改变行序，两份标签文字
完全相同。按 `spec-composite.md` 第四节的判别方法，文字在全组内相同者为共享
元素，只留一份。此处把这份标签放在 A 与 B 之间的列间隔内，因为它们分属两栏
却又只写一次，落在两栏之间时同时贴近 Bars 的末端与 Beeswarm 的左端，比放在
整图最左端离 B 栏更近。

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
OUT_NAME = "D8.8_三栏带侧色条.svg"
PREVIEW_NAME = "D8.8_三栏带侧色条.png"

SEED = 42
N_FEATURES = 15
N_SAMPLES = 1200

# 特征名占位，替换为实际研究的变量名即可。三栏共用这一顺序
FEATURE_NAMES = ["变量%02d" % (i + 1) for i in range(N_FEATURES)]

SHOW_A_INSET = True       # A 栏是否嵌入环形占比图。C 栏已展开结构时可关闭
SHOW_TAGS = True          # 是否绘制面板编号
C_SHOW_NAME = False       # C 栏扇环标注是否带类别名。类别名已在 A 与 B 之间给出
                          # 一份，行序相同，故默认只标份额；若 C 栏另有足够宽度
                          # 且需独立可读，改为 True 并同步放大 BLOCK_W_MM[2]

# 面板编号位置，取坐标轴相对坐标
TAG_XY = (0.012, 0.975)

# A 栏嵌入环的占位，取坐标轴相对坐标，格式为左、下、宽、高。
# 取值须落在左下空白区内，判据见模块说明
A_INSET_RECT = (0.055, 0.030, 0.360, 0.310)

LABEL_X_A = "平均绝对贡献"      # A 栏横轴标题，兼作 A 栏色条标题
LABEL_X_B = "贡献值"            # B 栏横轴标题
LABEL_CBAR_B = "特征取值"
LABEL_CBAR_C = "特征取值"

# 版式几何，单位毫米。按 spec-composite 第五节与第十一节反推
FIG_W_MM = 175.0          # 通栏宽度
FIG_H_MM = 70.0           # 整图高度
MARGIN_MM = 3.0           # 外缘留白
CB_W_MM = 2.6             # 色条宽度
CB_GAP_MM = 1.6           # 色条与面板的间隔

# 三栏的合计宽度，已含各自外挂的色条
BLOCK_W_MM = (50.0, 46.0, 56.0)
# 列间隔。A 与 B 之间较大，需容纳共享的类别名一列；B 与 C 之间只需
# 隔开 B 的色条标题与 C 的外圈标注
GAP_MM = (9.0, 8.0)

# 环带几何
A_INNER_RATIO = 0.52      # A 栏嵌入环的中空比。嵌入环无内嵌色条，中空可小
C_INNER_RATIO = 0.60      # C 栏中空须容纳色条，故留大一些
GAP_DEG = 1.0             # 相邻扇环的角度间隔
A_LABEL_PAD = 0.075       # A 栏嵌入环的标注余量
C_LABEL_PAD = 0.045       # C 栏的标注余量
A_LIM_RATIO = 1.30        # A 栏嵌入环的坐标范围倍数
C_LIM_RATIO = 1.45        # C 栏的坐标范围倍数。取值偏大是为外圈标注留出环带外
                          # 的宽度，环形本体因此比栏宽小，与参考图一致


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

# 面板最终宽度在四至七厘米之间，按 spec-composite 第六节取该档
FS_AXIS = 7.0
FS_TICK = 6.0
FS_ANNO = 6.0
FS_TAG = 8.0
FS_INSET = 5.5            # 嵌入环的有效宽度小于四厘米，取最低档

# 顺序色带，低端浅、高端深。低端取暖调浅棕而非近白，避免被误认为缺数据
CMAP_BRICK = LinearSegmentedColormap.from_list(
    "seq_brick", ["#EFDCCF", "#E2AC8C", "#C4653F", "#8A2A18", "#6E180C"])

C_EDGE = "#ffffff"
C_GRID = "#e8e8e8"
C_ZERO = "#808080"
C_TEXT = "#2b2b2b"

LW_BAR_EDGE = 0.35
LW_RING_EDGE = 0.4
LW_AXIS = 0.8

MS_POINT = 3.2
ALPHA_POINT = 0.72

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def mm_to_frac(x_mm, total_mm):
    """把毫米换算为图幅比例。"""
    return x_mm / total_mm


def make_data(seed=SEED, n_features=N_FEATURES, n_samples=N_SAMPLES):
    """生成三栏共用的模拟数据。

    特征重要性降序排列；份额由重要性归一化后加噪，使角度通道与量级通道
    大体同向但不完全重合；第二变量取份额的单调变换加噪，用于颜色通道。
    贡献值矩阵与特征值矩阵供蜜蜂散点使用。
    """
    rng = np.random.default_rng(seed)

    importance = np.linspace(1.00, 0.036, n_features)
    importance = importance * rng.normal(1.0, 0.045, n_features)
    importance = np.clip(importance, 1e-3, None)

    share = importance * rng.normal(1.0, 0.16, n_features)
    share = np.clip(share, 1e-3, None)
    share = share / share.sum() * 100.0

    value = 0.15 + 1.35 * (share / share.max())
    value = value * rng.normal(1.0, 0.10, n_features)
    value = np.clip(value, 0.0, None)

    shap_matrix = np.zeros((n_features, n_samples))
    feat_matrix = np.zeros((n_features, n_samples))
    for j in range(n_features):
        w = importance[j]
        shap_j = rng.normal(0.0, w * 2.0, n_samples)
        shift = w * 1.0 * (1.0 if j % 3 == 0 else (-0.6 if j % 3 == 1 else 0.15))
        shap_j = shap_j + shift

        fv = shap_j / (w * 2.0 + 1e-9) * 0.45 + rng.normal(0.0, 0.9, n_samples)
        fv = (fv - fv.min()) / (fv.max() - fv.min() + 1e-9)

        shap_matrix[j] = shap_j
        feat_matrix[j] = fv

    return importance, share, value, shap_matrix, feat_matrix


def beeswarm_offsets(x, bin_width, max_offset=0.40):
    """计算蜜蜂图的纵向偏移。同箱内的点按零、正、负交替上下排布。"""
    order = np.argsort(x, kind="stable")
    xs = x[order]
    bin_idx = np.floor(xs / bin_width).astype(np.int64)

    offsets = np.zeros(len(xs), dtype=float)
    counter = {}
    for i, b in enumerate(bin_idx):
        k = counter.get(b, 0)
        counter[b] = k + 1
        step = (k + 1) // 2
        sign = 1.0 if k % 2 == 0 else -1.0
        offsets[i] = sign * step

    peak = float(np.max(np.abs(offsets)))
    if peak > 0:
        offsets = offsets / peak * max_offset

    out = np.empty(len(x))
    out[order] = offsets
    return out


def ring_angles(n, start_angle=90.0):
    """环形各扇环的中心角度。自正上方起顺时针排布。"""
    step = 360.0 / n
    return [start_angle - (i + 0.5) * step for i in range(n)]


def label_rotation(angle_deg):
    """求标注文字的屏幕旋转角，保证文字正向可读。"""
    a = (angle_deg + 180.0) % 360.0 - 180.0
    if a > 90.0:
        a -= 180.0
    elif a < -90.0:
        a += 180.0
    return a


def label_align(angle_deg, rot_deg):
    """按文字方向与径向的夹角决定对齐方式，使文字向环外延伸。"""
    outward = np.cos(np.deg2rad(angle_deg - rot_deg))
    return "left" if outward >= 0.0 else "right"


def draw_ring(ax, share, colors, r_out, r_in, n_edge=1.0):
    """在给定坐标轴上绘制一圈扇环。"""
    angles = ring_angles(len(share))
    step = 360.0 / len(share)
    half = (step - GAP_DEG) / 2.0

    ax.add_patch(Circle((0.0, 0.0), r_in, facecolor="white",
                        edgecolor="none", zorder=2))

    for angle, color in zip(angles, colors):
        ax.add_patch(Wedge((0.0, 0.0), r_out,
                           theta1=angle - half, theta2=angle + half,
                           width=r_out - r_in,
                           facecolor=color, edgecolor=C_EDGE,
                           linewidth=n_edge, zorder=3))
    return angles


def draw_ring_labels(ax, angles, share, names, r_out, pad, fontsize,
                     show_name=True, show_pct=True):
    """沿环外沿书写标注。"""
    for angle, pct, name in zip(angles, share, names):
        parts = []
        if show_name:
            parts.append(name)
        if show_pct:
            parts.append("%.1f%%" % pct)
        if not parts:
            continue

        rr = r_out * (1.0 + pad)
        rot = label_rotation(angle)
        ax.text(rr * np.cos(np.deg2rad(angle)),
                rr * np.sin(np.deg2rad(angle)),
                " ".join(parts),
                rotation=rot, rotation_mode="anchor",
                fontsize=fontsize, color=C_TEXT,
                ha=label_align(angle, rot), va="center", zorder=5)


def draw_panel_tag(ax, tag, bbox=None):
    """在面板左上角绘制编号。"""
    if not SHOW_TAGS:
        return
    xy = TAG_XY if bbox is None else bbox
    ax.text(xy[0], xy[1], tag, transform=ax.transAxes,
            fontsize=FS_TAG, fontweight="bold", color="#1a1a1a",
            ha="left", va="top", zorder=10)


def draw_panel_a(ax, cax, importance, share, names, norm, cmap):
    """A 栏：水平条形加嵌入环形占比图。

    横轴反向，条形自右向左生长，特征名置于右侧。反向的用意有二：
    数值标注与条形分列条端两侧，读序为数值到条形到名称；且短条集中在
    左下，自然空出一块安置嵌入环。
    """
    n = len(importance)
    y = np.arange(n)[::-1]
    colors = [cmap(norm(float(v))) for v in importance]

    ax.barh(y, importance, height=0.68, color=colors,
            edgecolor=C_EDGE, linewidth=LW_BAR_EDGE, zorder=3)

    vmax = float(np.max(importance))
    ax.set_xlim(vmax * 1.30, 0.0)          # 反向：零在右，最大值在左
    ax.set_ylim(-0.7, n - 0.3)

    # 条端数值。反向轴上以右对齐贴条端书写，文字向左侧空白延伸
    for yi, v in zip(y, importance):
        ax.text(v, yi, "%.3f" % v, ha="right", va="center",
                fontsize=FS_ANNO, color=C_TEXT, zorder=4)

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=FS_TICK)
    ax.yaxis.tick_right()
    ax.set_xlabel(LABEL_X_A, fontsize=FS_AXIS)
    ax.tick_params(axis="x", labelsize=FS_TICK, length=2.4, width=0.6)
    ax.tick_params(axis="y", length=0.0)
    ax.grid(True, axis="x", color=C_GRID, linewidth=0.5, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "left"):
        ax.spines[side].set_visible(False)

    # 色条挂在本栏左端，与条形共用一套色阶
    sm = ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig_colorbar(ax, cax, sm, LABEL_X_A)
    cbar.ax.yaxis.set_ticks_position("left")
    cbar.ax.yaxis.set_label_position("left")

    if SHOW_A_INSET:
        draw_a_inset(ax, share, names)


def fig_colorbar(ax, cax, sm, label):
    """在给定的色条坐标轴上绘制色条。"""
    fig = ax.get_figure()
    cbar = fig.colorbar(sm, cax=cax)
    cbar.set_label(label, fontsize=FS_ANNO, labelpad=2.0)
    cbar.ax.tick_params(labelsize=FS_TICK, length=2.0, width=0.6, pad=1.5)
    cbar.outline.set_linewidth(0.6)
    return cbar


def draw_a_inset(ax, share, names):
    """在 A 栏左下空白区嵌入环形占比图。

    嵌入环只给份额，类别名由图注说明，故省略名称标注以省版面；
    亦不设色条，其颜色仅作区分，不承载第二变量。
    """
    iax = ax.inset_axes(A_INSET_RECT, transform=ax.transAxes)

    cmap = CMAP_BRICK
    norm = Normalize(vmin=float(np.min(share)), vmax=float(np.max(share)))
    colors = [cmap(0.15 + 0.85 * norm(float(v))) for v in share]

    r_out = 1.0
    r_in = A_INNER_RATIO
    angles = draw_ring(iax, share, colors, r_out, r_in, n_edge=LW_RING_EDGE)
    draw_ring_labels(iax, angles, share, names, r_out, A_LABEL_PAD,
                     FS_INSET, show_name=False, show_pct=True)

    iax.set_aspect("equal", adjustable="box", anchor="C")
    iax.axis("off")
    lim = r_out * A_LIM_RATIO
    iax.set_xlim(-lim, lim)
    iax.set_ylim(-lim, lim)


def draw_panel_b(ax, cax, shap_matrix, feat_matrix, names, x_lo, x_hi):
    """B 栏：蜜蜂散点加右侧色条。"""
    n_features, n_samples = shap_matrix.shape
    span = x_hi - x_lo
    bin_width = span / 80.0

    y_positions = np.arange(n_features)[::-1]

    ax.axvline(0.0, color=C_ZERO, linestyle="--", linewidth=0.9, zorder=1)

    norm = Normalize(vmin=0.0, vmax=1.0)
    cmap = CMAP_BRICK

    for j in range(n_features):
        yj = y_positions[j]
        xs = shap_matrix[j]
        ys = yj + beeswarm_offsets(xs, bin_width, max_offset=0.40)
        ax.scatter(xs, ys, c=feat_matrix[j], cmap=cmap, norm=norm,
                   s=MS_POINT, alpha=ALPHA_POINT, linewidths=0.0, zorder=3)

    ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(-0.7, n_features - 0.3)
    # 类别名已由 A 栏在右侧给出，两栏行序相同，故本栏不复写
    ax.set_yticks([])
    ax.set_xlabel(LABEL_X_B, fontsize=FS_AXIS)
    ax.tick_params(axis="x", labelsize=FS_TICK, length=2.4, width=0.6)
    ax.tick_params(axis="y", length=0.0)
    ax.grid(True, axis="x", color=C_GRID, linewidth=0.5, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    sm = ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig_colorbar(ax, cax, sm, LABEL_CBAR_B)
    cbar.ax.yaxis.set_ticks_position("right")
    cbar.ax.yaxis.set_label_position("right")


def draw_panel_c(ax, share, value, names, r_out=1.0):
    """C 栏：环形占比图，角度编码份额，颜色编码第二变量，色条内嵌于中空。"""
    r_in = C_INNER_RATIO

    cmap = CMAP_BRICK
    norm = Normalize(vmin=float(np.min(value)), vmax=float(np.max(value)))
    colors = [cmap(norm(float(v))) for v in value]

    angles = draw_ring(ax, share, colors, r_out, r_in, n_edge=LW_RING_EDGE)
    draw_ring_labels(ax, angles, share, names, r_out, C_LABEL_PAD,
                     FS_TICK, show_name=C_SHOW_NAME, show_pct=True)

    lim = r_out * C_LIM_RATIO
    ax.set_aspect("equal", adjustable="box", anchor="C")
    ax.axis("off")
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)

    # 色条置于中空，偏左以给右侧的刻度数值与轴标题留位
    hollow = (r_in / lim) / 2.0
    h = hollow * 1.20
    w = 0.034
    x0 = 0.50 - w / 2.0 - 0.048
    cax = ax.inset_axes([x0, 0.5 - h / 2.0, w, h], transform=ax.transAxes)
    sm = ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = ax.get_figure().colorbar(sm, cax=cax)
    cbar.set_label(LABEL_CBAR_C, fontsize=FS_INSET, labelpad=2.5)
    cbar.ax.tick_params(labelsize=FS_INSET, length=1.6, width=0.5, pad=1.5)
    cbar.outline.set_linewidth(0.5)
    cbar.ax.yaxis.set_ticks_position("right")
    cbar.ax.yaxis.set_label_position("right")


def plot_composite(importance, share, value, shap_matrix, feat_matrix, names):
    """绘制三栏组图。"""
    fig = plt.figure(figsize=(mm_to_frac(FIG_W_MM, 25.4) * 1.0,
                              mm_to_frac(FIG_H_MM, 25.4)),
                     facecolor="white")

    fw, fh = FIG_W_MM, FIG_H_MM

    # 三栏的横向占位：每栏 = 面板宽 + 可能的色条宽与间隔
    x = MARGIN_MM
    rects = {}
    for i, bw in enumerate(BLOCK_W_MM):
        if i == 0:                         # 色条在左
            cb_x = x
            panel_x = x + CB_W_MM + CB_GAP_MM
            panel_w = bw - CB_W_MM - CB_GAP_MM
        elif i == 1:                       # 色条在右
            panel_x = x
            panel_w = bw - CB_W_MM - CB_GAP_MM
            cb_x = panel_x + panel_w + CB_GAP_MM
        else:                              # 色条内嵌，不占横向
            panel_x, panel_w, cb_x = x, bw, None
        rects[i] = (panel_x, panel_w, cb_x)
        x += bw + (GAP_MM[i] if i < len(GAP_MM) else 0.0)

    top = fh - MARGIN_MM
    bottom = MARGIN_MM
    h_full = top - bottom

    def fx(v):
        return mm_to_frac(v, fw)

    def fy(v):
        return mm_to_frac(v, fh)

    # A 栏
    px, pw, cbx = rects[0]
    ax_a = fig.add_axes([fx(px), fy(bottom), fx(pw), fy(h_full)])
    cax_a = fig.add_axes([fx(cbx), fy(bottom + h_full * 0.12),
                          fx(CB_W_MM), fy(h_full * 0.76)])

    # B 栏
    px, pw, cbx = rects[1]
    ax_b = fig.add_axes([fx(px), fy(bottom), fx(pw), fy(h_full)])
    cax_b = fig.add_axes([fx(cbx), fy(bottom + h_full * 0.12),
                          fx(CB_W_MM), fy(h_full * 0.76)])

    # C 栏：环形须为正方，故在栏内居中，高度取栏宽
    px, pw, _ = rects[2]
    size = min(pw, h_full)
    cy = bottom + (h_full - size) / 2.0
    ax_c = fig.add_axes([fx(px + (pw - size) / 2.0), fy(cy),
                         fx(size), fy(size)])

    # 三栏共用一套色阶，色条却分设三条：三条色条编码的对象不同
    # （A 为量级，B 为特征取值，C 为第二变量），故不合并
    norm_a = Normalize(vmin=0.0, vmax=float(np.max(importance)))
    cmap = CMAP_BRICK

    draw_panel_a(ax_a, cax_a, importance, share, names, norm_a, cmap)

    allv = shap_matrix.ravel()
    x_lo = float(np.percentile(allv, 0.5))
    x_hi = float(np.percentile(allv, 99.5))
    sp = x_hi - x_lo
    x_lo -= sp * 0.06
    x_hi += sp * 0.06
    draw_panel_b(ax_b, cax_b, shap_matrix, feat_matrix, names, x_lo, x_hi)

    draw_panel_c(ax_c, share, value, names)

    draw_panel_tag(ax_a, "A")
    draw_panel_tag(ax_b, "B")
    draw_panel_tag(ax_c, "C")

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    importance, share, value, shap_matrix, feat_matrix = make_data()
    fig = plot_composite(importance, share, value, shap_matrix, feat_matrix,
                         FEATURE_NAMES)

    out_path = os.path.join(OUT_DIR, OUT_NAME)
    fig.savefig(out_path, format="svg", bbox_inches="tight", facecolor="white")

    preview_path = os.path.join(OUT_DIR, PREVIEW_NAME)
    fig.savefig(preview_path, format="png", dpi=600,
                bbox_inches="tight", facecolor="white")
    plt.close(fig)

    print("[OK] svg: " + OUT_NAME)
    print("[OK] png: " + PREVIEW_NAME)
    print("     dir: " + OUT_DIR)
    print("     三栏合计宽度(毫米): %.1f / %.1f / %.1f" % BLOCK_W_MM)
    print("     列间隔(毫米): %.1f / %.1f" % GAP_MM)
    print("     整图(毫米): %.1f x %.1f  宽高比 %.2f"
          % (FIG_W_MM, FIG_H_MM, FIG_H_MM / FIG_W_MM))


if __name__ == "__main__":
    main()
