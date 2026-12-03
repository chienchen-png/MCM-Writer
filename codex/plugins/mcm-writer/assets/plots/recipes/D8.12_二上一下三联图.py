# -*- coding: utf-8 -*-
"""
D8.12 二上一下三联图（格局加检验）

上排两幅面量图各自呈现一个变量的空间格局，下排一幅散点图检验两者的关系。

这一版式服务于一类特定的论证：**地图能呈现格局，但不能证明关联**。读者看到
两幅地图上的深色区域似乎重合，容易产生两者相关的印象，而这种印象往往不可靠。
故本版式的结构是先用地图引出直觉，再用散点与统计量把它按住。

三块面板的分工：

    A  变量一的格局。配色用色系甲
    B  变量二的格局。配色用色系乙，与 A 的色相区分以免混淆
    C  两者的散点关系，附拟合线与斜率的括号标准误

面板 A 与 B 用**不同色相**，是因为二者编码的是不同变量。若用同一色相，读者
会误以为两图属于同一套色阶。

面板 C 的斜率须同时给出标准误。只标显著性星号会让读者无法判断精度，给出
标准误则读者可自行复核。

运行方式：直接执行本脚本，无需任何外部数据文件。边界数据取自同目录
`_geo/`，来源为阿里云 DataV.GeoAtlas。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.cm import ScalarMappable
from matplotlib.gridspec import GridSpec

import mapclassify


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D8.12_二上一下三联图.svg"
PREVIEW_NAME = "D8.12_二上一下三联图.png"

GEO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_geo")

GEO_LEVEL = "province"
SEED = 42

# 绘制范围限定，取上级行政区划代码。置 None 则用文件中的全部单元
GEO_SUBSET = None

# 显示范围裁剪，取经纬度。南海岛礁会在图幅下方形成零散小点并把主体压小
BBOX_WGS84 = (73.0, 17.5, 135.5, 53.6)
SHOW_JD = False           # 是否绘制九段线，判据见 spec-map.md 第二节

# 零散部件的面积占比下限。省级数据中海南省含 133 个部件、浙江省 44 个，
# 最小部件面积占比低至千万分之一，在图上表现为零散小点。低于该占比的部件
# 在加载时剔除。阈值取万分之一，可去掉礁石而保留真实岛屿
MIN_PART_AREA_FRAC = 1e-4

# 两个变量的名称与配色。两图必须用不同色相，否则读者会混淆
VAR_A_NAME = "指标甲"
VAR_B_NAME = "指标乙"
CMAP_A = "Purples"
CMAP_B = "Oranges"

# 色阶的截取区间，取相对位置。顺序色带的浅端接近白色，与白底和缺失色都
# 难以区分，截去浅端一小段后最低档仍可辨识
CMAP_RANGE = (0.18, 1.00)

PANEL_TITLES = ["甲：指标甲的空间格局",
                "乙：指标乙的空间格局",
                "丙：两者的关系检验"]

LABEL_SLOPE = "斜率"

SCHEME = "quantiles"
K_BINS = 7

C_MISSING = "#ededed"
C_BORDER = "#333333"
LW_BORDER = 0.40
C_JD = "#333333"
LW_JD = 0.95
C_JD_ATTR = "JD"

MS_SCATTER = 5
ALPHA_SCATTER = 0.45
C_SCATTER = "#8a8a8a"
C_FIT = "#c2570c"
LW_FIT = 1.4
C_REF = "#808080"

SHOW_SLOPE = True         # 是否标注斜率与括号标准误
SHOW_REF_LINES = True     # 是否绘制两个变量的均值参考线

# 版式几何。上排两幅地图等宽并排，下排一幅散点图通栏
# 色条用图幅级绝对定位放在上下排之间的间隙，而不用 inset_axes 挂在坐标系上：
# 后者的位置随地图轮廓浮动，且地图下方的空白宽度不足以安放七个档位标签，
# 挤在一处无法辨读
FIG_WIDTH = 6.89          # 通栏
FIG_HEIGHT = 6.60
H_RATIOS = [1.00, 0.86]   # 上排与下排的高度比
WSPACE = 0.045            # 上排两图之间的间距
HSPACE = 0.155            # 上下排之间的间距，需容纳两条色条及其标签
MARGIN = dict(left=0.008, right=0.992, top=0.980, bottom=0.055)

# 色条占位，取图幅相对坐标，格式为左、下、宽、高。与两幅地图的横向位置对应
CBAR_W = 0.290
CBAR_H = 0.015
CBAR_BOTTOM = 0.468      # 落在上排地图与下排散点图之间的间隙内
CBAR_LEFT_A = MARGIN["left"] + 0.075
CBAR_LEFT_B = 0.512

FS_PANEL_TAG = 8.0        # 面板编号字号
PANEL_TAG_XY = (0.012, 0.985)


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0
FS_CBAR_TICK = 6.0

PROJ_AEA = ("+proj=aea +lat_1=25 +lat_2=47 +lat_0=0 +lon_0=105 "
            "+x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs")

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"


# ============================================================================
# 绘图函数区
# ============================================================================

def drop_tiny_parts(geom, min_frac=None):
    """剔除行政区内面积占比极小的部件。

    边界数据中多部件要素普遍存在且含大量海上礁石，这些部件在图上表现为零
    散小点，既无信息量又干扰主体。阈值相对该要素全部部件的面积总和而言，
    故不随行政区规模变化；真实岛屿的占比远高于阈值，不会被去掉。
    """
    min_frac = MIN_PART_AREA_FRAC if min_frac is None else min_frac
    if geom is None or geom.is_empty or geom.geom_type != "MultiPolygon":
        return geom

    parts = list(geom.geoms)
    if len(parts) <= 1:
        return geom

    areas = np.array([p.area for p in parts], dtype=float)
    total = float(areas.sum())
    if total <= 0.0:
        return geom

    keep = [p for p, a in zip(parts, areas) if a / total >= min_frac]
    if not keep:
        return max(parts, key=lambda p: p.area)
    if len(keep) == 1:
        return keep[0]

    from shapely.geometry import MultiPolygon
    return MultiPolygon(keep)


def load_geo(level=None, bbox=BBOX_WGS84):
    """加载边界数据，修复无效几何、按范围裁剪并投影。

    裁剪前必须修复无效几何。边界数据中约半数要素含自相交或重复顶点，直接
    裁剪会抛拓扑异常；对几何取零宽缓冲是通行修复手段，对有效几何无副作用。
    """
    import geopandas as gpd
    from shapely.geometry import box

    level = GEO_LEVEL if level is None else level
    path = os.path.join(GEO_DIR, {
        "province": "china_provinces.json",
        "city": "china_cities.json",
        "county": "china_districts.json",
    }[level])

    if not os.path.exists(path):
        raise FileNotFoundError("边界数据不存在：" + path)

    gdf = gpd.read_file(path)
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")

    if GEO_SUBSET:
        s = str(GEO_SUBSET)
        codes = gdf["adcode"].astype(str)
        if level == "province":
            keep = codes == s
        else:
            plen = 2 if s.endswith("0000") else (4 if s.endswith("00") else 6)
            if level == "city":
                plen = min(plen, 2)
            keep = codes.str[:plen] == s[:plen]
        gdf = gdf[keep].copy()

    if not gdf.geometry.is_valid.all():
        gdf = gdf.copy()
        gdf["geometry"] = gdf.geometry.buffer(0)

    if bbox is not None:
        gdf = gdf.clip(box(*bbox))
        gdf = gdf[~gdf.geometry.is_empty & gdf.geometry.notna()].copy()

    gdf = gdf.to_crs(PROJ_AEA)

    # 零件过滤在投影后做，面积比例才准确
    if MIN_PART_AREA_FRAC and MIN_PART_AREA_FRAC > 0:
        gdf = gdf.copy()
        gdf["geometry"] = [drop_tiny_parts(g) for g in gdf.geometry]

    return gdf


def split_jd(gdf):
    """把九段线要素与其余面要素分开。九段线须单独绘制且不参与填色。"""
    if "adchar" not in gdf.columns:
        return gdf, gdf.iloc[0:0]
    m = gdf["adchar"].astype(str) == C_JD_ATTR
    return gdf[~m].copy(), gdf[m].copy()


def make_values(gdf, kind="a", seed=SEED):
    """生成模拟的分区数值。

    变量甲与变量乙取不同的空间驱动方向，使两幅地图的格局既不完全重合也不
    毫无关系，从而让散点图呈现一个接近但不显著的关系，与原图的情形相符。
    """
    rng = np.random.default_rng(seed + (0 if kind == "a" else 11))

    # 坐标取外框中心而非几何代表点。代表性点对狭长形状位置会偏得较远，
    # 使模拟数据的空间格局显得突兀；外框中心更稳定
    b = gdf.geometry.bounds
    lon = ((b["minx"] + b["maxx"]) * 0.5).to_numpy()
    lat = ((b["miny"] + b["maxy"]) * 0.5).to_numpy()
    east = (lon - lon.min()) / max(lon.max() - lon.min(), 1.0)
    north = (lat - lat.min()) / max(lat.max() - lat.min(), 1.0)

    if kind == "a":
        base = 18.0 * np.exp(2.1 * east) * (0.85 + 0.30 * north)
    else:
        # 变量乙的驱动方向偏南北，与甲部分错开
        base = 16.0 * np.exp(1.55 * north + 0.55 * east)

    vals = base * rng.lognormal(0.0, 0.34, base.size)
    return dict(zip(gdf["name"].astype(str).tolist(), vals.tolist()))


def attach(gdf, value_by_name):
    """把数值挂接到地理数据上，匹配不上的单元留空并计入缺失。"""
    gdf = gdf.copy()
    names = gdf["name"].astype(str)
    gdf["_value"] = [value_by_name.get(n, np.nan) for n in names]
    return gdf


def classify(values, scheme=None, k=None):
    """分箱并返回档边界。分箱而非连续色带，使读者能读出各档的数值区间。"""
    scheme = SCHEME if scheme is None else scheme
    k = K_BINS if k is None else k

    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if v.size == 0:
        raise ValueError("无有效数值可分箱")
    if np.unique(v).size <= 1:
        lo = float(v.min())
        return np.array([lo, lo + 1.0])

    kk = int(min(k, max(np.unique(v).size - 1, 1)))
    if scheme == "natural_breaks":
        cl = mapclassify.NaturalBreaks(v, k=kk)
    elif scheme == "equal_interval":
        cl = mapclassify.EqualInterval(v, k=kk)
    else:
        cl = mapclassify.Quantiles(v, k=kk)

    bounds = np.concatenate([[float(v.min())],
                             np.asarray(cl.bins, dtype=float)])
    bounds = np.unique(bounds)
    if bounds.size < 2:
        bounds = np.array([float(v.min()), float(v.max()) + 1e-9])
    return bounds


def fmt_ticks(bounds):
    """色条刻度标签取各档上界，标签数与档数一致。"""
    return ["%.1f" % b for b in bounds[1:]]


def draw_map_panel(ax, gdf, jd, cmap_name, tag, title, bounds):
    """绘制一幅面量图面板，返回配色对象。

    行政区界线用黑色系而非白色：白色界线在浅色填色下几乎不可见，且会在单元
    之间造成像间隙，使地图显得空。
    """
    n_bins = len(bounds) - 1
    base = plt.get_cmap(cmap_name)
    lo, hi = CMAP_RANGE
    if not (0.0 <= lo < hi <= 1.0):
        lo, hi = 0.0, 1.0
    cmap = ListedColormap(base(np.linspace(lo, hi, max(n_bins, 1))),
                          name="%s_trunc" % cmap_name)
    norm = BoundaryNorm(bounds, ncolors=n_bins, clip=True)

    valid = gdf[np.isfinite(gdf["_value"])]
    missing = gdf[~np.isfinite(gdf["_value"])]

    if len(missing):
        missing.plot(ax=ax, color=C_MISSING, edgecolor=C_BORDER,
                     linewidth=LW_BORDER, zorder=1)
    if len(valid):
        valid.plot(ax=ax, column="_value", cmap=cmap, norm=norm,
                   edgecolor=C_BORDER, linewidth=LW_BORDER, zorder=2)
    if SHOW_JD and len(jd):
        jd.plot(ax=ax, facecolor="none", edgecolor=C_JD,
                linewidth=LW_JD, zorder=6)

    ax.set_axis_off()
    ax.set_aspect("equal")

    # 面板编号与标题置于坐标区上方，与地图轮廓不争空间
    ax.text(0.0, 1.020, tag, transform=ax.transAxes,
            fontsize=FS_PANEL_TAG, fontweight="bold", color="#1f1f1f",
            ha="left", va="bottom", zorder=9)
    ax.text(0.055, 1.020, title, transform=ax.transAxes,
            fontsize=FS_ANNO, color="#1f1f1f",
            ha="left", va="bottom", zorder=9)

    sm = ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    return sm


def draw_scatter_panel(ax, xa, xb, names_a, names_b):
    """绘制散点检验面板，附拟合线与斜率的括号标准误。

    两幅地图的深色区域在视觉上重合时，读者易误认为两者相关。本面板的作用
    是用统计量把这层印象按住，故斜率必须与标准误并列给出，而不能只标星号。
    """
    ax.scatter(xa, xb, s=MS_SCATTER, color=C_SCATTER,
               alpha=ALPHA_SCATTER, linewidths=0.0, zorder=3)

    if SHOW_REF_LINES:
        ax.axhline(float(np.mean(xb)), color=C_REF, linestyle=(0, (2, 2)),
                   linewidth=0.7, zorder=2)
        ax.axvline(float(np.mean(xa)), color=C_REF, linestyle=(0, (2, 2)),
                   linewidth=0.7, zorder=2)

    # 最小二乘拟合。斜率的标准误按残差自由度计算
    n = xa.size
    A = np.column_stack([np.ones(n), xa])
    coef, *_ = np.linalg.lstsq(A, xb, rcond=None)
    resid = xb - A @ coef
    dof = max(n - 2, 1)
    s2 = float(resid @ resid) / dof
    cov = s2 * np.linalg.inv(A.T @ A)
    se_slope = float(np.sqrt(max(cov[1, 1], 0.0)))

    xs = np.linspace(float(xa.min()), float(xa.max()), 60)
    ax.plot(xs, coef[0] + coef[1] * xs, color=C_FIT,
            linewidth=LW_FIT, zorder=4)

    if SHOW_SLOPE:
        txt = "%s：%.2f\n（%.2f）" % (LABEL_SLOPE, coef[1], se_slope)
        ax.text(0.975, 0.945, txt, transform=ax.transAxes,
                fontsize=FS_ANNO, color=C_FIT, fontweight="bold",
                ha="right", va="top", linespacing=1.35, zorder=9)

    ax.set_xlabel(VAR_A_NAME, fontsize=FS_AXIS)
    ax.set_ylabel(VAR_B_NAME, fontsize=FS_AXIS)
    ax.tick_params(labelsize=FS_TICK, length=3.0, width=0.7)
    ax.grid(True, color="#ececec", linewidth=0.55, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    # 面板编号置于坐标区内左上角。不用坐标区外上方，因为该处已被色条占用
    ax.text(0.008, 0.978, "丙", transform=ax.transAxes,
            fontsize=FS_PANEL_TAG, fontweight="bold", color="#1f1f1f",
            ha="left", va="top", zorder=9)

    return coef, se_slope


def plot_composite(gdf, jd, vals_a, vals_b):
    """组装三联图。上排两幅地图等宽并排，下排一幅散点图通栏。"""
    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    gs = GridSpec(2, 2, figure=fig, height_ratios=H_RATIOS,
                  wspace=WSPACE, hspace=HSPACE,
                  left=MARGIN["left"], right=MARGIN["right"],
                  top=MARGIN["top"], bottom=MARGIN["bottom"])

    g_a = attach(gdf, vals_a)
    g_b = attach(gdf, vals_b)

    bounds_a = classify(g_a["_value"].to_numpy(dtype=float))
    bounds_b = classify(g_b["_value"].to_numpy(dtype=float))

    ax_a = fig.add_subplot(gs[0, 0])
    sm_a = draw_map_panel(ax_a, g_a, jd, CMAP_A, "甲", PANEL_TITLES[0][2:],
                          bounds_a)

    ax_b = fig.add_subplot(gs[0, 1])
    sm_b = draw_map_panel(ax_b, g_b, jd, CMAP_B, "乙", PANEL_TITLES[1][2:],
                          bounds_b)

    # 取两幅地图都有数值的单元做散点，保证点对点对应
    m = np.isfinite(g_a["_value"]) & np.isfinite(g_b["_value"])
    xa = g_a.loc[m, "_value"].to_numpy(dtype=float)
    xb = g_b.loc[m, "_value"].to_numpy(dtype=float)

    ax_c = fig.add_subplot(gs[1, :])
    coef, se = draw_scatter_panel(ax_c, xa, xb, None, None)

    # 色条在其余坐标区之后创建。后创建的坐标区绘制在上层，其白色底板会盖住
    # 先创建者的刻度文字，故色条必须最后创建，否则标签会整片消失
    for sm, bounds, left, label in ((sm_a, bounds_a, CBAR_LEFT_A, VAR_A_NAME),
                                    (sm_b, bounds_b, CBAR_LEFT_B, VAR_B_NAME)):
        cax = fig.add_axes([left, CBAR_BOTTOM, CBAR_W, CBAR_H])
        cax.set_zorder(20)
        cbar = fig.colorbar(sm, cax=cax, orientation="horizontal",
                            ticks=bounds[1:])
        cbar.ax.set_xticklabels(fmt_ticks(bounds))
        cbar.ax.tick_params(labelsize=FS_CBAR_TICK, length=1.8,
                            width=0.5, pad=1.2)
        cbar.outline.set_linewidth(0.5)
        cbar.set_label(label, fontsize=FS_ANNO, labelpad=1.5)

    print("     面板甲乙：单元 %d，分箱各 %d 档"
          % (int(m.sum()), len(bounds_a) - 1))
    print("     面板丙：斜率 %.3f（标准误 %.3f），t 值 %.2f"
          % (coef[1], se, coef[1] / se if se > 0 else float("nan")))
    if se > 0 and abs(coef[1] / se) < 1.96:
        print("     [提示] 斜率不显著（t 绝对值小于 1.96）。本版式的用意正是"
              "以散点检验按住地图造成的视觉印象，此处结论为两者无关")

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    gdf = load_geo()
    data, jd = split_jd(gdf)

    vals_a = make_values(data, "a")
    vals_b = make_values(data, "b")

    fig = plot_composite(data, jd, vals_a, vals_b)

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
