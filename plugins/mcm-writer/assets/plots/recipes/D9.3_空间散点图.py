# -*- coding: utf-8 -*-
"""
D9.3 空间散点图

按经纬度绘制个体点位，用于展示个体的地理分布。可叠加行政区划底图或按
坐标网格汇总后填色。

与 D9.1 面量图的区别在数据形态：面量图的数据单位是**行政区**（每区一个
值），本图的数据单位是**个体**（每点一个观测）。若手头的数据是逐条记录
而非分区汇总，用本图；若已按行政区汇总，用 D9.1。

三档密度呈现方式，由 DENSITY_MODE 决定：

    scatter  逐点绘制。点数少于约两千时适用，能看清每个个体
    hexbin   六边形网格计数。点数多时适用，避免过绘制
    kde      核密度等值。强调分布形态而非个体位置

行政区底图由 BASEMAP 控制，可叠加可省。叠加时用浅灰面与黑色细界，只为
提供方位参照，不与点位争夺注意力。

运行方式：直接执行本脚本，无需任何外部数据文件。边界数据取自同目录
`_geo/`，来源为阿里云 DataV.GeoAtlas。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D9.3_空间散点图.svg"
PREVIEW_NAME = "D9.3_空间散点图.png"

GEO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_geo")

# 点位数据的粒度标签，仅用于输出提示与文件命名
POINT_LEVEL = "city"      # 点位所在层级，取 address、city 或 province

N_POINTS = 900            # 个体数
SEED = 42

# 密度呈现方式，取 scatter、hexbin 或 kde
DENSITY_MODE = "scatter"

# 底图。取 province、city、county 或 None
# 叠底图的作用是提供方位参照，故底图用浅灰、界线用细黑，不参与数值编码
# 三级均有全国数据，不需再下载
BASEMAP = "province"

# 底图的绘制范围限定，取上级行政区划代码。置 None 则用全部单元
# 例：底图取市级且只看广东时填 "440000"
BASEMAP_SUBSET = None

# 显示范围裁剪，取经纬度，格式为左、下、右、上。置 None 则不裁
BBOX_WGS84 = (73.0, 17.5, 135.5, 53.6)

# 点位取值。除经纬度外的第三列，用于点色。None 时不按值着色
VALUE_LABEL = "企业数"
CBAR_LABEL = "企业数"

SHOW_CBAR = True
SHOW_METRICS = True
# 指标块置右下角右对齐。地图右下常有台湾或海南，故指标块只保留三行，
# 控制高度以免与其重叠；经纬度范围对读者价值低，不列入
METRIC_ANCHOR = (0.985, 0.022)
METRIC_ALIGN = "right"

CMAP_POINT = "OrRd"       # 点位色带，顺序型
CMAP_DENS = "inferno"     # 密度填色，深色底更易分辨
C_HEXBIN = "OrRd"

C_BASEMAP = "#f0f0f0"     # 底图面色，须足够浅，不与点位争注意力
C_BASEMAP_EDGE = "#8a8a8a"
LW_BASEMAP = 0.25

MS_POINT = 6
ALPHA_POINT = 0.60
C_POINT = "#c2570c"       # 不按值着色时的单色

HEXBIN_GRIDSIZE = 42
KDE_BANDWIDTH_FRAC = 0.055   # 核带宽，取显示范围跨度的比例
KDE_GRID = 220

FIG_WIDTH = 6.89
FIG_HEIGHT = 5.20
CBAR_LEFT = 0.940
CBAR_WIDTH = 0.021
CBAR_BOTTOM = 0.330
CBAR_HEIGHT = 0.600
MAP_RIGHT = 0.930
MARGIN = dict(left=0.005, right=0.998, top=0.995, bottom=0.005)
CHECK_OVERLAP = True


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_METRIC = 7.0
FS_CBAR_TICK = 6.5

PROJ_AEA = ("+proj=aea +lat_1=25 +lat_2=47 +lat_0=0 +lon_0=105 "
            "+x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs")

# 数据生成用的城市经纬度，取若干主要城市作为点位的中心
CITY_CENTERS = [
    (116.41, 39.90), (121.47, 31.23), (113.26, 23.13), (114.06, 22.55),
    (104.07, 30.57), (108.95, 34.27), (120.15, 30.27), (126.53, 45.80),
    (117.20, 39.13), (102.71, 25.05), (106.55, 29.56), (118.78, 32.06),
    (113.65, 34.76), (123.43, 41.80), (113.12, 28.23), (114.30, 30.59),
]

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"


# ============================================================================
# 绘图函数区
# ============================================================================

def load_basemap(level=None, bbox=BBOX_WGS84):
    """加载行政区底图，按范围裁剪、修复几何并投影。

    底图仅作方位参照，不参与数值编码，故渲染时用浅灰面与细界线。
    """
    import geopandas as gpd
    from shapely.geometry import box

    level = BASEMAP if level is None else level
    if level is None:
        return None

    path = os.path.join(GEO_DIR, {
        "province": "china_provinces.json",
        "city": "china_cities.json",
        "county": "china_districts.json",
    }[level])
    if not os.path.exists(path):
        print("     [告警] 底图文件不存在，已跳过：" + path)
        return None

    gdf = gpd.read_file(path)
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")

    if BASEMAP_SUBSET:
        s = str(BASEMAP_SUBSET)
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

    return gdf.to_crs(PROJ_AEA)


def make_points(seed=SEED, n=N_POINTS, bbox=BBOX_WGS84):
    """生成模拟的点位数据。

    以若干主要城市为中心做二维正态散布，模拟企业或事件在城市的聚集，而非
    在国土上均匀铺开。这样点云会自然呈现聚集形态，与本图型的实际用途相符。

    返回 (经度数组, 纬度数组, 取值数组)。
    """
    rng = np.random.default_rng(seed)

    centers = np.array(CITY_CENTERS, dtype=float)
    # 按中心城市的权重抽中心，权重不等以模拟不同量级的城市
    weights = rng.uniform(0.4, 1.0, len(centers))
    weights /= weights.sum()

    idx = rng.choice(len(centers), size=n, p=weights)
    lon = centers[idx, 0] + rng.normal(0.0, 1.05, n)
    lat = centers[idx, 1] + rng.normal(0.0, 0.75, n)

    if bbox is not None:
        keep = ((lon >= bbox[0]) & (lon <= bbox[2])
                & (lat >= bbox[1]) & (lat <= bbox[3]))
        lon, lat = lon[keep], lat[keep]

    # 取值为正，随纬度降低而增大，呈现南多北少的格局
    base = 5.0 + 26.0 * np.exp(-0.09 * (lat - 20.0))
    vals = base * rng.lognormal(0.0, 0.45, lon.size)

    return lon, lat, vals


def project_points(lon, lat):
    """把经纬度点投影到与底图一致的坐标系。

    经纬度直绘会使地图横向拉伸，故点位与底图必须用同一投影。
    """
    from pyproj import Transformer

    tf = Transformer.from_crs("EPSG:4326", PROJ_AEA, always_xy=True)
    x, y = tf.transform(lon, lat)
    return np.asarray(x, dtype=float), np.asarray(y, dtype=float)


def kde_grid(x, y, w=None, n_grid=KDE_GRID, bw_frac=KDE_BANDWIDTH_FRAC):
    """二维高斯核密度估计。

    带宽取显示范围跨度的比例，使密度图不随数据量纲变化。手工实现而不依赖
    外部统计库，使模板可独立运行。

    返回 (网格横坐标, 网格纵坐标, 密度矩阵)。
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if w is None:
        w = np.ones_like(x)
    w = np.asarray(w, dtype=float)

    xr = x.max() - x.min()
    yr = y.max() - y.min()
    span = max(xr, yr, 1.0)
    bw = span * bw_frac

    gx = np.linspace(x.min() - xr * 0.05, x.max() + xr * 0.05, n_grid)
    gy = np.linspace(y.min() - yr * 0.05, y.max() + yr * 0.05, n_grid)
    GX, GY = np.meshgrid(gx, gy)

    dens = np.zeros_like(GX)
    two_bw2 = 2.0 * bw * bw
    for xi, yi, wi in zip(x, y, w):
        dens += wi * np.exp(-((GX - xi) ** 2 + (GY - yi) ** 2) / two_bw2)

    dens /= (2.0 * np.pi * bw * bw)
    return gx, gy, dens


def draw_basemap(ax, gdf):
    """绘制底图。浅灰面配细黑界，只为方位参照。"""
    if gdf is None or len(gdf) == 0:
        return
    gdf.plot(ax=ax, facecolor=C_BASEMAP, edgecolor=C_BASEMAP_EDGE,
             linewidth=LW_BASEMAP, zorder=1)


def draw_points(ax, x, y, vals=None, mode=None):
    """按选定的方式绘制点位，返回配色对象供色条使用。"""
    mode = DENSITY_MODE if mode is None else mode

    if mode == "hexbin":
        hb = ax.hexbin(x, y, C=vals, gridsize=HEXBIN_GRIDSIZE,
                       cmap=C_HEXBIN, mincnt=1, linewidths=0.0,
                       norm=LogNorm() if vals is not None else None,
                       zorder=3)
        return hb

    if mode == "kde":
        w = None if vals is None else vals
        gx, gy, dens = kde_grid(x, y, w)
        # 零密度处不入色，避免在无点区域铺满最低档颜色
        masked = np.ma.masked_where(dens <= dens.max() * 1e-4, dens)
        mesh = ax.pcolormesh(gx, gy, masked, cmap=CMAP_DENS,
                             shading="auto", zorder=3)
        return mesh

    # scatter：逐点绘制。点数多时降低单点不透明度以显出密度
    n = len(x)
    alpha = ALPHA_POINT if n <= 1500 else max(0.12, ALPHA_POINT * 1500.0 / n)
    ms = MS_POINT if n <= 1500 else max(2.0, MS_POINT * 1500.0 / n ** 0.5)

    if vals is None:
        ax.scatter(x, y, s=ms, color=C_POINT, alpha=alpha,
                   linewidths=0.0, zorder=3)
        return None

    vmax = float(np.percentile(vals, 99.0))
    sc = ax.scatter(x, y, c=vals, cmap=CMAP_POINT,
                    norm=Normalize(vmin=float(np.min(vals)), vmax=vmax),
                    s=ms, alpha=alpha, linewidths=0.0, zorder=3)
    return sc


def draw_metric_block(ax, lon, lat, vals, anchor=None, title=None):
    """绘制指标块。

    只保留个体数与取值的集中趋势，控制在四行以内。地图的右下角常被台湾或
    海南占据，行数过多会向上侵占其位置。
    """
    anchor = METRIC_ANCHOR if anchor is None else anchor
    lines = []
    if title:
        lines.append(title)
    lines.append("个体数 %d" % lon.size)
    if vals is not None and len(vals):
        lines.append("取值均值 %.2f" % float(np.mean(vals)))
        lines.append("取值中位数 %.2f" % float(np.median(vals)))

    ax.text(anchor[0], anchor[1], "\n".join(lines),
            transform=ax.transAxes, fontsize=FS_METRIC, color="#1f1f1f",
            fontweight="bold", ha=METRIC_ALIGN, va="bottom",
            linespacing=1.45, zorder=9)


def check_placement(ax, x, y, cax=None):
    """自检色条与指标块是否压住数据点，不静默通过。

    底图是浅灰背景，文字压在其上对比度充足、仍可读，故不把底图计入检查，
    否则会大量误报。真正要避开的是**数据点**：文字盖住点位会使读者丢失观测。

    参数:
        ax   主坐标区
        x, y 已投影的点位坐标
        cax  色条的坐标区，为 None 时跳过
    """
    fig = ax.figure
    fig_w_px = fig.bbox.width
    fig_h_px = fig.bbox.height

    px, py = ax.transData.transform(np.column_stack([x, y])).T
    px = px / fig_w_px
    py = py / fig_h_px

    def report(name, rect):
        n = int(((px >= rect[0]) & (px <= rect[2])
                 & (py >= rect[1]) & (py <= rect[3])).sum())
        if n > 0:
            print("     [告警] %s 压住 %d 个数据点，请调整版式参数"
                  % (name, n))

    if cax is not None:
        p = cax.get_position()
        report("色条", (p.x0, p.y0, p.x1, p.y1))

    report("指标块", (METRIC_ANCHOR[0] - 0.22, METRIC_ANCHOR[1],
                     METRIC_ANCHOR[0], METRIC_ANCHOR[1] + 0.16))


def plot_spatial_points(lon, lat, vals):
    """绘制空间散点图并组装色条与指标块。"""
    x, y = project_points(lon, lat)
    gdf = load_basemap()

    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")
    ax = fig.add_axes([MARGIN["left"], MARGIN["bottom"],
                       MAP_RIGHT - MARGIN["left"],
                       MARGIN["top"] - MARGIN["bottom"]])

    draw_basemap(ax, gdf)

    # 坐标范围以底图为准，使点位与底图对齐；无底图时按点位范围取
    if gdf is not None and len(gdf):
        bx0, by0, bx1, by1 = gdf.total_bounds
        pad = max(bx1 - bx0, by1 - by0) * 0.01
        ax.set_xlim(bx0 - pad, bx1 + pad)
        ax.set_ylim(by0 - pad, by1 + pad)

    artist = draw_points(ax, x, y, vals)

    ax.set_aspect("equal", adjustable="box")
    ax.set_axis_off()

    if SHOW_CBAR and artist is not None:
        cax = fig.add_axes([CBAR_LEFT, CBAR_BOTTOM, CBAR_WIDTH, CBAR_HEIGHT])
        cbar = fig.colorbar(artist, cax=cax)
        cbar.ax.yaxis.set_ticks_position("right")
        cbar.ax.yaxis.set_label_position("left")
        cbar.ax.tick_params(labelsize=FS_CBAR_TICK, length=2.2,
                            width=0.6, pad=1.8)
        cbar.outline.set_linewidth(0.6)
        cbar.set_label(CBAR_LABEL, fontsize=FS_AXIS, labelpad=3.0)

    if SHOW_METRICS:
        draw_metric_block(ax, lon, lat, vals, title=VALUE_LABEL)

    if CHECK_OVERLAP:
        check_placement(ax, x, y, cax if (SHOW_CBAR and artist is not None)
                        else None)

    print("     点位 %d，密度方式 %s，底图 %s"
          % (lon.size, DENSITY_MODE, BASEMAP))

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    lon, lat, vals = make_points()
    fig = plot_spatial_points(lon, lat, vals)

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
