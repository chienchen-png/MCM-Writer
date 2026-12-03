# -*- coding: utf-8 -*-
"""
D6.14 真值与预测值对照图

按有序横轴逐点对照真值与预测值，并在同一面板内嵌一张误差分布的雨云图。

三层信息分工：

    折线    逐点追踪，两条线的间距即该点的误差，读出拟合的贴合程度与偏差走向
    指标块  汇总精度，给出总体误差水平，省去正文中一张表
    内嵌图  误差分布，读出误差往哪偏、离散是否均匀、有无极端点

适用前提是横轴可排序，如年份、浓度、分位数、模型设定序号。若横轴为无序的
分类名，改用 D4.1 森林图或 D4.2 系数点阵图。若对象数在二十以内且只关心
总体拟合，改用 D6.7 模型性能诊断面板。

内嵌图的绘制逻辑与 D1.6 雨云图一致，仅取单组形态。两个模板各自独立实现，
不互相导入，以保持模板可单独复制使用。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.14_真值与预测值对照图.svg"
PREVIEW_NAME = "D6.14_真值与预测值对照图.png"

SEED = 42
N_PANELS = 2              # 面板数。取 1 时为单图
N_POINTS = 12             # 每个面板的横轴点数，也是误差样本量

# 纵轴范围策略，取 shared、independent 或 auto
#   shared       全部面板共用同一纵轴范围，便于跨面板比较绝对量级
#   independent  各面板各自缩放，便于看清各自的走势
#   auto         按各面板数据跨度之比自动决定，跨度比超过 SHARE_SPAN_RATIO
#                时改为独立缩放。独立缩放须在图注中声明，否则会被误读为
#                同一尺度
Y_MODE = "auto"
SHARE_SPAN_RATIO = 2.0    # 跨度比阈值，仅在 auto 下生效

Y_HEADROOM = 0.14         # 纵轴上方留的比例余量，供图例与折线回旋

# 纵轴下方在数据最小值以下额外留出的空白带，单位为数据跨度。
# 指标块与内嵌图都安置在这段空白带内。若不预留，折线会穿过指标文字与
# 内嵌图，这是本类图最常见的杂处问题
Y_BOTTOM_EXTRA = 0.34

# 指标块。增删条目即改变显示内容；不与正文已有的精度表重复
METRIC_KEYS = ["MSE", "MAE", "MedAE", "MAPE"]
METRIC_DECIMALS = 2
SHOW_METRICS = True

# 误差符号约定，取 pred_minus_true 或 true_minus_pred
# 须与图注中的说明一致，否则读者会读反偏差方向
ERROR_SIGN = "pred_minus_true"

SHOW_INSET = True         # 是否绘制内嵌误差分布图
SHOW_INSET_VIOLIN = True  # 内嵌图是否含半小提琴。关掉后内嵌图仅剩箱线与散点

# 内嵌图占位，取坐标区的相对坐标，格式为左、下、宽、高
# 置于右下角，落在纵轴下方的空白带内
INSET_RECT = [0.475, 0.055, 0.485, 0.315]

# 指标块占位，用于绘制与自检，格式为左、下、宽、高。高度按实际文字占用
# 设定，不宜放大，否则顶部会触及数据区的折线
METRIC_RECT = [0.040, 0.065, 0.290, 0.200]

# 图例与指标块的锚点，取坐标区的相对坐标
LEGEND_ANCHOR = (0.018, 0.975)
METRIC_ANCHOR = (METRIC_RECT[0], METRIC_RECT[1])

CHECK_OVERLAP = True      # 是否自检折线与指标块、内嵌图是否存在重叠

# 面板横轴变量名占位，替换为实际研究的变量名即可
PANEL_X_LABELS = ["变量甲(%)", "变量乙(%)"]

LABEL_Y = "数值"
LABEL_LEGEND_TRUE = "真实值"
LABEL_LEGEND_PRED = "预测值"
LABEL_INSET_Y = "误差"
LABEL_INSET_X = "误差分布"

# 版式几何。多面板时每个面板较窄，字号取 spec-composite 第六节的下限档
FIG_WIDTH = 6.89          # 通栏
FIG_HEIGHT = 3.85
WSPACE_PANELS = 0.20      # 面板之间的列间距


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_LEGEND = 7.0
FS_METRIC = 7.0

# 内嵌图有效宽度最小，字号取 spec-composite 第六节的最低档
FS_INSET_LABEL = 6.0
FS_INSET_TICK = 5.5
FS_INSET_ANNO = 5.5

C_TRUE = "#c2570c"        # 真值色，暖色
C_PRED = "#1b6ca8"        # 预测值色，冷色
C_BOX_FILL = "#e8e8e8"
C_EDGE = "#3d3d3d"
C_INSET_VIO = "#8b76b8"
C_GRID = "#e2e2e2"

M_TRUE = "s"              # 真值用方形，与预测值的圆形在色觉障碍下仍可区分
M_PRED = "o"
MS_LINE = 4.2
LW_LINE = 1.3
ALPHA_POINT = 0.55
ALPHA_VIO = 0.50
LW_AXIS = 0.8
LW_BOX = 0.75
LW_MEDIAN = 1.2
KDE_POINTS = 120

# 内嵌图三类元素的横向位置，以组中心为零点，与原图读序一致
IN_BOX_DX = 0.22
IN_BOX_W = 0.15
IN_PT_DX = 0.47
IN_PT_JIT = 0.055
IN_VIO_DX = 0.72
IN_VIO_W = 0.24

# 内嵌图装饰轴的左端。取负值，为中位数标注留出位置，否则标注会越出边框
IN_X_LEFT = -0.15

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_panels=N_PANELS, n_points=N_POINTS):
    """生成模拟的横轴、真值序列与预测序列。

    预测值由真值加三部分构成：一处系统性偏差、一段随机扰动、一个偶发跳变。
    三者分别对应实际预测中常见的整体高估或低估、逐点波动、个别点失准，
    使内嵌图的误差分布呈现偏移与离散，而非单纯的对称噪声。

    返回面板数据列表，每项含横轴、真值、预测值。
    """
    rng = np.random.default_rng(seed)
    panels = []

    for k in range(n_panels):
        x = np.sort(rng.uniform(0.0, 1.0, n_points))
        base = 6.0 + 0.5 * np.sin(x * 5.0) + 2.0 * x + k * 1.2
        true = base + rng.normal(0.0, 0.045, n_points)

        bias = -0.16 + 0.10 * k          # 系统性偏差，第二个面板略小
        noise = rng.normal(0.0, 0.085, n_points)
        spike = np.zeros(n_points)
        j = int(rng.integers(1, max(n_points - 1, 2)))
        spike[j] = 0.55 * (1.0 if k == 0 else -1.0)

        pred = true + bias + noise + spike
        panels.append({"x": x, "true": true, "pred": pred})

    return panels


def compute_metrics(true, pred):
    """计算误差指标。

    误差按 ERROR_SIGN 确定符号，取 pred_minus_true 时正值为高估。
    MAPE 为平均绝对百分比误差，以真值为分母并乘以一百，真值为零的点不参与
    该指标的计算，以免除零。

    返回指标名到数值的字典。
    """
    t = np.asarray(true, dtype=float)
    p = np.asarray(pred, dtype=float)
    err = p - t if ERROR_SIGN == "pred_minus_true" else t - p

    out = {
        "MSE": float(np.mean(err ** 2)),
        "MAE": float(np.mean(np.abs(err))),
        "MedAE": float(np.median(np.abs(err))),
        "RMSE": float(np.sqrt(np.mean(err ** 2))),
        "BIAS": float(np.mean(err)),
    }

    m = np.abs(t) > 1e-12
    out["MAPE"] = float(np.mean(np.abs(err[m] / t[m])) * 100.0) if m.any() else float("nan")
    return out


def errors_of(panel):
    """取面板的误差序列，符号由 ERROR_SIGN 决定。"""
    t = np.asarray(panel["true"], dtype=float)
    p = np.asarray(panel["pred"], dtype=float)
    return (p - t) if ERROR_SIGN == "pred_minus_true" else (t - p)


def kde_curve(values, grid, bandwidth=None):
    """高斯核密度估计，带宽按 Silverman 规则自动确定。

    手工实现而不依赖外部统计库，使本模板可独立运行。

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
    q1, q3 = np.percentile(v, [25.0, 75.0])
    iqr = float(q3 - q1)
    scale = min(sd, iqr / 1.349) if iqr > 0.0 else sd
    if scale <= 0.0:
        scale = max(abs(float(np.mean(v))) * 0.1, 1e-6)

    bw = 0.9 * scale * n ** (-0.2) if bandwidth is None else float(bandwidth)
    bw = max(bw, 1e-12)

    d = (grid[:, None] - v[None, :]) / bw
    dens = np.exp(-0.5 * d ** 2).sum(axis=1)
    dens /= (n * bw * np.sqrt(2.0 * np.pi))
    return dens


def rect_hits(ax, x, y, rect):
    """统计折线落在给定矩形内的点数。

    矩形取坐标区的相对坐标。折线是连续线段，仅检查数据顶点会漏判线段
    中段穿过矩形的情形，故同时检查每段的中点。

    返回落在矩形内的点数。
    """
    conv = ax.transLimits.inverted()
    corners = conv.transform(np.array([[rect[0], rect[1]],
                                       [rect[0] + rect[2],
                                        rect[1] + rect[3]]]))
    x_lo, y_lo = float(corners[0][0]), float(corners[0][1])
    x_hi, y_hi = float(corners[1][0]), float(corners[1][1])

    xa = np.asarray(x, dtype=float)
    ya = np.asarray(y, dtype=float)
    mx = 0.5 * (xa[:-1] + xa[1:])
    my = 0.5 * (ya[:-1] + ya[1:])
    px = np.concatenate([xa, mx])
    py = np.concatenate([ya, my])

    inside = (px >= x_lo) & (px <= x_hi) & (py >= y_lo) & (py <= y_hi)
    return int(inside.sum())


def draw_metric_block(ax, metrics, anchor=METRIC_ANCHOR):
    """在坐标区空白处绘制指标文字块。

    指标块属数据标注，不是图内标题，故不受禁止图内标题一条的限制。
    字号不得超过坐标轴标题，各指标小数位统一。
    """
    lines = []
    for key in METRIC_KEYS:
        if key not in metrics:
            continue
        val = metrics[key]
        if key == "MAPE":
            lines.append("%s:%.*f%%" % (key, METRIC_DECIMALS, val))
        else:
            lines.append("%s:%.*f" % (key, METRIC_DECIMALS, val))

    ax.text(anchor[0], anchor[1], "\n".join(lines),
            transform=ax.transAxes, fontsize=FS_METRIC,
            fontweight="bold", color="#1f1f1f",
            ha="left", va="bottom", linespacing=1.45, zorder=8)


def draw_inset_raincloud(ax_in, errors, with_violin=SHOW_INSET_VIOLIN):
    """在内嵌坐标轴上绘制误差分布的雨云图。

    三类元素自左向右排列：箱线、散点、半小提琴，与 D1.6 的读序一致。
    横轴为装饰轴，无数据含义，故隐藏刻度但保留四条边框，以划定与主图
    数据的界线。
    """
    v = np.asarray(errors, dtype=float)
    rng = np.random.default_rng(SEED + 7)

    # ---- 半小提琴：自平边向右侧鼓出 ----
    if with_violin:
        lo, hi = float(v.min()), float(v.max())
        pad = (hi - lo) * 0.25 if hi > lo else 0.05
        grid = np.linspace(lo - pad, hi + pad, KDE_POINTS)
        dens = kde_curve(v, grid)
        peak = float(dens.max())
        width = IN_VIO_W * (dens / peak) if peak > 0.0 else np.zeros_like(dens)
        x_base = IN_VIO_DX
        ax_in.fill_betweenx(grid, x_base, x_base + width,
                            facecolor=C_INSET_VIO, alpha=ALPHA_VIO,
                            edgecolor=C_INSET_VIO, linewidth=0.7, zorder=2)

    # ---- 箱线：竖向，离群点已由散点层承担故不重复绘制 ----
    ax_in.boxplot([v], positions=[IN_BOX_DX], widths=IN_BOX_W,
                  patch_artist=True, showfliers=False,
                  boxprops=dict(facecolor=C_BOX_FILL, edgecolor=C_EDGE,
                                linewidth=LW_BOX),
                  whiskerprops=dict(color=C_EDGE, linewidth=LW_BOX),
                  capprops=dict(color=C_EDGE, linewidth=LW_BOX),
                  medianprops=dict(color="#2f7d4f", linewidth=LW_MEDIAN),
                  zorder=3)

    # ---- 散点：竖直抖动，并固定一个可见的抖动幅度 ----
    span = float(v.max() - v.min()) if v.size else 1.0
    jit = IN_PT_JIT * (0.02 if span == 0.0 else 1.0)
    ax_in.scatter(IN_PT_DX + rng.uniform(-jit, jit, v.size), v,
                  s=5.0, color="#2f7d4f", alpha=ALPHA_POINT,
                  linewidths=0.0, zorder=4)

    # ---- 中位数数值标注：读误差方向的唯一直接线索 ----
    med = float(np.median(v))
    ax_in.text(IN_BOX_DX - IN_BOX_W * 0.5 - 0.02, med,
               "%.*f" % (METRIC_DECIMALS, med),
               fontsize=FS_INSET_ANNO, color=C_EDGE,
               ha="right", va="center", zorder=6)

    ax_in.set_xlim(IN_X_LEFT,
                   IN_VIO_DX + IN_VIO_W + 0.05 if with_violin
                   else IN_PT_DX + 0.12)
    m_lo, m_hi = float(v.min()), float(v.max())
    m_pad = (m_hi - m_lo) * 0.22 if m_hi > m_lo else 0.05
    ax_in.set_ylim(m_lo - m_pad, m_hi + m_pad)

    ax_in.set_xticks([])
    ax_in.tick_params(axis="y", labelsize=FS_INSET_TICK, length=2.2, width=0.6)
    ax_in.set_ylabel(LABEL_INSET_Y, fontsize=FS_INSET_LABEL, labelpad=1.5)

    # 内嵌图自带完整边框，与主图数据划清界线
    for side in ("top", "right", "bottom", "left"):
        ax_in.spines[side].set_visible(True)
        ax_in.spines[side].set_linewidth(0.7)

    return ax_in


def draw_panel(ax, panel, x_label, ylim):
    """绘制单个面板：双序列折线、指标块、内嵌误差分布图、图例。

    ylim 为最终的纵轴范围，已含底部空白带，由 plot_comparison 算定。
    """
    x = np.asarray(panel["x"], dtype=float)
    t = np.asarray(panel["true"], dtype=float)
    p = np.asarray(panel["pred"], dtype=float)

    # 横轴按实际取值范围标注，保留三位有效数字以适应小量级的轴
    ax.plot(x, t, marker=M_TRUE, markersize=MS_LINE, color=C_TRUE,
            linewidth=LW_LINE, label=LABEL_LEGEND_TRUE, zorder=4)
    ax.plot(x, p, marker=M_PRED, markersize=MS_LINE, color=C_PRED,
            linewidth=LW_LINE, label=LABEL_LEGEND_PRED, zorder=5)

    ax.set_ylim(ylim[0], ylim[1])

    ax.set_xlabel(x_label, fontsize=FS_AXIS)
    ax.set_ylabel(LABEL_Y, fontsize=FS_AXIS)
    ax.tick_params(labelsize=FS_TICK, length=3.0, width=0.7)
    ax.grid(True, axis="y", color=C_GRID, linewidth=0.6, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    ax.legend(loc="upper left", bbox_to_anchor=LEGEND_ANCHOR,
              fontsize=FS_LEGEND, frameon=False, handlelength=1.5,
              handletextpad=0.5, labelspacing=0.35, borderaxespad=0.0)

    if SHOW_METRICS:
        draw_metric_block(ax, compute_metrics(t, p))

    if SHOW_INSET:
        ax_in = ax.inset_axes(INSET_RECT)
        draw_inset_raincloud(ax_in, errors_of(panel))

    # 占位自检。折线穿过指标文字或内嵌图时给出告警，提示调整占位或增大
    # 纵轴底部空白带，不静默通过
    if CHECK_OVERLAP:
        for name, rect in (("指标块", METRIC_RECT), ("内嵌图", INSET_RECT)):
            if name == "内嵌图" and not SHOW_INSET:
                continue
            n_hit = rect_hits(ax, x, t, rect) + rect_hits(ax, x, p, rect)
            if n_hit > 0:
                print("     [告警] %s 与折线有 %d 处重叠，"
                      "请调大 Y_BOTTOM_EXTRA 或移动占位" % (name, n_hit))

    return ax


def plot_comparison(panels):
    """绘制单面板或多面板对照图，并按 Y_MODE 处理纵轴范围。"""
    n = len(panels)
    if n == 1:
        fig, axes = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT),
                                 facecolor="white")
        axes = np.atleast_1d(axes)
    else:
        fig, axes = plt.subplots(1, n, figsize=(FIG_WIDTH, FIG_HEIGHT),
                                 facecolor="white",
                                 gridspec_kw=dict(wspace=WSPACE_PANELS))
        axes = np.atleast_1d(axes)

    # 纵轴范围策略。auto 在跨度比过大时改为独立缩放，否则量级小的面板会被
    # 压成平线；但独立缩放会使读者无法跨面板比较绝对量级，故须在图注声明
    spans = []
    for d in panels:
        t = np.asarray(d["true"], dtype=float)
        p = np.asarray(d["pred"], dtype=float)
        spans.append(float(max(t.max(), p.max()) - min(t.min(), p.min())))
    ratio = max(spans) / max(min(spans), 1e-12)

    if Y_MODE == "independent":
        independent = True
    elif Y_MODE == "shared":
        independent = False
    else:
        independent = ratio > SHARE_SPAN_RATIO

    shared_y = None
    if not independent:
        lo = min(float(min(np.min(d["true"]), np.min(d["pred"]))) for d in panels)
        hi = max(float(max(np.max(d["true"]), np.max(d["pred"]))) for d in panels)
        shared_y = (lo, hi)
    elif n > 1:
        print("[提示] 各面板跨度比为 %.2f，已自动独立缩放纵轴。"
              "须在图注中说明各面板纵轴独立，否则会被误读为同一尺度。"
              % ratio)

    # 纵轴范围含两部分余量：上方供图例与折线回旋，下方为空白带。
    # 底部空白带用于安置指标块与内嵌图，缺少它折线会穿过二者
    ylims = []
    for i, d in enumerate(panels):
        if shared_y is not None:
            raw_lo, raw_hi = shared_y
        else:
            t = np.asarray(d["true"], dtype=float)
            p = np.asarray(d["pred"], dtype=float)
            raw_lo = float(min(t.min(), p.min()))
            raw_hi = float(max(t.max(), p.max()))
        sp = raw_hi - raw_lo
        ylims.append((raw_lo - sp * (Y_HEADROOM + Y_BOTTOM_EXTRA),
                      raw_hi + sp * Y_HEADROOM))

    for i, ax in enumerate(axes):
        if i >= n:
            ax.axis("off")
            continue
        label = PANEL_X_LABELS[i] if i < len(PANEL_X_LABELS) else "横轴"
        draw_panel(ax, panels[i], label, ylims[i])

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    panels = make_data()
    for i, d in enumerate(panels, start=1):
        m = compute_metrics(d["true"], d["pred"])
        print("     面板%d  误差中位数%+.3f  MAE%.3f  MAPE%.2f%%"
              % (i, float(np.median(errors_of(d))), m["MAE"], m["MAPE"]))

    fig = plot_comparison(panels)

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
