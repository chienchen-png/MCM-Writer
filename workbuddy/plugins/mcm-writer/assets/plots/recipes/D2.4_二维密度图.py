# -*- coding: utf-8 -*-
"""
D2.4 二维密度图

一张图回答一个问题：**两个连续变量的联合分布是什么形态**——密度集中在哪、
是否多峰、沿什么方向铺开、尾部往哪偏。

**两个形态，用 MODE 切换，共用同一套坐标、色带与色条。**

- `"kde"` 核密度等值线：对样本做核平滑后在网格上估密度，用等值线把密度分层
  填色。曲线形状连续、不依赖分箱边界，能直接给出**密度区域**（见下）。
- `"hexbin"` 六边形网格：把平面切成六边形，用颜色编码每格观测数。不做平滑，
  保留原始的疏密凹凸。

**两个形态的选择判据不是好看，是样本量与诉求。**

| 情形 | 取哪个 |
| :--- | :--- |
| 要看整体形状、多峰、密度区域 | 核密度等值线 |
| 样本量数千以上，或取值高度重复 | 六边形网格（线性复杂度，且计数稳定） |
| 样本量数百至二千 | 核密度等值线（网格在此量级下噪声大） |
| 要保留精细的凹凸，不允平滑抹掉 | 六边形网格 |
| 要与其他组对比轮廓（叠两套轮廓线） | 核密度等值线 |

**核密度等值线的两条独特能力，是六边形网格给不出的。**

1. **密度区域**。把网格按密度从高到低累加，累加质量达到某个比例处所对应的
   密度就是一个阈值；高于它的区域即「包含百分之多少样本的区域」。本图的分层
   默认按此设定，于是每条等值线都有一句可说的话——「这条线以内含五成样本」。
   六边形网格只能给计数，给不出这类区域。
2. **可叠加**。同一张图上叠两三组数据的轮廓线即可比较组间分布，而叠加两套
   六边形网格只会互相遮挡。

**核密度的三条局限，须在图注或正文交代。**

1. **带宽是主观的**。带宽过大掩盖多峰，过小则把抽样噪声画成假峰。`KDE_BW`
   给了调节口，默认取 Scott 经验法则；若结论对带宽敏感，须在稳健性里说明。
2. **样本量小则轮廓不可靠**。数百以下时等值线的边缘位置基本由带宽而非数据
   决定。
3. **核平滑会造出原数据没有的连续性**。若变量本身是离散取值（分级打分、整数
   计数），密度曲线会给出「取值为三与四之间的样本」这类不存在的印象，此时
   改用六边形网格。

**最外一条等值线之外是纸面白，那不是「无数据」。** 它只是低于所选的密度阈值。
默认阈值取到九成七的累计质量，故约百分之三的样本落在所有色带之外。这一点须在
图注写明，否则读者会以为图上缺了一块观测。

**与 D2.1 散点加边缘分布、D2.2 散点矩阵的分别。** 三者都看两变量的关系，场合
不同：D2.1 用透明度画散点、样本量在数百以内、每个观测都需单独辨认时用它；D2.2
一次扫查多个变量的两两关系；本图只处理一对变量，但能读出连续密度与区域范围。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import (LinearSegmentedColormap, ListedColormap,
                              Normalize, BoundaryNorm)
from matplotlib.cm import ScalarMappable


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D2.4_二维密度图.svg"
PREVIEW_NAME = "D2.4_二维密度图.png"

MODE = "kde"              # "kde"（核密度等值线）或 "hexbin"（六边形网格）

SEED = 42
N_OBS = 2200              # 观测数。核密度模式在数百以下不可靠；数千以上建议
                          # 改用六边形网格，见文件头的判据表

# 数据。替换为实际数据时把 X_VALUES 与 Y_VALUES 换成两列同长数组即可，
# 其余参数无须改动
X_VALUES = None
Y_VALUES = None

# 坐标显示范围按分位数裁切，剔除极端离群点。留 None 则取数据范围。
# 裁切在**数据层**做，不在视图层：只设 xlim 会把等值线或六边形切出硬直的边
CLIP_PCTL = (0.15, 99.85)

# 核密度模式的评估网格分辨率。它只是评估密度的网格，越细曲线越平滑但越慢
# （代价随样本量与网格数的乘积增长）。它与六边形网格数无关，两者不可共用一个值
N_KDE_GRID = 110

# 六边形模式（MODE 为 "hexbin" 时有效）

# 横向格数。**它必须按样本量定，不能与核密度的评估网格共用一个值**：六边形
# 网格是把观测摊到格子里数个数，格数过密则每格只剩一两个观测，色块稀疏得像
# 散点、完全不成密度图；格数过疏则看不出凹凸
#
# 留 None 则自动解算，使平均每格落四至五个观测。判据是：格数约等于
# 样本量除以零点八七再除以期望的每格观测数，再开方。零点八七是六边形铺满
# 平面的密度系数
HEX_GRIDSIZE = None
HEX_MEAN_PER_CELL = 4.5   # 自动解算时的期望每格观测数，宜在三至六之间
MINCNT = 2                # 计数低于此值的网格不绘制。取二而非一，是因为单观测
                          # 网格在主体之外形成一圈碎点，看上去像噪点不像信息
VMAX_PCTL = 99.0          # 计数上限取该分位数。计数通常长尾，取最大值会使绝大
                          # 多数网格挤在色带最低档、区分度尽失

# ---- 核密度参数（MODE 为 "kde" 时有效）----

# 带宽。None 取 Scott 经验法则；给数值则作为该法则的倍数，一点二表示放宽两成
# （更平滑、多峰更易被抹平），零点八表示收紧两成（更细碎、噪声更明显）。
# **带宽的影响很大，改动后须重新看一遍图**
KDE_BW = None

# 分层的定法。
#   "hdr"    按累计质量定：每条等值线以内的区域各含指定比例的样本，于是每条
#            线都有一句可说的话。默认，且是本图的特色
#   "linear" 按密度等距定：各层密度跨度相同，形状均匀，但每层含多少样本不定
LEVEL_MODE = "hdr"
HDR_PROBS = [0.25, 0.50, 0.75, 0.90, 0.97]   # 自内向外各层以内的累计质量
LINEAR_LEVELS = 7                              # "linear" 模式的层数

# 是否把密度归一化到峰值为一。归一化后色条读作「相对密度」，峰值为 1.00，
# 这个数在读者看来有含义；不归一化时色条的单位是「每单位面积的概率」，读者
# 无法解读，故默认为真
NORMALIZE_PEAK = True

SHOW_CONTOUR_LINE = True  # 是否在色带之间画细等值线。填色相邻时界限靠色差
                          # 区分，加一条细线可使相邻层的边界更明确

# ---- 六边形模式的其余参数已在上方与样本量相关处给出；此处无重复 ----

# ---- 色带（两个形态共用）----

# 低值浅、高值深的顺序色带。**编码密度的图不要用低值端最深的色带**（如 viridis）：
# 密度的直觉是「越密越重」，低值端最深会把稀疏区画成重色，与直觉相反；viridis
# 的高端又是亮黄、接近纸面，最密处反而不显眼。两端都不合适
COLOR_RAMP = ["#dce8f2", "#b8d0e6", "#8fb4d6", "#5f90c0", "#35659e", "#163f72"]
CMAP_MIN_CONTRAST = 1.35  # 色带端部与纸面的最低对比度
CBAR_LABEL = "相对密度"    # 归一化后的名称；不归一化时改为「概率密度」

LABEL_X = "年龄（岁）"
LABEL_Y = "消费金额（元）"

# ---- 版面 ----

PANEL_CM = 11.00          # 面板边长。二维密度图宜接近方形，使横纵坐标的量纲
                          # 在视觉上对等（二者量纲不同，等长只是视觉惯例）
LEFT_CM = 1.20            # 左缘留白，容纵轴刻度与纵轴标题
RIGHT_CM = 2.05           # 右缘留白，容色条、刻度标签与纵排的色条标题
TOP_CM = 0.35             # 顶部留白
BOTTOM_CM = 1.35          # 底部留白，容横轴刻度与横轴标题
CBAR_GAP_CM = 0.62        # 面板与色条之间的间隔，须容下刻度标签
CBAR_W_CM = 0.32          # 色条宽度

SHOW_GRID = False         # 是否叠加直角网格。密度图的信息在色块上，网格线压在
                          # 色块上会干扰读色，故默认关闭


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_CBAR = 7.0

C_AXIS = "#1f1f1f"
C_CONTOUR = "#ffffff"     # 层间细等值线的颜色。取白色，压在深色层上可辨，
                          # 压在浅色层上虽弱但不至于形成黑线

LW_AXIS = 0.8
LW_CONTOUR = 0.45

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
    base = LinearSegmentedColormap.from_list("dens", ramp, N=n)
    lo = 0.0
    white = (1.0, 1.0, 1.0)
    if contrast_ratio(base(0.0), white) < min_contrast:
        while lo < 0.6 and contrast_ratio(base(lo), white) < min_contrast:
            lo = min(lo + 0.01, 0.6)
    return ListedColormap(base(np.linspace(lo, 1.0, n))), lo


def make_data():
    """内置示例数据：三个高斯成分的混合，形成分叶的联合分布。

    取混合分布而非单一椭圆，是因为**多峰与分叶正是核密度等值线相对六边形
    网格的长处**：六边形网格在此样本量下会把中间的低密度鞍部画成一片噪声，
    而等值线能把它清楚地读出来。若只放一个椭圆，两个形态的差别看不出来。

    成分的参数模拟「年龄与消费金额」：年轻段消费低、中段消费高、年长段消费
    回落且离散度更大。
    """
    rng = np.random.default_rng(SEED)

    # (权重, 横轴中心, 纵轴中心, 横轴标准差, 纵轴标准差, 相关系数)
    mix = [
        (0.40, 23.5, 1350.0, 3.0, 300.0, 0.55),
        (0.38, 32.5, 2900.0, 4.2, 620.0, 0.66),
        (0.22, 43.0, 2250.0, 4.0, 820.0, -0.30),
    ]

    xs, ys = [], []
    for w, mx, my, sx, sy, rho in mix:
        n = max(int(round(N_OBS * w)), 1)
        cov = np.array([[sx * sx, rho * sx * sy], [rho * sx * sy, sy * sy]])
        pts = rng.multivariate_normal([mx, my], cov, size=n)
        xs.append(pts[:, 0])
        ys.append(pts[:, 1])

    x = np.concatenate(xs)
    y = np.concatenate(ys)
    # 消费金额不为负，截断到零以上；这一步也检验色带在图幅左下角的表现
    y = np.clip(y, 0.0, None)
    return x, y


def clip_extremes(x, y, pctl=CLIP_PCTL):
    """按分位数裁去极端离群点。裁切在数据层做，不在视图层。"""
    if not pctl:
        return x, y
    lo, hi = pctl
    mx = (x >= np.percentile(x, lo)) & (x <= np.percentile(x, hi))
    my = (y >= np.percentile(y, lo)) & (y <= np.percentile(y, hi))
    m = mx & my
    return x[m], y[m]


def kde_grid(x, y, n_grid=N_KDE_GRID, xr=None, yr=None, bw=None):
    """在网格上评估二维核密度，返回 (X, Y, Z)。

    依赖 scipy 的 gaussian_kde。代价随「样本量乘网格数」增长，故样本量上万时
    改用六边形网格模式（那种做法是线性的，见文件头的判据表）。坐标范围外扩一
    成再评估，使等值线不至于在边界处被硬切。
    """
    from scipy.stats import gaussian_kde

    xr = (float(x.min()), float(x.max())) if xr is None else xr
    yr = (float(y.min()), float(y.max())) if yr is None else yr
    px = (xr[1] - xr[0]) * 0.10
    py = (yr[1] - yr[0]) * 0.10
    gx = np.linspace(xr[0] - px, xr[1] + px, n_grid)
    gy = np.linspace(yr[0] - py, yr[1] + py, n_grid)
    X, Y = np.meshgrid(gx, gy)

    kde = gaussian_kde(np.vstack([x, y]), bw_method=bw)
    Z = kde(np.vstack([X.ravel(), Y.ravel()])).reshape(X.shape)
    return X, Y, Z


def hdr_levels(Z, probs, xr, yr):
    """按累计质量求出密度阈值，返回升序的层界。

    把网格按密度从高到低排序后逐格累加，累加质量（密度乘格面积）达到某个比例
    处所对应的那个密度值，就是「含该比例样本的区域」的边界。这使每条等值线都
    有一句可说的话：「这条线以内含五成样本」。

    这比按密度等距分层好，因为密度的分布是右偏的：等距分层的结果往往是内层极
    窄、外层极宽，而按质量分层各层的面积总体均衡，读者从外向内逐层收拢时能感觉
    到样本是如何集中的。
    """
    ny, nx = Z.shape
    dx = (xr[1] - xr[0]) / max(nx - 1, 1)
    dy = (yr[1] - yr[0]) / max(ny - 1, 1)
    cell = dx * dy

    v = np.sort(Z.ravel())[::-1]
    mass = np.cumsum(v) * cell
    total = mass[-1]
    if total <= 0.0:
        return [0.0]
    mass = mass / total

    lv = [float(v[min(int(np.searchsorted(mass, p)), v.size - 1)])
          for p in probs]
    # 去重并升序；重复的层界会让 contourf 报错
    lv = sorted(set(lv))
    return lv


def draw_kde(ax, x, y, cmap):
    """绘制核密度等值线，返回 (色条用的可映射对象, 层界, 密度峰值)。"""
    xr = (float(x.min()), float(x.max()))
    yr = (float(y.min()), float(y.max()))
    X, Y, Z = kde_grid(x, y, xr=xr, yr=yr, bw=KDE_BW)

    zmax = float(Z.max())
    if NORMALIZE_PEAK and zmax > 0.0:
        Z = Z / zmax
        zmax = 1.0

    if LEVEL_MODE == "hdr":
        levels = hdr_levels(Z, HDR_PROBS, (X.min(), X.max()),
                            (Y.min(), Y.max()))
    else:
        levels = list(np.linspace(zmax * 0.04, zmax, LINEAR_LEVELS))

    # 层界须严格递增，且落在 (0, 峰值] 之内，否则 contourf 报错。
    #
    # **下界不得补零。** 补了零则最浅一层从零起算，于是整张网格——包括密度
    # 实际为零的角落——都会被填上最浅的颜色，图面变成一大片底色，看上去像
    # 「到处都有观测」。不补零时，低于最低层界的区域不填色、留纸面白，轮廓
    # 才是轮廓。图注须说明：轮廓之外不是无数据，只是低于所选的密度阈值
    levels = sorted({float(v) for v in levels if 0.0 < float(v) <= zmax})
    if len(levels) < 1:
        levels = [zmax]
    if levels[-1] < zmax:
        levels.append(zmax)
    levels = sorted(set(levels))
    if len(levels) < 2:
        # 只有一层时无从分层，把峰值的四分之一加进去作下界
        levels = [zmax * 0.25, zmax]

    # **用 BoundaryNorm 做离散分档，不用连续色带。** 按质量分层的层界不等距
    # （实测 0.024 至 0.466 挤在色带的下半），若色带按值连续映射，色条会大半
    # 是浅色，与图上深浅各半的实际不符。离散分档让每一层各取色带上的一个色段，
    # 色条于是变成「一档一块」的图例，与图上的层一一对应
    norm = BoundaryNorm(levels, cmap.N)
    ax.contourf(X, Y, Z, levels=levels, cmap=cmap, norm=norm,
                antialiased=True, zorder=2)
    if SHOW_CONTOUR_LINE:
        # 只在内部层界画线：最外层是轮廓的边缘，自带色差，再画一条会是多余
        ax.contour(X, Y, Z, levels=levels[:-1], colors=C_CONTOUR,
                   linewidths=LW_CONTOUR, zorder=3)

    # 下界取最低层界而非零，使色条的最浅一档正对应图上最外的那个轮廓
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array(np.array([]))
    return sm, levels, zmax


def resolve_gridsize(n):
    """按样本量解算六边形网格的横向格数。

    六边形铺满平面时，g 列的网格约有零点八七乘 g 平方个格子。要求平均每格落
    m 个观测，即得 g 约等于根号下（n 除以零点八七 m）。

    格数不当的后果很直观：格数过密时每格只剩一两个观测，画面上是一堆稀疏的
    小色块，看上去像散点而不像密度图；过疏则整幅只剩几个大色块，凹凸全丢了。
    """
    g = int(round((n / (0.87 * max(HEX_MEAN_PER_CELL, 0.5))) ** 0.5))
    return max(min(g, 80), 6)


def draw_hexbin(ax, x, y, cmap):
    """绘制六边形网格，返回 (色条用的可映射对象, 计数上限, 实际格数)。"""
    gridsize = HEX_GRIDSIZE or resolve_gridsize(x.size)
    hb = ax.hexbin(x, y, gridsize=gridsize, mincnt=MINCNT, cmap=cmap,
                   linewidths=0.25, edgecolors="face", zorder=2)
    # 描边用面色、线宽取极细值：相邻六边形在抗锯齿下会露出一条细白缝，使网格
    # 看上去是一堆分开的色块；以面色描边即可把缝填掉，而不引入可见的边界线

    # 计数上限按分位数截断。取计数须先解掩码：低于 MINCNT 的网格被掩码标出，
    # 其底层数值是计数的填充值而非真实计数，直接送入分位函数会得到错误结果
    vmax = None
    counts = hb.get_array()
    if counts is not None and counts.size > 0:
        vals = counts.compressed() if hasattr(counts, "compressed") else counts
        vals = np.asarray(vals, dtype=float)
        vals = vals[np.isfinite(vals)]
        if vals.size > 0:
            vmax = float(np.percentile(vals, VMAX_PCTL))
            hb.set_clim(MINCNT, max(vmax, MINCNT + 1.0))

    sm = ScalarMappable(norm=Normalize(vmin=float(MINCNT),
                                       vmax=max(vmax or MINCNT + 1.0,
                                                MINCNT + 1.0)),
                        cmap=cmap)
    sm.set_array(np.array([]))
    return sm, vmax, gridsize


def style_axis(ax):
    """统一坐标轴外观。隐藏上右边框，默认不叠直角网格。"""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(labelsize=FS_TICK, length=3.0, width=0.7)
    if SHOW_GRID:
        ax.grid(True, color="#e8e8e8", linewidth=0.45, zorder=0)
        ax.set_axisbelow(True)


def plot_density(x, y):
    """绘制二维密度图，返回 (图对象, 色带浅端对比度, 统计信息)。"""
    fig_w = LEFT_CM + PANEL_CM + CBAR_GAP_CM + CBAR_W_CM + RIGHT_CM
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

    if MODE == "kde":
        sm, levels, zmax = draw_kde(ax, x, y, cmap)
        info = {"levels": levels, "zmax": zmax}
    else:
        sm, vmax, gridsize = draw_hexbin(ax, x, y, cmap)
        info = {"vmax": vmax, "gridsize": gridsize}

    # 坐标范围：核密度模式用外扩后的网格范围，六边形模式用数据范围。两者都
    # 略收一点，避免最外层被坐标区边框硬切
    if MODE == "kde":
        pad_x = (x.max() - x.min()) * 0.08
        pad_y = (y.max() - y.min()) * 0.10
    else:
        pad_x = (x.max() - x.min()) * 0.02
        pad_y = (y.max() - y.min()) * 0.02
    ax.set_xlim(x.min() - pad_x, x.max() + pad_x)
    ax.set_ylim(min(y.min() - pad_y, 0.0), y.max() + pad_y)

    style_axis(ax)
    ax.set_xlabel(LABEL_X, fontsize=FS_AXIS, labelpad=3.0)
    ax.set_ylabel(LABEL_Y, fontsize=FS_AXIS, labelpad=3.0)

    cbar = fig.colorbar(sm, cax=cax)
    cbar.set_label(CBAR_LABEL, fontsize=FS_CBAR, labelpad=4.0)
    if MODE == "kde":
        # 离散分档的色条自带不等宽的分段（层界不等距所致），刻度须落在层界上，
        # 读者才能把色阶与图上的各层对应起来
        ticks = info.get("levels") or None
        if ticks:
            cbar.set_ticks(ticks)
            fmt = "%.2f" if NORMALIZE_PEAK else "%.2e"
            cbar.ax.set_yticklabels([fmt % v for v in ticks])
    cbar.ax.tick_params(labelsize=FS_TICK, length=2.5, width=0.6)
    cbar.outline.set_linewidth(LW_AXIS)

    return fig, info, (fig_w, fig_h)


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    if X_VALUES is None or Y_VALUES is None:
        x, y = make_data()
    else:
        x = np.asarray(X_VALUES, dtype=float)
        y = np.asarray(Y_VALUES, dtype=float)

    n_raw = x.size
    x, y = clip_extremes(x, y)

    cmap, _ = build_cmap(COLOR_RAMP)
    c_lo = contrast_ratio(cmap(0.0), (1.0, 1.0, 1.0))

    fig, info, size = plot_density(x, y)

    print("     形态 %s，样本 %d 个（裁去极端值 %d 个）"
          % (MODE, x.size, n_raw - x.size))
    print("     整图 %.1f × %.1f 厘米，面板 %.1f 厘米"
          % (size[0], size[1], PANEL_CM))
    print("     色带浅端与纸面对比度 %.2f（阈值 %.2f）"
          % (c_lo, CMAP_MIN_CONTRAST))

    if MODE == "kde":
        print("     带宽 %s；分层按累计质量"
              % ("Scott 法则" if KDE_BW is None
                 else "Scott 法则的 %.2f 倍" % KDE_BW))
        print("     层界（相对密度）：%s"
              % "、".join("%.3f" % v for v in info["levels"]))
        print("     累计质量 %s -> 各层以内所含样本的比例"
              % "、".join("%.0f%%" % (p * 100) for p in HDR_PROBS))
        print("     峰值相对密度 %.3f" % info["zmax"])
        print("     注意：最外一条等值线之外约含 %.0f%% 的样本，画作纸面白，"
              "须在图注说明" % ((1.0 - max(HDR_PROBS)) * 100))
    else:
        print("     网格 %d 列（%s），最小计数 %d，计数上限取 %.0f 分位：%s"
              % (info["gridsize"],
                 "指定" if HEX_GRIDSIZE else "按样本量自动解算",
                 MINCNT, VMAX_PCTL,
                 "%.0f" % info["vmax"] if info["vmax"] else "未知"))
        print("     平均每格约 %.1f 个观测（期望 %.1f）"
              % (x.size / (0.87 * info["gridsize"] ** 2), HEX_MEAN_PER_CELL))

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
