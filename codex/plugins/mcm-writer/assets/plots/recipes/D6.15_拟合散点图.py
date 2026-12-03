# -*- coding: utf-8 -*-
"""
D6.15 拟合散点图

横轴为实测值、纵轴为预测值，点按**绝对误差**着色，叠一条一比一参考线与两条容差
带线，并在空白角给出该模型的 R 方、均方根误差与平均绝对误差。

**与 D2.4 二维密度图的分别。** 两者都用散点呈现两个变量的关系，问的问题不同：D2.4 问「两个自然变量
之间是什么关系、样本聚在哪里」，没有基准可言，点是密度的载体、不指向个别观测；
本图问「模型把实测值复原得多准」，基准是一比一参考线，点是逐观测的、须能辨认个别
偏离最狠的样本。

**与 D2.1 散点加边缘分布、D6.14 真值与预测值对照图的分别。** 三者同属「模型复原得
准不准」这一类论证，旁证手段不同：D2.1 加边缘分布，看两个变量各自的分布；D6.14 用
有序横轴的双序列折线，看逐个观测的先后对照；本图用误差着色与容差带，在一张图里
同时交代整体精度与个别离群。

**面板必须方形。** 一比一参考线是判断偏离的基准，只有横纵轴等比例时它才是四十五度。
画成矩形后对角线倾斜，读者无法凭目测判断一个点偏离得算多还是算少，容差带也跟着
失去意义。

**多模型比较的做法。** 比较若干模型的拟合优度时，**为每个模型各出一张本图并列**，
或改用 D4.2 系数点阵图。不要把多个模型塞进同一个面板、也不要各面板各配一条色条：
各自归一化后每个面板的深浅分布都会变得相似，模型之间的精度差异被抹平——而「哪个
模型更好」恰恰是并列的目的。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.lines import Line2D


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.15_拟合散点图.svg"
PREVIEW_NAME = "D6.15_拟合散点图.png"

SEED = 42

MODEL_NAME = "随机森林"

N_TRAIN = 260             # 训练集观测数
N_TEST = 130              # 测试集观测数
NOISE_FRAC = 0.118        # 噪声幅度，为噪声标准差与实测值均值之比。数值越大
                          # 拟合越差，点铺得越开
TRUE_MEAN = 60.0          # 实测值的均值，模拟价格、规模一类正值变量
TRUE_SD = 24.0            # 实测值的标准差。取值使数据铺满方形面板，过小则点
                          # 挤在一角、画布大半空置
TRUE_CLIP = (6.0, 148.0)  # 实测值的截断范围

SHOW_TRAIN = True         # 是否绘制训练集。训练集与测试集并画可看出过拟合：
                          # 训练点系统性贴近参考线而测试点散开，即为过拟合的
                          # 表征。只关心样本外精度时置 False，图只剩一类点

# ---- 误差着色 ----

# 深色顺序色带：误差小的点取中度深蓝，误差大的点趋近墨黑。**深色在此不只为好看**：
# 本图的点是主信息，浅色点在白底上对比不足、缩小后看不见；深色点即便缩小仍清楚。
# 且色带的两端亮度差足够大，转灰度后仍能分出误差档次
#
# 把本表改成单个色值（如 ["#1f3550"]），点即变为单色，误差不再编码。仅当读者不
# 需要看误差分布、只关心整体贴合程度时这么做
COLOR_RAMP = ["#6f8ca8", "#4d6f92", "#325176", "#1d3452", "#0d1b2c"]
CMAP_MIN_CONTRAST = 1.35  # 色带端部与纸面的最低对比度
VMAX_PCTL = 97.0          # 误差上限取该分位数。误差分布右偏，取最大值会使绝大
                          # 多数点挤在最低档、颜色几乎无变化。截断后色条的顶端
                          # 表示「不低于该值」而非最大值
CBAR_LABEL = "绝对误差"

# ---- 参考线与容差带 ----

TOL_FRAC = 0.12           # 容差带相对数据跨度的比例，带内视为可接受偏离
DRAW_BAND = True

# ---- 指标框 ----

SHOW_METRICS = True
METRICS_POS = (0.045, 0.955)   # 相对坐标区的 (横向, 纵向)，纵向自下而上。对角
                               # 散点的左上与右下天然稀疏，故取左上
METRICS_PAD = 0.42             # 文字块内边距，单位为字号倍数
CHECK_COLLISION = True         # 指标框是否压住数据点的自检

LABEL_X = "实测值"
LABEL_Y = "预测值"

# ---- 版面 ----

PANEL_CM = 9.60           # 方形面板边长。单图按「中宽」设定；改 13.0 即为通栏
LEFT_CM = 1.05            # 左缘留白，容纵轴刻度与纵轴标题
RIGHT_CM = 1.45           # 右缘留白，容色条及其刻度与标题
TOP_CM = 0.75             # 顶部留白，容图例
BOTTOM_CM = 1.35          # 底部留白，容横轴刻度与横轴标题
CBAR_GAP_CM = 0.62        # 面板与色条之间的间隔，须容下刻度标签
CBAR_W_CM = 0.30          # 色条宽度

SHOW_GRID = False         # 是否叠加直角网格。参考线与容差带已给出位置参照


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0
FS_CBAR = 7.0
FS_LEGEND = 7.0

C_REF = "#303030"         # 一比一参考线
C_BAND = "#8a8a8a"        # 容差带线。取中灰，与深色点、黑色参考线都区分得开
C_AXIS = "#1f1f1f"
C_BOX_BG = "#ffffff"

LW_AXIS = 0.8
LW_REF = 1.15
LW_BAND = 0.85

MS_TRAIN = 9.0            # 训练点大小，单位为平方磅
MS_TEST = 20.0            # 测试点略大，使两类在同色下仍可分辨
LW_PT_EDGE = 0.40

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 工具函数区
# ============================================================================

def srgb_to_linear(c):
    """把 sRGB 通道值转为线性值，通道取值在零至一之间。"""
    c = np.asarray(c, dtype=float)
    return np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rel_luminance(rgb):
    """相对亮度。先做通道的伽马逆变换，再按感知权重加权。"""
    c = srgb_to_linear(np.asarray(rgb, dtype=float)[..., :3])
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def contrast_ratio(rgb_a, rgb_b):
    """两色的对比度，取值自一至二十一。"""
    la = float(rel_luminance(rgb_a))
    lb = float(rel_luminance(rgb_b))
    hi, lo = (la, lb) if la >= lb else (lb, la)
    return (hi + 0.05) / (lo + 0.05)


def build_cmap(ramp, min_contrast=CMAP_MIN_CONTRAST, n=256):
    """由色值表建色带，并把与纸面对比度不足的浅端截掉。

    按对比度截取，不取固定比例：同一比例在不同色带上结果差异很大。
    """
    base = LinearSegmentedColormap.from_list("err", ramp, N=n)
    lo = 0.0
    white = (1.0, 1.0, 1.0)
    if contrast_ratio(base(0.0), white) < min_contrast:
        while lo < 0.6 and contrast_ratio(base(lo), white) < min_contrast:
            lo = min(lo + 0.01, 0.6)
    return ListedColormap(base(np.linspace(lo, 1.0, n))), lo


def make_data():
    """内置示例数据：一个模型的实测值与预测值。

    噪声幅度取「噪声标准差与实测值均值之比」，并令其随实测值同比放大，使误差在
    图上呈现为随实测值张开的楔形带而非等宽带。真实回归的残差多为此形态。
    训练集的噪声取测试集的六成，以复现过拟合在图上应有的样子。
    """
    rng = np.random.default_rng(SEED)

    y_true = np.clip(rng.normal(TRUE_MEAN, TRUE_SD, size=N_TRAIN + N_TEST),
                     TRUE_CLIP[0], TRUE_CLIP[1])

    # 六成随实测值同比、四成固定，低值段的相对误差因此更大，楔形由此而来
    scale = NOISE_FRAC * (0.60 * y_true + 0.40 * TRUE_MEAN)
    tr = y_true[:N_TRAIN] + rng.normal(0.0, scale[:N_TRAIN] * 0.60)
    te = y_true[N_TRAIN:] + rng.normal(0.0, scale[N_TRAIN:])

    return {"y_true_train": y_true[:N_TRAIN], "y_pred_train": tr,
            "y_true_test": y_true[N_TRAIN:], "y_pred_test": te}


def metrics(y_true, y_pred):
    """返回 (R 方, 均方根误差, 平均绝对误差)。"""
    yt = np.asarray(y_true, dtype=float)
    resid = np.asarray(y_pred, dtype=float) - yt
    ss_res = float((resid * resid).sum())
    ss_tot = float(((yt - yt.mean()) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    return r2, float(np.sqrt((resid * resid).mean())), float(np.abs(resid).mean())


def style_axis(ax):
    """统一坐标轴外观。隐藏上右边框，默认不叠直角网格。"""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(labelsize=FS_TICK, length=3.0, width=0.7)
    if SHOW_GRID:
        ax.grid(True, color="#e8e8e8", linewidth=0.45, zorder=0)
        ax.set_axisbelow(True)


def draw_refs(ax, lo, hi, tol):
    """绘制一比一参考线与容差带的上下界。

    参考线用实线，容差界用**短虚线**。按 `spec-academic.md` 第四节第 15 条，数值
    参考线用短虚线、事件标记线用长虚线，此处两条容差界都是数值基准，故取短虚线。
    """
    ax.plot([lo, hi], [lo, hi], color=C_REF, linewidth=LW_REF,
            zorder=3, solid_capstyle="butt")
    if DRAW_BAND:
        for sign in (1.0, -1.0):
            ax.plot([lo, hi], [lo + sign * tol, hi + sign * tol],
                    color=C_BAND, linewidth=LW_BAND, linestyle=(0, (2, 2)),
                    zorder=3, solid_capstyle="butt")


def draw_metrics(ax, r2, rmse, mae):
    """在数据稀疏角绘制指标框，返回文字对象表以供自检。

    字号取标注字号与轴标题字号的较小者：`spec-academic.md` 第九节 9.7 要求指标块
    的字号不得超过轴标题。
    """
    if not SHOW_METRICS:
        return []
    fs = min(FS_ANNO, FS_AXIS)
    text = "R² = %.3f\nRMSE = %.2f\nMAE = %.2f" % (r2, rmse, mae)
    t = ax.text(METRICS_POS[0], METRICS_POS[1], text,
                transform=ax.transAxes, fontsize=fs, color=C_AXIS,
                ha="left", va="top", zorder=9, linespacing=1.35,
                bbox=dict(boxstyle="round,pad=%s" % METRICS_PAD,
                          facecolor=C_BOX_BG, edgecolor="none", alpha=0.86))
    return [t]


def box_hits(fig, ax, texts, xy):
    """统计落在指标框内的数据点数。

    文字块按有宽高的矩形处理，宽高由渲染后的实际范围取得。有任一点落在矩形内，
    说明该角落并不稀疏，须换角或扩大坐标范围。缩小的预览图上很难看出压点，故做
    成自检。
    """
    if not CHECK_COLLISION or not texts or xy.size == 0:
        return 0
    fig.canvas.draw()
    bb = texts[0].get_window_extent(renderer=fig.canvas.get_renderer())
    inv = ax.transData.inverted()
    pad_px = METRICS_PAD * FS_ANNO
    corners = inv.transform([(bb.x0 - pad_px, bb.y0 - pad_px),
                             (bb.x1 + pad_px, bb.y1 + pad_px)])
    xs = sorted(corners[:, 0])
    ys = sorted(corners[:, 1])
    inside = ((xy[:, 0] >= xs[0]) & (xy[:, 0] <= xs[1])
              & (xy[:, 1] >= ys[0]) & (xy[:, 1] <= ys[1]))
    return int(inside.sum())


def plot_fit(d):
    """绘制拟合散点图，返回 (图对象, 坐标范围, 色阶上限, 指标表, 压点数)。"""
    fig_w = (LEFT_CM + PANEL_CM + CBAR_GAP_CM + CBAR_W_CM + RIGHT_CM)
    fig_h = TOP_CM + PANEL_CM + BOTTOM_CM

    cmap, _ = build_cmap(COLOR_RAMP)
    fig = plt.figure(figsize=(fig_w / 2.54, fig_h / 2.54), facecolor="white")

    gs = fig.add_gridspec(1, 2,
                          width_ratios=[PANEL_CM, CBAR_W_CM],
                          left=LEFT_CM / fig_w,
                          right=1.0 - RIGHT_CM / fig_w,
                          top=1.0 - TOP_CM / fig_h,
                          bottom=BOTTOM_CM / fig_h,
                          wspace=CBAR_GAP_CM / PANEL_CM)
    ax = fig.add_subplot(gs[0, 0])
    cax = fig.add_subplot(gs[0, 1])

    # 坐标范围：实测值与预测值合起来取，四周留一成余量。余量兼作指标框所需的
    # 空白带，若取满数据范围，指标框就只能压在点上
    all_v = np.concatenate([d["y_true_train"], d["y_true_test"]])
    pred_v = np.concatenate([d["y_pred_train"], d["y_pred_test"]])
    d_lo = float(min(all_v.min(), pred_v.min()))
    d_hi = float(max(all_v.max(), pred_v.max()))
    span = d_hi - d_lo
    lo, hi = d_lo - span * 0.10, d_hi + span * 0.10
    tol = span * TOL_FRAC

    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    # 面板本已是方形，此处再声明一次等比例，保证对角线严格为四十五度
    ax.set_aspect("equal", adjustable="box")

    draw_refs(ax, lo, hi, tol)

    # 误差上限按分位数截断，色条的顶端因此表示「不低于该值」
    errs = [np.abs(d["y_pred_test"] - d["y_true_test"])]
    if SHOW_TRAIN:
        errs.append(np.abs(d["y_pred_train"] - d["y_true_train"]))
    err_all = np.concatenate(errs)
    vmax = float(np.percentile(err_all, VMAX_PCTL))
    norm = Normalize(vmin=0.0, vmax=max(vmax, 1e-9))

    # 绘制次序：训练集在下、测试集在上。测试集是关注的焦点，且其点略大，
    # 置上可避免被密集的训练点遮住
    if SHOW_TRAIN:
        ax.scatter(d["y_true_train"], d["y_pred_train"],
                   c=np.abs(d["y_pred_train"] - d["y_true_train"]),
                   cmap=cmap, norm=norm, marker="o", s=MS_TRAIN,
                   linewidths=LW_PT_EDGE, edgecolors="#ffffff",
                   alpha=0.85, zorder=5)
    ax.scatter(d["y_true_test"], d["y_pred_test"],
               c=np.abs(d["y_pred_test"] - d["y_true_test"]),
               cmap=cmap, norm=norm, marker="^", s=MS_TEST,
               linewidths=LW_PT_EDGE, edgecolors="#ffffff", zorder=6)

    r2, rmse, mae = metrics(d["y_true_test"], d["y_pred_test"])
    style_axis(ax)
    ax.set_xlabel(LABEL_X, fontsize=FS_AXIS, labelpad=3.0)
    ax.set_ylabel(LABEL_Y, fontsize=FS_AXIS, labelpad=3.0)
    texts = draw_metrics(ax, r2, rmse, mae)

    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array(np.array([]))
    cbar = fig.colorbar(sm, cax=cax)
    cbar.set_label(CBAR_LABEL, fontsize=FS_CBAR)
    cbar.ax.tick_params(labelsize=FS_TICK, length=2.5, width=0.6)
    cbar.outline.set_linewidth(LW_AXIS)

    # 图例置于面板上方。样本点用中间档的色值示意，不取色带端点，避免读者误以为
    # 图例的颜色代表某个具体误差值
    handles = []
    mid_c = COLOR_RAMP[len(COLOR_RAMP) // 2]
    if SHOW_TRAIN:
        handles.append(Line2D([], [], marker="o", linestyle="none",
                              markersize=4.0, markerfacecolor=mid_c,
                              markeredgecolor="#ffffff", markeredgewidth=0.4,
                              label="训练集"))
    handles.append(Line2D([], [], marker="^", linestyle="none",
                          markersize=5.2, markerfacecolor=mid_c,
                          markeredgecolor="#ffffff", markeredgewidth=0.4,
                          label="测试集"))
    handles.append(Line2D([], [], linestyle="-", color=C_REF,
                          linewidth=LW_REF, label="一比一参考线"))
    if DRAW_BAND:
        handles.append(Line2D([], [], linestyle=(0, (2, 2)), color=C_BAND,
                              linewidth=LW_BAND,
                              label="容差带 ±%.0f%%" % (TOL_FRAC * 100)))
    ax.legend(handles=handles, loc="lower center",
              bbox_to_anchor=(0.5, 1.005), ncol=len(handles), frameon=False,
              fontsize=FS_LEGEND, handlelength=1.3, handletextpad=0.45,
              columnspacing=1.5, borderpad=0.0, borderaxespad=0.0)

    xy = np.column_stack([d["y_true_test"], d["y_pred_test"]])
    if SHOW_TRAIN:
        xy = np.vstack([xy, np.column_stack([d["y_true_train"],
                                             d["y_pred_train"]])])
    hits = box_hits(fig, ax, texts, xy)

    return fig, (lo, hi), vmax, (r2, rmse, mae), hits, (fig_w, fig_h)


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    d = make_data()

    cmap, _ = build_cmap(COLOR_RAMP)
    c_lo = contrast_ratio(cmap(0.0), (1.0, 1.0, 1.0))

    fig, rng, vmax, met, hits, size = plot_fit(d)

    print("     模型 %s，训练 %d 个、测试 %d 个观测"
          % (MODEL_NAME, d["y_true_train"].size, d["y_true_test"].size))
    print("     整图 %.1f × %.1f 厘米，方形面板 %.1f 厘米见方"
          % (size[0], size[1], PANEL_CM))
    print("     坐标范围 %.1f 至 %.1f，容差带 ±%.1f"
          % (rng[0], rng[1], (rng[1] - rng[0]) * TOL_FRAC))
    print("     误差上限取 %.0f 分位：%.2f（色条顶端表示不低于该值）"
          % (VMAX_PCTL, vmax))
    print("     色带 %d 档，浅端与纸面对比度 %.2f（阈值 %.2f）"
          % (len(COLOR_RAMP), c_lo, CMAP_MIN_CONTRAST))
    print("     测试集指标：R² %.3f，RMSE %.2f，MAE %.2f"
          % (met[0], met[1], met[2]))
    if hits:
        print("     [注意] 指标框压住 %d 个数据点，请把 METRICS_POS 改到右下角"
              % hits)
    elif SHOW_METRICS:
        print("     指标框自检：未压住任何数据点")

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
