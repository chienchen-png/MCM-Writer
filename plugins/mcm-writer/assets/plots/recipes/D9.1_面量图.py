# -*- coding: utf-8 -*-
"""
D9.1 面量图

按行政区划分箱填色，展示数值的空间分布。颜色深浅编码数值，地理位置由
多边形的形状与位置给出，这是本图型独有的信息通道，表格与散点图给不出。

支持省级、市级、县级三种粒度，由 GEO_LEVEL 决定，自动加载对应的内置
边界数据并匹配行政区代码。切换粒度时只改这一个参数。

本图的合规要点（中国地图）：台湾省须与其余省级单元填写同一套色阶、南海
诸岛须显示、九段线须完整。内置边界数据已含以上要素，其中九段线以独立
要素存放，代码中单独绘制而不参与填色。详见 `spec-map.md` 第二节。

面积偏见是本图型的固有缺陷：面积大的单元占据更多视觉权重。中国情形尤
为突出，新疆西藏内蒙古青海四省区约占国土一半而经济类指标往往偏低，会
让读者高估其代表性。故本模板默认在指标块中给出中位数，并提示改用
D9.2 格网地图。

行政区界线用黑色系而非白色。白色界线在浅色填色下几乎不可见，且在单元
之间造成像间隙，使地图显得空。黑色界线把各单元连成一片，同时提供轮廓
参照；若需展示更细一级的行政界以增强方位感，用 GEO_OVERLAY 指定。

运行方式：直接执行本脚本，无需任何外部数据文件。边界数据取自同目录
`_geo/`，来源为阿里云 DataV.GeoAtlas（基于高德开放平台，持审图号）。

内置边界数据覆盖全国三级：省级 34 个单元、市级 363 个、县级约 2800 个，
均取自阿里云 DataV.GeoAtlas（基于高德开放平台，持审图号），不需再下载。
绘制某省各市或某市各区时，把 GEO_SUBSET 设为该省或该市的行政区划代码。
若需自备边界，用同目录 `_geo/fetch_geo.py` 下载单份文件并令 GEO_PATH 指向它。

输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import argparse
import os
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap, to_rgb
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Patch

import mapclassify


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D9.1_面量图.svg"
PREVIEW_NAME = "D9.1_面量图.png"

# 地理数据所在目录，取模板文件同级下的 _geo
GEO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_geo")

# 粒度，取 province、city 或 county。切换粒度只需改本项
# 三个粒度均有全国数据，不需再下载任何文件
# 默认取市级：全国图要看出各地区的差异，省级只三十四个单元，
# 过于粗略；市级有三百七十个，又不必细到每个县，是常用的折中
GEO_LEVEL = "city"

# 各粒度对应的内置边界文件
# 若需用自备的边界文件，把 GEO_PATH 指向自己的 GeoJSON 即可
GEO_FILES = {
    "province": "china_provinces.json",
    "city": "china_cities.json",
    "county": "china_districts.json",
}
GEO_PATH = None           # None 时用 GEO_FILES 中对应粒度的内置文件

# 绘制范围限定，取上级行政区划代码。置 None 则用文件中的全部单元
# 绘制全国图时置 None；若只画某个省或市，填入代码可显著放大单元
# 例：绘制广东各市填 "440000"，绘制广州各区填 "440100"
GEO_SUBSET = None

# 叠加另一级行政界，用于提供方位参照，仿照美国地图同时画县界与州界的
# 做法。两处任填一项：
#   GEO_OVERLAY_LEVEL  层级名，取 province、city 或 county，用内置边界
#   GEO_OVERLAY        自备边界文件的路径，优先于上一项
# 默认叠省界：全国市级图上，市界给出密集的细部，省界给出方位参照，
# 读者据省界就能判断看到的是哪一带，不必给每个单元标名
GEO_OVERLAY_LEVEL = "province"
GEO_OVERLAY = None

# 叠界的颜色。按叠界与主界的层级高低取色，使颜色与线宽两个信号指向一致：
# 层级更高的界更粗、更深，层级更低的界更细、更浅。若固定用一种颜色，
# 在全国市级图上会出现颜色与线宽相互矛盾的情形（叠的省界比主界粗却更浅），
# 读者难以判断哪一级的界更重要
# 量级更高的界也用深色，与美国地图同画州界与县界、二者同为黑线而靠
# 细粗区分的做法一致
C_OVERLAY_COARSE = "#404040"   # 叠界层级高于主界时用深色
C_OVERLAY_FINE = "#8a8a8a"     # 叠界层级低于主界时用浅色
C_OVERLAY = "#5a5a5a"          # 两级相同时用中间色

# 数值接口。字典的键为行政区名（与边界数据 name 字段一致），值为数值
# None 时按地理位置生成模拟数据，以便模板独立运行
VALUE_BY_NAME = None

LABEL_VALUE = "指标值"
LABEL_CBAR = "指标值"

# 分箱。方法取 quantiles、natural_breaks 或 equal_interval
SCHEME = "quantiles"
K_BINS = 7
TOP_OPEN = False          # 最高档是否做顶部截断，即覆盖到正无穷

# 显示范围裁剪，取经纬度，格式为左、下、右、上。本项用于集中展现中国
# 本土：南海诸岛的小岛散布在北纬三度至二十度之间，若不裁掉，地图下方会
# 出现大量零散小点，且主体被纵向拉长、整体缩得很小。裁到北纬十七点五度
# 以北可保留海南岛与台湾，同时去掉更南的岛礁
# 置 None 则不做裁剪，保留全部要素
BBOX_WGS84 = (73.0, 17.5, 135.5, 53.6)

# 零散部件的面积占比下限。行政区的边界数据常含大量海上小岛与礁石，
# 多部件要素普遍存在：省级数据中海南省含 133 个部件、浙江省 44 个，
# 最小部件面积占比低至千万分之一。这些部件在图上表现为零散小点，
# 既无信息量又干扰主体。低于该占比的部件在加载时剔除
# 阈值取万分之一，可去掉礁石而保留真实的岛屿（如珠海市的离岛占比为万分之十七）
MIN_PART_AREA_FRAC = 1e-4

CMAP = "Purples"          # 顺序色带。变量有正负方向时改用 RdBu_r

# 色阶的截取区间，取相对位置。顺序色带的浅端多为近白色，与白底几乎无异，
# 读者会把最低档误认为缺数据。置 None 则自动确定，见 resolve_cmap_range
CMAP_RANGE = None

# 自动截取浅端时的对比度标准。先算最低档与纸面的对比度，不足则逐步加深，
# 直到达标。只用固定位置截取不够可靠：不同色带的明度曲线不同，同一个
# 位置在 Purples 上得到的颜色比在 Blues 上淡得多；而且档数越多每档越淡，
# 固定位置在大档数下会失效。改按对比度判定则与色带、档数都无关
CMAP_MIN_CONTRAST = 1.35
C_PAGE = "#ffffff"        # 纸面颜色，用于计算最低档的对比度
C_MISSING = "#d9d9d9"     # 缺失值面色。斜线填充是「无数据」的通行约定，
                          # 单凭颜色难以与最浅档拉开距离，故同时用图案区分
HATCH_MISSING = "///"     # 缺失值填充图案，置 None 则不用图案
C_BORDER = "#333333"      # 行政区界线。用黑色系而非白色，使各单元连成一片
LW_BORDER = None          # 主界线线宽。None 时按单元在纸面上的大小换算
LW_OVERLAY = None         # 叠界线线宽。None 时同样换算，再按层级拉开差距

# 界线线宽与**单元在纸面上的实际宽度**成比例，再夹在可读区间内。
#
# 只看名义层级不够：同一个县级单元，在全国图上只占十几磅宽，在单市图上
# 可占近百磅宽，所需的线宽相差数倍。按固定值取，尺度大时线细得看不见
# （实测广东省县级图在零点二磅下相邻单元的界线几乎消失），尺度小时线粗
# 得糊住图面（全国市级图在零点五五磅下呈深色网点）。
#
# 换算做法：取各单元面积的中位数再开方，得到单元的典型直线尺寸；除以
# 地图的经向跨度，再乘以地图在纸面上的宽度，即得单元在图上的点数宽度，
# 取其一定比例即为线宽。
LW_BORDER_FRAC = 0.022    # 线宽占单元典型宽度的比例
LW_BORDER_MIN = 0.18      # 线宽下限，低于此值界线在印刷中会断线
LW_BORDER_MAX = 0.60      # 线宽上限，高于此值图面会糊成网点
LW_OVERLAY_FAT = 1.50     # 叠界更粗时，至少为主界的倍数
LW_OVERLAY_THIN = 0.65    # 叠界更细时，至多为主界的倍数

# 行政层级的粗细次序，取值越小层级越高、界线越粗
LEVEL_RANK = {"province": 1, "city": 2, "county": 3}

C_JD = "#333333"          # 九段线颜色
LW_JD = 0.95

# 是否绘制九段线。本项服务于研究中国本土企业的场合：地图只用于展示企业
# 或指标的地理分布，不承担国界主张的表达功能，故可关闭。若图的用途涉及
# 边界主张，或目标期刊与学位论文有此要求，应置 True
SHOW_JD = False
SHOW_METRICS = True       # 是否绘制指标块
SHOW_CBAR = True          # 是否绘制色条
SHOW_LABELS = False       # 是否在图上标注单元名
LABEL_MIN_AREA_FRAC = 0.0 # 标注单元名的最小面积占比，用于过滤过小的单元

# 指标块占位，取坐标区相对坐标，格式为左、下
# 中国地图大致呈竖长的块状，左右两侧尚有空白，故指标块置于右下角并右对齐
METRIC_ANCHOR = (0.985, 0.025)
METRIC_ALIGN = "right"
LABEL_METRIC_TITLE = "汇总"

# 版式几何
# 中国地图是竖长的（南北跨度大于东西），而图幅通常横长，二者比例不合时
# 会在左右两侧留下空白。色条放图内看似省地，但地图形状不规则，空白区的
# 位置随粒度与地区而变，相对坐标难以预先定准，实测容易压住数据。故色条
# 放图外右侧：位置确定、不压数据，高度按地图主体设定以免比地图长出一截
FIG_WIDTH = 6.89          # 通栏
FIG_HEIGHT = 5.30
MAP_RIGHT = 0.930         # 地图区右边界，其余宽度留给色条与刻度文字
CBAR_LEFT = 0.940         # 色条左边界
CBAR_WIDTH = 0.021        # 色条宽度，色条很窄，标签与刻度分置两侧
CBAR_BOTTOM = 0.330       # 色条底部的相对位置
CBAR_HEIGHT = 0.600       # 色条高度，与地图主体高度相当
MARGIN = dict(left=0.005, right=0.998, top=0.995, bottom=0.005)
CHECK_OVERLAP = True      # 是否自检色条与指标块是否压住数据


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_METRIC = 7.0
FS_CBAR_TICK = 6.5
FS_LABEL = 6.0

# 中国全国图的通行投影：Albers 等积圆锥，中央经线 105 度，标准纬线 25 与 47 度
# 用等积而非等角，是为了让面积不乱真，减少读者对面积的额外解读
PROJ_AEA = ("+proj=aea +lat_1=25 +lat_2=47 +lat_0=0 +lon_0=105 "
            "+x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs")
C_JD_ATTR = "JD"          # 九段线要素的 adchar 取值

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"


# ============================================================================
# 绘图函数区
# ============================================================================

def drop_tiny_parts(geom, min_frac=None):
    """剔除行政区内面积占比极小的部件。

    边界数据中多部件要素普遍存在，且含大量海上礁石。省级数据中海南省含
    133 个部件，最小部件面积占比仅千万分之一。这些部件在图上表现为零散小
    点，既无信息量又干扰主体，须剔除。

    阈值相对该要素全部部件的面积总和而言，故不随行政区规模变化。真实的
    岛屿不会被去掉：珠海市离岛的占比为万分之十七，远高于万分之一的阈值。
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


def subset_mask(gdf, subset, level):
    """按上级行政区划代码生成范围筛选掩码。

    用行政区划代码的**前缀匹配**，而非按上级代码精确匹配。原因是区县的
    上级字段存的是市级代码而非省级：要画广东全省的区县，按上级匹配省级
    代码会得到零个单元。代码前缀则天然分层，省级代码前两位标省、市级代码
    前四位标市。

    前缀长度按 subset 自身的层级确定：省级代码以四个零结尾，市级代码以
    两个零结尾，县级代码结尾不为零。目标为市级文件时前缀一律取两位，因为
    市级文件只可能按省级范围筛选。

    参数:
        gdf    地理数据
        subset 六位行政区划代码
        level  目标粒度

    返回布尔序列。
    """
    s = str(subset)
    if not (s.isdigit() and len(s) == 6):
        raise ValueError("GEO_SUBSET 须为六位行政区划代码，收到 %r" % subset)

    codes = gdf["adcode"].astype(str)
    if level == "province":
        return codes == s

    if s.endswith("0000"):
        plen = 2
    elif s.endswith("00"):
        plen = 4
    else:
        plen = 6
    if level == "city":
        plen = min(plen, 2)

    return codes.str[:plen] == s[:plen]


def geo_path_for(level):
    """按层级取内置边界文件的路径。"""
    if level not in GEO_FILES:
        raise ValueError("层级须取 %s，收到 %r"
                         % ("、".join(GEO_FILES), level))
    return os.path.join(GEO_DIR, GEO_FILES[level])


def lw_for(gdf, override=None):
    """按单元在纸面上的典型宽度换算界线线宽。

    做法：取各单元面积的中位数再开方，得单元的典型直线尺寸；除以地图的
    经向跨度，再乘以地图在纸面上的宽度，即得单元在图上的点数宽度。取该
    宽度的一定比例作为线宽，并夹在与印刷相宜的区间内。

    用中位数而非均值：市级单元的规模相差悬殊，均值会被少数大单元拉高。

    参数:
        gdf      已投影的地理数据，None 时取上限
        override 直接指定线宽，不作换算
    """
    if override is not None:
        return float(override)
    if gdf is None or len(gdf) == 0:
        return LW_BORDER_MAX

    a = np.asarray(gdf.geometry.area, dtype=float)
    a = a[np.isfinite(a) & (a > 0)]
    if a.size == 0:
        return LW_BORDER_MAX
    typ_m = float(np.sqrt(np.median(a)))

    bounds = gdf.total_bounds
    span_m = float(bounds[2] - bounds[0])
    if not np.isfinite(span_m) or span_m <= 0:
        return LW_BORDER_MAX

    map_pt = (MAP_RIGHT - MARGIN["left"]) * FIG_WIDTH * 72.0
    lw = LW_BORDER_FRAC * (typ_m / span_m) * map_pt
    return float(min(max(lw, LW_BORDER_MIN), LW_BORDER_MAX))


def lw_overlay_for(overlay_gdf, main_lw, overlay_level=None, main_level=None):
    """定叠界线的线宽，使两级界线能分辨。

    两者都按单元尺寸换算，但换算结果可能相近（小单元较多时叠界也偏细），
    此时按层级拉开：叠界层级更高则加粗，更低则减细。
    """
    lw = LW_OVERLAY if LW_OVERLAY is not None else lw_for(overlay_gdf)
    r_ov = LEVEL_RANK.get(overlay_level, 2)
    r_main = LEVEL_RANK.get(main_level, 2)
    if r_ov < r_main:
        lw = max(lw, min(main_lw * LW_OVERLAY_FAT, LW_BORDER_MAX))
    elif r_ov > r_main:
        lw = min(lw, main_lw * LW_OVERLAY_THIN)
    return round(float(lw), 3)


def color_overlay_for(overlay_level, main_level):
    """定叠界线的颜色，使颜色与线宽的指向一致。

    层级更高的界用深色，更低用浅色。两者同层时用中间色。
    """
    r_ov = LEVEL_RANK.get(overlay_level, 2)
    r_main = LEVEL_RANK.get(main_level, 2)
    if r_ov < r_main:
        return C_OVERLAY_COARSE
    if r_ov > r_main:
        return C_OVERLAY_FINE
    return C_OVERLAY


def prepare_geo(path, bbox=BBOX_WGS84, verbose=True):
    """读取边界文件，修复几何、裁剪、投影、剔除零散部件。

    这是主界线与叠界线共用的处理流程。两者必须走同一套处理，否则叠界与
    主界会有细微错位：例如叠界未做几何修复，裁剪时其边界会与主界偏离。

    投影不可省略。经纬度直绘会使地图横向拉伸，越靠北失真越严重。全国图
    用 Albers 等积圆锥，中央经线取 105 度、标准纬线取 25 与 47 度。

    裁剪在投影之前按经纬度进行，因为裁剪范围以经纬度给定，直观且不受投影
    参数影响。

    参数:
        path    边界文件路径
        bbox    裁剪范围，格式为左、下、右、上，置 None 则不裁
        verbose 是否打印处理信息

    返回投影后的地理数据框。
    """
    import geopandas as gpd
    from shapely.geometry import box

    if not os.path.exists(path):
        raise FileNotFoundError("边界数据不存在：" + path)

    gdf = gpd.read_file(path)
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")

    # 先修复无效几何。自相交、重复顶点等无效几何在裁剪时会抛拓扑异常，
    # buffer(0) 是几何库中的通行修复手段，对有效几何无副作用
    if not gdf.geometry.is_valid.all():
        n_bad = int((~gdf.geometry.is_valid).sum())
        gdf = gdf.copy()
        gdf["geometry"] = gdf.geometry.buffer(0)
        if verbose:
            print("     已修复 %d 个无效几何" % n_bad)

    if bbox is not None:
        gdf = gdf.clip(box(*bbox))
        # 裁剪后可能出现空几何，去掉以免后续面积与形心计算出错
        gdf = gdf[~gdf.geometry.is_empty & gdf.geometry.notna()].copy()

    gdf = gdf.to_crs(PROJ_AEA)

    # 零件过滤在投影后做，面积比例才准确
    if MIN_PART_AREA_FRAC and MIN_PART_AREA_FRAC > 0:
        before = sum(len(g.geoms) if g.geom_type == "MultiPolygon" else 1
                     for g in gdf.geometry)
        gdf = gdf.copy()
        gdf["geometry"] = [drop_tiny_parts(g) for g in gdf.geometry]
        after = sum(len(g.geoms) if g.geom_type == "MultiPolygon" else 1
                    for g in gdf.geometry)
        removed = before - after
        if removed > 0 and verbose:
            print("     已剔除 %d 个零散小部件（占原部件数的 %.0f%%）"
                  % (removed, 100.0 * removed / max(before, 1)))

    return gdf


def load_geo(level=None, path=None, bbox=BBOX_WGS84):
    """加载主界线的边界数据，并按范围限定。

    参数:
        level 粒度
        path  自定义边界文件路径，优先于内置文件
        bbox  裁剪范围，置 None 则不裁

    返回投影后的地理数据框。
    """
    level = GEO_LEVEL if level is None else level
    if path is None:
        path = GEO_PATH or geo_path_for(level)

    gdf = prepare_geo(path, bbox=bbox)

    # 范围限定。全国数据直接画市级或县级会过密不可读，故实际使用时通常
    # 需限定到某个省或市。筛选用代码前缀，详见 subset_mask 的说明
    if GEO_SUBSET:
        n_all = len(gdf)
        gdf = gdf[subset_mask(gdf, GEO_SUBSET, level)].copy()
        if len(gdf) == 0:
            raise ValueError("GEO_SUBSET=%s 在粒度 %s 下未匹配到任何单元"
                             % (GEO_SUBSET, level))
        print("     范围限定 %s：%d 个单元中取 %d 个"
              % (GEO_SUBSET, n_all, len(gdf)))

    return gdf


def split_jd(gdf):
    """把九段线要素与其余面要素分开。

    九段线表示海域主张，无行政面积与数值含义，必须单独绘制。若把它当作
    普通单元填色，地图上会出现一块无意义的大色块。
    """
    if "adchar" not in gdf.columns:
        return gdf, gdf.iloc[0:0]
    m = gdf["adchar"].astype(str) == C_JD_ATTR
    return gdf[~m].copy(), gdf[m].copy()


def make_mock_values(gdf, seed=42):
    """按地理位置生成模拟数值，用于模板独立演示。

    用经度作主要驱动，叠加南北方向的次要与随机扰动，以复现东部沿海偏高、
    西部内陆偏低的常见格局。真实使用时把 VALUE_BY_NAME 传入即可绕过本函数。
    """
    rng = np.random.default_rng(seed)

    pts = gdf.geometry.representative_point()
    lon = pts.x.to_numpy()
    lat = pts.y.to_numpy()

    # 投影后坐标以米计，换算回百万米以得到量纲适中的驱动项
    east = (lon - lon.min()) / max(lon.max() - lon.min(), 1.0)
    north = (lat - lat.min()) / max(lat.max() - lat.min(), 1.0)

    base = 18.0 * np.exp(2.1 * east) * (0.85 + 0.30 * north)
    noise = rng.lognormal(0.0, 0.34, base.size)
    vals = base * noise

    return dict(zip(gdf["name"].tolist(), vals.tolist()))


def attach_values(gdf, value_by_name):
    """把数值挂接到地理数据上。

    以行政区名为连接键。匹配不上的单元数值为空，渲染时用缺失色表示，并在
    图例中单列说明，不留白。
    """
    names = gdf["name"].astype(str)
    gdf = gdf.copy()
    gdf["_value"] = [value_by_name.get(n, np.nan) for n in names]
    return gdf


def classify(values, scheme=None, k=None):
    """按指定方法分箱，返回各档边界。

    分箱而非连续色带，理由有二：连续色带造成精确错觉，读者会以为能从颜色
    反推数值；分箱后可在色条上标出各档区间，读者能读出量级。

    返回 (边界数组, 方法名)。边界长度为档数加一，最低档下界取数据最小值。
    """
    scheme = SCHEME if scheme is None else scheme
    k = K_BINS if k is None else k

    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if v.size == 0:
        raise ValueError("无有效数值可分箱")
    if np.unique(v).size <= 1:
        lo = float(v.min())
        return np.array([lo, lo + 1.0]), scheme

    kk = int(min(k, max(np.unique(v).size - 1, 1)))

    if scheme == "natural_breaks":
        cl = mapclassify.NaturalBreaks(v, k=kk)
    elif scheme == "equal_interval":
        cl = mapclassify.EqualInterval(v, k=kk)
    else:
        cl = mapclassify.Quantiles(v, k=kk)

    bounds = np.concatenate([[float(v.min())], np.asarray(cl.bins, dtype=float)])
    # 重复边界会让 BoundaryNorm 产生零宽档，去掉后档数自然收缩
    bounds = np.unique(bounds)
    if bounds.size < 2:
        bounds = np.array([float(v.min()), float(v.max()) + 1e-9])
    return bounds, scheme


def rel_luminance(rgb):
    """算 sRGB 颜色的相对亮度，用于对比度计算。

    须先对每个通道做伽马校正再按感知权重加权。直接用通道值加权会在
    高饱和色上误判。入参可为三元组或十六进制颜色串。
    """
    rgb = to_rgb(rgb) if isinstance(rgb, str) else rgb
    lin = []
    for c in rgb[:3]:
        c = float(c)
        lin.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(rgb, other):
    """算两色之间的对比度，取值自一至二十一。"""
    l1, l2 = rel_luminance(rgb), rel_luminance(other)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def resolve_cmap_range(base, n_bins=None, rng=None, min_contrast=None):
    """定出色带的截取区间，必要时自动加深最低档。

    返回 (下界, 上界) 两个相对位置。

    自动定的做法是从浅端起步逐步加深，取第一个使最低档与纸面的对比度达标
    的位置。只看名义位置不够：不同色带的明度曲线不同，同一个位置在 Purples
    上得到的颜色比在 Blues 上淡得多；同一色带在档数多时每档也更淡，故固定
    位置在大档数下会失效。按对比度判定则与色带与档数都无关。

    大面积单元恰好落在最低档时（如西部的省区在经济类指标上普遍偏低），
    最低档几乎占满半张图，颜色过淡会被误读为未填色，此时本项尤其重要。
    """
    rng = CMAP_RANGE if rng is None else rng
    if rng is not None:
        lo, hi = rng
        if not (0.0 <= lo < hi <= 1.0):
            lo, hi = 0.0, 1.0
        return lo, hi

    min_contrast = CMAP_MIN_CONTRAST if min_contrast is None else min_contrast
    lo, step = 0.0, 0.01
    while lo < 1.0:
        if contrast_ratio(base(lo), C_PAGE) >= min_contrast:
            break
        lo += step
    return min(round(lo, 4), 0.98), 1.0


def get_cmap(name, n_bins):
    """取分档色带，并截去浅端。

    顺序色带的浅端接近纯白（如 Purples 的最浅档为 #fcfbfd），与白底几乎
    无异，又与缺失值面色接近，使读者把最低档误认为缺数据。截去浅端后最低
    档带明显色晕，可辨识。截取量默认按对比度自动确定。

    手动从全色带等距取样再构造离散色带，而不用 truncated 方法：当前
    matplotlib 版本的线性色带对象不提供该方法。
    """
    base = plt.get_cmap(name)
    lo, hi = resolve_cmap_range(base, n_bins)
    cols = base(np.linspace(lo, hi, max(n_bins, 1)))
    c0 = cols[0]
    print("     色带 %s 截取 %.2f-%.2f，最低档 #%02x%02x%02x，与纸面对比度 %.2f"
          % (name, lo, hi, round(c0[0] * 255), round(c0[1] * 255),
             round(c0[2] * 255), contrast_ratio(c0, C_PAGE)))
    return ListedColormap(cols, name="%s_trunc" % name)


def draw_choropleth(ax, gdf, values, bounds, cmap_name=None, lw=None):
    """在给定坐标轴上绘制面量图。

    返回配色对象，供色条使用。
    """
    cmap_name = CMAP if cmap_name is None else cmap_name
    n_bins = len(bounds) - 1
    cmap = get_cmap(cmap_name, n_bins)
    norm = BoundaryNorm(bounds, ncolors=n_bins, clip=True)

    lw = lw_for(gdf) if lw is None else lw

    valid = gdf[np.isfinite(gdf["_value"])]
    missing = gdf[~np.isfinite(gdf["_value"])]

    # 缺失单元先画，避免其边界压住有效单元的填色。用斜线填充而不单用颜色：
    # 最浅档与缺失色在明度上难以拉开，图案可提供一条与明度无关的区分通道
    if len(missing):
        missing.plot(ax=ax, facecolor=C_MISSING, edgecolor=C_BORDER,
                     linewidth=lw, zorder=1,
                     hatch=HATCH_MISSING if HATCH_MISSING else None)

    if len(valid):
        valid.plot(ax=ax, column="_value", cmap=cmap, norm=norm,
                   edgecolor=C_BORDER, linewidth=lw, zorder=2)

    ax.set_axis_off()
    ax.set_aspect("equal")
    return ScalarMappable(cmap=cmap, norm=norm)


def draw_xiaohua(ax, gdf):
    """绘制九段线。

    用与国界同级的线宽与颜色，置于所有面要素之上，确保不被填色遮盖。
    """
    if len(gdf) == 0:
        return
    gdf.plot(ax=ax, facecolor="none", edgecolor=C_JD,
             linewidth=LW_JD, zorder=6)


def resolve_overlay(level=None, path=None):
    """解析叠界的来源，返回 (层级, 文件路径)。

    叠界可用内置边界，也可用自备文件。用内置边界只需给层级名，故在全国
    市级图上叠省界只需一项设置，不必去找文件路径。
    """
    if path is None:
        path = GEO_OVERLAY
    if level is None:
        level = GEO_OVERLAY_LEVEL
    if not path and not level:
        return None, None
    if not path:
        path = geo_path_for(level)
    return level, path


def draw_overlay(ax, overlay=None, lw=None, level=None, path=None,
                 main_lw=None, main_level=None):
    """叠加另一级行政界，提供方位参照。

    仿照美国地图同时绘制县界与州界的做法。叠界不填色，只画轮廓，作用是
    给读者方位参照：据界线的疏密即可判断当前看到的是哪一带。

    叠界既可比主界细（县级图上叠市界），也可比主界粗（全国市级图上叠
    省界）。粗细按叠界单元自身的尺寸换算，再按层级与主界拉开差距。

    叠界走与主界相同的处理流程，包括几何修复与裁剪。若跳过后两者，叠界
    的边界会与主界偏离，在省界处表现为两道细缝。

    参数:
        ax                   主坐标区
        overlay              已解析的 (层级, 路径)，置 None 时按模块常量解析
        lw                   叠界线宽，置 None 时按单元尺寸换算
        level, path          直接指定层级与路径，优先于 overlay
        main_lw, main_level  主界的线宽与层级，用于拉平两级界线
    """
    if level is None and path is None:
        level, path = overlay if overlay else resolve_overlay()
    else:
        level, path = resolve_overlay(level, path)

    if not path:
        return None

    if not os.path.exists(path):
        print("     [告警] 叠界文件不存在，已跳过：" + path)
        return None

    g = prepare_geo(path, verbose=False)
    # 叠界只画行政界线。省级文件里含九段线要素，若一并画上去，图幅的
    # 南部海域会出现几道孤立的斜短线，且九段线跨度大，会把坐标区向南
    # 拉开、压缩主体
    if "adchar" in g.columns:
        g = g[g["adchar"].astype(str) != C_JD_ATTR].copy()
    # 层级未指明时按要素数推断：行政层级越低，单元数越多
    if level is None:
        level = "county" if len(g) > 400 else (
            "city" if len(g) > 60 else "province")

    if lw is None:
        lw = lw_overlay_for(g, main_lw if main_lw is not None
                            else lw_for(g), level, main_level)
    color = color_overlay_for(level, main_level)

    g.plot(ax=ax, facecolor="none", edgecolor=color,
           linewidth=lw, zorder=5)
    return level, lw, color


def draw_labels(ax, gdf, min_area_frac=LABEL_MIN_AREA_FRAC):
    """标注单元名。

    仅标注面积足够大的单元。单元小而密时强行全标必然重叠，此时应改为只标
    关键单元，其余靠图注对应，与本 skill 标注避让的取舍原则一致。
    """
    if not SHOW_LABELS or len(gdf) == 0:
        return

    areas = gdf.geometry.area
    thr = float(areas.max()) * float(min_area_frac)

    pts = gdf.geometry.representative_point()
    for (name, p, a) in zip(gdf["name"].astype(str), pts, areas):
        if not name or a < thr:
            continue
        ax.text(p.x, p.y, name, fontsize=FS_LABEL, color="#2b2b2b",
                ha="center", va="center", zorder=7)


def draw_metric_block(ax, values, anchor=None, title=None):
    """绘制指标块。

    指标块属数据标注，不是图内标题。中位数一并给出，因为面量图的面积偏见
    会让读者高估大单元的权重，中位数可校正这一印象。

    锚点取右下角并右对齐，使文字块向右伸展，避开左侧的陆地轮廓。
    """
    anchor = METRIC_ANCHOR if anchor is None else anchor
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if v.size == 0:
        return

    lines = []
    if title:
        lines.append(title)
    lines += [
        "均值 %.2f" % float(np.mean(v)),
        "中位数 %.2f" % float(np.median(v)),
        "标准差 %.2f" % float(np.std(v, ddof=1)) if v.size > 1 else "标准差 -",
        "单元数 %d" % v.size,
    ]

    ax.text(anchor[0], anchor[1], "\n".join(lines),
            transform=ax.transAxes, fontsize=FS_METRIC, color="#1f1f1f",
            fontweight="bold", ha=METRIC_ALIGN, va="bottom",
            linespacing=1.45, zorder=9)


def fmt_ticks(bounds, top_open=False):
    """把档边界格式化为色条刻度标签。

    刻度取各档的上界，故标签数为档数。最高档若做顶部截断，其标签加正号
    表示覆盖到正无穷，与其余档的有限区间区分开。
    """
    labs = []
    n = len(bounds) - 1
    for i in range(1, len(bounds)):
        if top_open and i == n:
            labs.append("%.2f +" % bounds[i])
        else:
            labs.append("%.2f" % bounds[i])
    return labs


def check_placement(ax, gdf, cax=None):
    """自检色条与指标块是否压住地图数据，不静默通过。

    地图的空白区由地图形状决定，随粒度与地区而变，故各元素的占位须逐图
    确认，不能假定某处必然为空。

    自检用点落多边形而非包围盒。不规则形状的包围盒往往远大于实体本身，
    用包围盒会大量误报；把元素矩形细分为网格后逐点判断是否落在某个多边形
    内，兼顾准确与速度。

    本图与散点图的区别在于：面量图的色块**本身就是数据**，文字压上去会遮挡
    数值，故必须检查；而散点图的浅灰底图只是参照，文字压上去仍可读，故
    D9.3 只检查点位。

    参数:
        ax   主坐标区
        gdf  参与填色的面要素
        cax  色条的坐标区，为 None 时跳过
    """
    if len(gdf) == 0:
        return

    fig = ax.figure
    fig_w_px = fig.bbox.width
    fig_h_px = fig.bbox.height

    geoms = list(gdf.geometry)

    def hit_count(rect):
        """把矩形细分为网格，统计落在任一多边形内的采样点数。"""
        px0 = rect[0] * fig_w_px
        py0 = rect[1] * fig_h_px
        px1 = rect[2] * fig_w_px
        py1 = rect[3] * fig_h_px

        n_side = 9
        xs = np.linspace(px0, px1, n_side)
        ys = np.linspace(py0, py1, n_side)
        inv = ax.transData.inverted()

        cnt = 0
        from shapely.geometry import Point
        for yy in ys:
            for xx in xs:
                dx, dy = inv.transform((xx, yy))
                pt = Point(dx, dy)
                if any(g.intersects(pt) for g in geoms):
                    cnt += 1
        return cnt

    def report(name, rect):
        n = hit_count(rect)
        if n > 0:
            print("     [告警] %s 压住地图数据 %d 处，请调整版式参数"
                  % (name, n))

    if cax is not None:
        p = cax.get_position()
        report("色条", (p.x0, p.y0, p.x1, p.y1))

    report("指标块", (METRIC_ANCHOR[0] - 0.22, METRIC_ANCHOR[1],
                     METRIC_ANCHOR[0], METRIC_ANCHOR[1] + 0.18))


def plot_choropleth(gdf, level=None):
    """绘制面量图并组装色条、指标块与图例。"""
    level = GEO_LEVEL if level is None else level

    data, jd = split_jd(gdf)

    vals = data["_value"].to_numpy(dtype=float)
    if not np.isfinite(vals).any():
        raise ValueError("无有效数值可绘制")

    bounds, scheme_used = classify(vals)
    if TOP_OPEN:
        bounds = bounds.copy()

    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    map_left = MARGIN["left"]
    map_bottom = MARGIN["bottom"]
    map_top = MARGIN["top"]

    ax = fig.add_axes([map_left, map_bottom,
                       MAP_RIGHT - map_left,
                       map_top - map_bottom])
    cax = None

    lw_main = lw_for(data, LW_BORDER)

    sm = draw_choropleth(ax, data, vals, bounds, lw=lw_main)
    draw_labels(ax, data)
    ov = draw_overlay(ax, lw=LW_OVERLAY, main_lw=lw_main, main_level=level)
    if SHOW_JD:
        draw_xiaohua(ax, jd)

    # 色条放图外右侧，位置固定且不压数据；高度按地图主体设定
    if SHOW_CBAR:
        cax = fig.add_axes([CBAR_LEFT, CBAR_BOTTOM,
                            CBAR_WIDTH, CBAR_HEIGHT])
        ticks = bounds[1:]
        cbar = fig.colorbar(sm, cax=cax, ticks=ticks)
        cbar.ax.set_yticklabels(fmt_ticks(bounds, TOP_OPEN),
                                fontsize=FS_CBAR_TICK)
        cbar.ax.yaxis.set_ticks_position("right")
        cbar.ax.yaxis.set_label_position("left")
        cbar.ax.tick_params(length=2.2, width=0.6, pad=1.8)
        cbar.outline.set_linewidth(0.6)
        cbar.set_label(LABEL_CBAR, fontsize=FS_AXIS, labelpad=3.0)

    if SHOW_METRICS:
        draw_metric_block(ax, vals, title=LABEL_VALUE)

    if CHECK_OVERLAP:
        check_placement(ax, data, cax)

    # 缺失值图例，仅在确有缺失单元时出现
    n_missing = int((~np.isfinite(vals)).sum())
    if n_missing > 0:
        ax.legend(handles=[Patch(facecolor=C_MISSING, edgecolor=C_BORDER,
                                 linewidth=max(lw_main, 0.5),
                                 hatch=HATCH_MISSING if HATCH_MISSING else None,
                                 label="数据缺失 (%d)" % n_missing)],
                  loc="lower right", fontsize=FS_TICK, frameon=False,
                  handlelength=1.1, handleheight=1.1,
                  handletextpad=0.45, borderaxespad=0.6)

    print("     粒度 %s，单元 %d，缺失 %d，分箱 %s 共 %d 档，主界线 %.2f 磅"
          % (level, len(data), n_missing, scheme_used, len(bounds) - 1,
             lw_main))
    if ov:
        print("     叠界 %s，线宽 %.2f 磅，颜色 %s" % (ov[0], ov[1], ov[2]))
    print("     档界: " + " | ".join("%.2f" % b for b in bounds))
    check_area_bias(vals)

    return fig


def check_area_bias(values):
    """提示面积偏见。

    面量图的固有缺陷是面积参与视觉权重。若数值分布高度偏态，大面积单元
    又恰好集中在低档，读者的印象会被面积主导，此时应改用格网地图。
    """
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if v.size < 5:
        return
    mean, med = float(np.mean(v)), float(np.median(v))
    if med > 0.0 and mean > med * 1.8:
        print("     [提示] 数值分布高度偏态（均值为中位数的 %.1f 倍），"
              "面量图的面积偏见会被放大，建议改用 D9.2 格网地图"
              % (mean / med))


# ============================================================================
# 主程序区
# ============================================================================

def lookup_region_name(adcode):
    """按行政区划代码反查地区名，用于自动命名输出文件。

    依次在三个粒度文件中查找。取名称失败时返回代码本身，不中断绘图。
    """
    s = str(adcode)
    for fn in ("china_provinces.json", "china_cities.json",
               "china_districts.json"):
        p = os.path.join(GEO_DIR, fn)
        if not os.path.exists(p):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            continue
        for feat in d.get("features", []):
            if str(feat.get("properties", {}).get("adcode", "")) == s:
                return str(feat["properties"].get("name", s) or s)
    return s


def auto_out_names(level, subset, given=None, overlay=None):
    """按范围、粒度与叠界自动生成输出文件名。

    同一模板可输出多种粒度与范围的图，若都用固定文件名会彼此覆盖。各段
    依次为范围、粒度与叠界：范围取「全国」或地区名，粒度取省级、市级、
    县级，叠界取省界、市界或县界。三段都写出来，文件名即可自解释。
    """
    if given:
        return given + ".svg", given + ".png"

    base = os.path.splitext(OUT_NAME)[0]
    lv_lab = {"province": "省级", "city": "市级", "county": "县级"}

    base += "_" + (lookup_region_name(subset) if subset else "全国")
    base += "_" + lv_lab.get(level, level)

    ov = overlay if overlay is not None else (GEO_OVERLAY_LEVEL or (
        "自定义" if GEO_OVERLAY else None))
    if ov:
        base += "_叠" + {"province": "省界", "city": "市界",
                          "county": "县界"}.get(ov, str(ov))
    return base + ".svg", base + ".png"


def parse_args(argv=None):
    """解析命令行参数。参数优先于文件顶部的模块常量。"""
    ap = argparse.ArgumentParser(
        description="绘制面量图。不传参数时按文件顶部的模块常量运行",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例：\n"
               "  python D9.1_面量图.py                      全国地级市，叠省界\n"
               "  python D9.1_面量图.py --overlay none         不叠行政界\n"
               "  python D9.1_面量图.py --level province       改为省级\n"
               "  python D9.1_面量图.py --subset 320000        只画江苏各市\n"
               "  python D9.1_面量图.py --subset 440100 --level county\n")
    ap.add_argument("--level", choices=["province", "city", "county"],
                    help="行政粒度，默认取模块常量 GEO_LEVEL，即市级")
    ap.add_argument("--subset", help="限定范围的六位行政区划代码，"
                                      "如 320000 表示江苏全省；"
                                      "不填则画全国")
    ap.add_argument("--overlay", choices=["province", "city", "county",
                                          "none"],
                    help="叠加另一级行政界作方位参照。默认叠省界"
                         "（province）；none 表示不叠")
    ap.add_argument("--lw", type=float,
                    help="主界线线宽，默认按单元在纸面上的大小换算")
    ap.add_argument("--lw-overlay", type=float,
                    help="叠界线宽，默认按叠界自身的大小换算")
    ap.add_argument("--fig-size", nargs=2, type=float, metavar=("W", "H"),
                    help="图幅宽高，单位为英寸")
    ap.add_argument("--labels", action="store_true",
                    help="在图上标注单元名")
    ap.add_argument("--no-metrics", action="store_true",
                    help="不绘制指标块")
    ap.add_argument("--out", help="输出文件名前缀，默认按范围、粒度与叠界自动命名")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    global GEO_LEVEL, GEO_SUBSET, GEO_OVERLAY, GEO_OVERLAY_LEVEL
    global SHOW_LABELS, SHOW_METRICS, CHECK_OVERLAP, LW_BORDER, LW_OVERLAY
    global FIG_WIDTH, FIG_HEIGHT
    lv = args.level or GEO_LEVEL
    sub = args.subset if args.subset else GEO_SUBSET

    if args.overlay == "none":
        GEO_OVERLAY_LEVEL = None
        GEO_OVERLAY = None
    elif args.overlay:
        GEO_OVERLAY_LEVEL = args.overlay
        GEO_OVERLAY = None
    elif sub:
        # 限定到某个省或市时，省界已无参照价值：整幅图都在同一个省内，
        # 省界不过是图幅的外框。此时默认不叠，要叠更细一级的界须显式指定
        GEO_OVERLAY_LEVEL = None
        GEO_OVERLAY = None
        print("     范围限定到 %s，已默认不叠行政界（如需叠加请用 --overlay）"
              % sub)
    if args.lw is not None:
        LW_BORDER = args.lw
    if args.lw_overlay is not None:
        LW_OVERLAY = args.lw_overlay
    if args.fig_size:
        FIG_WIDTH, FIG_HEIGHT = args.fig_size
    if args.labels:
        SHOW_LABELS = True
    if args.no_metrics:
        SHOW_METRICS = False

    GEO_LEVEL = lv
    GEO_SUBSET = sub
    # 自检依赖指标块与色条的固定占位，开启标注会挪动布局，故有标注时不检查
    CHECK_OVERLAP = not SHOW_LABELS

    os.makedirs(OUT_DIR, exist_ok=True)

    gdf = load_geo()
    values = VALUE_BY_NAME if VALUE_BY_NAME is not None else make_mock_values(gdf)
    gdf = attach_values(gdf, values)

    fig = plot_choropleth(gdf)

    svg_name, png_name = auto_out_names(lv, sub, args.out)
    out_path = os.path.join(OUT_DIR, svg_name)
    fig.savefig(out_path, format="svg", bbox_inches="tight", facecolor="white")

    preview_path = os.path.join(OUT_DIR, png_name)
    fig.savefig(preview_path, format="png", dpi=600,
                bbox_inches="tight", facecolor="white")
    plt.close(fig)

    print("[OK] svg: " + svg_name)
    print("[OK] png: " + png_name)
    print("     dir: " + OUT_DIR)


if __name__ == "__main__":
    main()
