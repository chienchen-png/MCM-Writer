# -*- coding: utf-8 -*-
"""
D9.2 格网地图

把每个行政区画成等大的方块，按地理相对位置摆放，颜色深浅编码数值。

与 D9.1 面量图的根本区别在**面积是否参与编码**。面量图中面积大的单元占据
更多视觉权重，即使数值不突出也会主导读者的印象。中国的情形尤为突出：
新疆西藏内蒙古青海四省区合计约占国土面积一半，而经济类指标往往偏低，面
量图会让读者高估其代表性。格网地图让每个单元占据相同面积，各单元的视觉
权重相等，格局的比较因此更公允。

代价是牺牲真实形状与面积，读者无法从图中判断实际地理范围。故格网地图
**必须保留单元名称**，且相邻关系须尽量与真实地理一致。

布局表是手工设计的，保持地理相对位置，不代表实际面积。布局随粒度切换：
省级用内置的中国省级布局，市级与县级用对应地区的布局。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import argparse
import json
import os
import re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap, to_rgb
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Rectangle, Patch

import mapclassify


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D9.2_格网地图.svg"
PREVIEW_NAME = "D9.2_格网地图.png"

# 粒度，取 province、city 或 county
GEO_LEVEL = "province"

# 布局来源，取 auto 或 table
#   auto   按真实地理坐标自动生成布局。可用于任意地区，只需给出上级代码
#   table  用下方手工编写的布局表。适合需精细调整方位与相邻关系的场合
LAYOUT_MODE = "auto"

# 自动布局的范围限定，取六位行政区划代码，置 None 则用该粒度的全部单元
# 例：绘制江苏各市填 "320000"，绘制广州各区填 "440100"
LAYOUT_SUBSET = None

# 自动布局的单元数上限。超过此数时布局过密、单元名无法安放，故告警
ASSIGN_MAX_UNITS = 3000

# 格网下方的空白带行数。指标块安置在这一带内，而不叠在格子上。
# 与内嵌辅图的空白带是同一思路：先腾出地方，再安置元素
BLANK_ROWS = 1.5

# 选择行列数时，画布宽高比与地理宽高比的相对权重。
# 格网要同时照顾两件事：与画布比例接近才不会留下大片空白，与地理比例
# 接近才不至于把实际的东西向与南北向关系压得过大。取一比一的折中
CANVAS_WEIGHT = 0.5

GEO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_geo")

# 中国全国图通行的 Albers 等积圆锥投影，用于自动布局时求单元形心
PROJ_AEA = ("+proj=aea +lat_1=25 +lat_2=47 +lat_0=0 +lon_0=105 "
            "+x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs")

# 数值接口。键为行政区名，值为数值。None 时按格网位置生成模拟数据
VALUE_BY_NAME = None

LABEL_VALUE = "指标值"
LABEL_CBAR = "指标值"

SCHEME = "quantiles"
K_BINS = 7
TOP_OPEN = False

CMAP = "Purples"

# 色阶的截取区间，取相对位置。顺序色带的浅端接近白色，与白底和缺失色都
# 难以区分，截去浅端一小段后最低档仍可辨识
# 顺序色带的浅端多为近白色，与白底几乎无异，也与缺失色拉不开距离，
# 读者会把最低档误认为缺数据。置 None 则按与纸面的对比度自动截取，
# 见 resolve_cmap_range；只用固定位置截取不够可靠，理由见该函数说明
CMAP_RANGE = None
CMAP_MIN_CONTRAST = 1.35  # 最低档与纸面的最小对比度
C_PAGE = "#ffffff"        # 纸面颜色，用于计算最低档的对比度
C_MISSING = "#ededed"
C_BORDER = "#333333"      # 格线用黑色系。白色格线会让方块显得彼此分离
LW_BORDER = 0.55

SHOW_METRICS = True
SHOW_CBAR = True
SHOW_LABELS = True        # 格网地图必须保留单元名，否则读者无法定位
SHORT_NAME = True         # 是否把行政区名缩短（去掉省、自治区、市等后缀）

CELL_TEXT_FS = 5.2        # 格内文字字号
METRIC_ANCHOR = (0.985, 0.025)   # 指标块置于右下角并右对齐
METRIC_ALIGN = "right"

FIG_WIDTH = 6.89
FIG_HEIGHT = 4.60
# 色条所占的列。其左侧要留出轴标题的宽度，故格网可用宽度到 CBAR_LABEL_GAP 为止
CBAR_LEFT = 0.930
CBAR_LABEL_GAP = 0.042
CBAR_WIDTH = 0.021
CBAR_BOTTOM = 0.200
CBAR_HEIGHT = 0.700
MARGIN = dict(left=0.005, right=0.995, top=0.995, bottom=0.005)
CHECK_OVERLAP = True

# 指标块的行数，含标题行，用于估算所需空白带的高度
METRIC_LINES = 5

# 格内文字的字号下限。低于此值文字已不可辨，脚本会告警并建议换粗粒度
CELL_TEXT_FS_FLOOR = 4.0


# ============================================================================
# 布局表
# ============================================================================
# 坐标为 (列, 行)，行号自上而下计数。布局为手工设计，保持地理相对位置：
# 东北三省纵向列于右上，新疆在左上，西藏在左下，东南沿海在右下。
# 台湾置于福建东侧，港澳置于广东南侧，与真实方位一致。

GRID_PROVINCE = {
    "黑龙江省": (7, 1),
    "吉林省": (7, 2),
    "辽宁省": (6, 3),
    "新疆维吾尔自治区": (1, 4), "内蒙古自治区": (4, 4),
    "北京市": (5, 4), "天津市": (6, 4),
    "甘肃省": (2, 5), "宁夏回族自治区": (3, 5), "山西省": (4, 5),
    "河北省": (5, 5), "山东省": (6, 5),
    "西藏自治区": (1, 6), "青海省": (2, 6), "陕西省": (3, 6),
    "河南省": (4, 6), "江苏省": (5, 6), "上海市": (6, 6),
    "四川省": (2, 7), "重庆市": (3, 7), "湖北省": (4, 7),
    "安徽省": (5, 7), "浙江省": (6, 7),
    "云南省": (1, 8), "贵州省": (2, 8), "湖南省": (3, 8),
    "江西省": (4, 8), "福建省": (5, 8), "台湾省": (6, 8),
    "广西壮族自治区": (1, 9), "广东省": (2, 9),
    "海南省": (1, 10), "香港特别行政区": (2, 10), "澳门特别行政区": (3, 10),
}

GRID_CITY = {
    "清远市": (2, 1), "韶关市": (3, 1), "河源市": (4, 1), "梅州市": (5, 1),
    "肇庆市": (1, 2), "佛山市": (2, 2), "广州市": (3, 2), "惠州市": (4, 2),
    "汕尾市": (5, 2), "揭阳市": (6, 2),
    "云浮市": (1, 3), "江门市": (2, 3), "东莞市": (3, 3),
    "汕头市": (6, 3), "潮州市": (7, 3),
    "阳江市": (1, 4), "茂名市": (2, 4), "湛江市": (3, 4), "中山市": (4, 4),
    "珠海市": (5, 4), "深圳市": (6, 4),
}

GRID_COUNTY = {
    "从化区": (2, 1), "增城区": (3, 1),
    "花都区": (1, 2), "白云区": (2, 2), "黄埔区": (3, 2),
    "荔湾区": (1, 3), "越秀区": (2, 3), "天河区": (3, 3),
    "海珠区": (2, 4), "番禺区": (3, 4),
    "南沙区": (2, 5),
}

GRID_LAYOUTS = {
    "province": GRID_PROVINCE,
    "city": GRID_CITY,
    "county": GRID_COUNTY,
}

# 民族名称，用于辨识民族自治地方的名称
# 列举而不做正那么匹配：民族名与地名都是汉字，长度也相近，正那么无法判定
# 各占几字。实测用「若干汉字加族」的泛式会把恩施土家族苗族自治州缩成「恩」
# 表内只列民族名本身，不含「族」字。自治地方的名称对族字取舍不一，
# 恩施土家族苗族自治州带族字，博尔塔拉蒙古自治州与内蒙古自治区则不带，
# 故匹配时族字定为可选
ETHNIC_NAMES = [
    "维吾尔", "柯尔克孜", "鄂温克", "鄂伦春", "达斡尔", "乌孜别克",
    "塔吉克", "塔塔尔", "俄罗斯", "撒拉", "保安", "裕固", "土家",
    "哈尼", "布依", "朝鲜", "傈僳", "拉祜", "东乡", "纳西", "景颇",
    "仫佬", "布朗", "毛南", "仡佬", "锡伯", "阿昌", "普米", "德昂",
    "独龙", "赫哲", "门巴", "珞巴", "基诺", "蒙古", "白", "傣",
    "彝", "藏", "回", "苗", "瑶", "壮", "侗", "满", "畲", "黎",
    "佤", "水", "土", "羌", "怒", "京",
]
_ETHNIC_RE = re.compile(
    "^(?:(?:%s)族?)+$" % "|".join(sorted(ETHNIC_NAMES, key=len, reverse=True)))
_AUTON_RE = re.compile(r"自治[县州区旗]$")


# 缩短行政区名时去掉的后缀，按长度倒序匹配以先去掉较长的后缀
NAME_SUFFIXES = ["维吾尔自治区", "壮族自治区", "回族自治区", "特别行政区",
                 "自治区", "自治州", "自治县", "自治旗", "地区", "林区",
                 "省", "市", "县", "州", "区", "盟", "旗"]


# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_METRIC = 7.0
FS_CBAR_TICK = 6.5

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"


# ============================================================================
# 绘图函数区
# ============================================================================

# 缩短后的名称不得短于本字数。城区、矿区、郊区这类名称去掉区字只剩一字，
# 单字无法辨认，宁可保留原称
MIN_SHORT_LEN = 2


def strip_ethnic_suffix(name, min_place=2):
    """去掉民族自治地方名称中的民族名与自治后缀。

    如乳源瑶族自治县缩为乳源、连山壮族瑶族自治县缩为连山、恩施土家族苗族
    自治州缩为恩施。

    做法是先去掉结尾的自治后缀，再从右向左累计民族名，取最长的一个合法
    组合，且要求剩余的地名至少 min_place 字。要求剩余字数是为了避开
    内蒙古自治区这类名称：若把蒙古当作民族名去掉，只剩一个「内」字。

    后缀与民族名之间有无族字都可以，见 ETHNIC_NAMES 处的说明。
    """
    m = _AUTON_RE.search(name)
    if not m:
        return name

    body = name[:m.start()]
    best = None
    for k in range(1, len(body) + 1):
        if len(body) - k < min_place:
            break
        if _ETHNIC_RE.match(body[len(body) - k:]):
            best = body[:len(body) - k]
    return best if best else name


def shorten_name(name, enable=None):
    """去掉行政区名的通用后缀，便于在格内安放。

    格内空间有限，全称往往放不下。缩短后保留可识别的部分，如内蒙古自治区
    缩为内蒙古、乳源瑶族自治县缩为乳源。

    过短的名称不予缩短，见 MIN_SHORT_LEN 处的说明。
    """
    enable = SHORT_NAME if enable is None else enable
    if not enable:
        return name

    for cand in (strip_ethnic_suffix(name),
                 _strip_suffix(name)):
        if MIN_SHORT_LEN <= len(cand) < len(name):
            return cand
    return name


def _strip_suffix(name):
    """按通行后缀表去尾。"""
    for suf in NAME_SUFFIXES:
        if name.endswith(suf) and len(name) > len(suf):
            return name[: -len(suf)]
    return name


def pick_grid_shape(n, geo_aspect, canvas_aspect):
    """选定格网的列数与行数。

    遍历可能的列数，对每种取满足格位需求的最小行数，再按一个代价函数比较。
    代价由两部分构成：格网宽高比与画布宽高比的偏离，以及它与地理宽高比的
    偏离。前者过大会在画布上留下大片空白，后者过大则把实际的东西向与南北
    向关系压得过重。两项按权重折中。

    代价取比值的对数而非差值，使偏离在放大与缩小两个方向上对称。另外对
    空余格位施加小量惩罚，以减少空白格子。

    参数:
        n             单元数
        geo_aspect    地理宽高比，由选中单元的外框求得
        canvas_aspect 画布可用区域的宽高比

    返回 (列数, 行数)。
    """
    slack = 1.0 + 0.15 * min(1.0, n / 30.0)   # 单元少时不必留太多余量
    need = n * slack

    best = None
    for ncol in range(1, n + 1):
        nrow = int(np.ceil(need / ncol))
        if ncol * nrow < n:
            continue
        # 格网含四周各留的半格间距，纵向另加指标块的空白带
        asp = (ncol - 1 + 0.5) / (nrow - 1 + 0.5 + BLANK_ROWS)

        cost = CANVAS_WEIGHT * abs(np.log(asp / max(canvas_aspect, 1e-9)))
        cost += (1.0 - CANVAS_WEIGHT) * abs(np.log(asp / max(geo_aspect, 1e-9)))
        cost += 0.15 * (ncol * nrow - n) / max(n, 1)

        if best is None or cost < best[0]:
            best = (cost, ncol, nrow)

    return (best[1], best[2]) if best else (1, n)


def auto_grid_layout(codes, xs, ys, geo_aspect=None, canvas_aspect=None):
    """按真实地理坐标自动生成格网布局。

    做法分三步：先选定格网的列数与行数，再把各单元的形心按经纬度线性映射
    到理想格位，最后求解指派问题把单元分配到具体格位。

    指派采用**全局最优**而非逐单元的贪心搜索。贪心在密集区会出错：某个
    单元的邻近格位已被先处理的单元占满，只能找到一个较远的空位，造成明
    显的地理失真（如澳门被推到西南角）。全局最优以总位移最小为目标，
    能避开这类情形。

    参数:
        codes         单元名列表，顺序与 xs、ys 一致
        xs, ys        形心坐标，已投影
        geo_aspect    地理宽高比，None 时按形心跨度估算
        canvas_aspect 画布宽高比，None 时按正方形处理

    返回 (布局字典, 列数, 行数)。行列号自 1 起计。
    """
    n = len(codes)
    if n == 0:
        return {}, 1, 1

    span_x = float(xs.max() - xs.min()) or 1.0
    span_y = float(ys.max() - ys.min()) or 1.0
    if geo_aspect is None:
        geo_aspect = span_x / span_y
    if canvas_aspect is None:
        canvas_aspect = geo_aspect

    ncol, nrow = pick_grid_shape(n, geo_aspect, canvas_aspect)

    # 理想格位，为连续值。行号自上而下计数，故纵轴取反，使 v 小者对应北方
    u = (xs - xs.min()) / span_x * (ncol - 1)
    v = (ys.max() - ys) / span_y * (nrow - 1)

    layout = assign_by_rows(codes, u, v, ncol, nrow)
    return layout, ncol, nrow


def assign_by_rows(codes, u, v, ncol, nrow):
    """按纬度分层后逐层指派的格网布局。

    先把单元按纬度从北到南排序，切成行数相等的连续层，每层对应格网的一
    行；再在每层内按经度求解一维指派，把单元分配到该行的各列。

    为何不用二维的全局最优指派：它只以总位移最小为目标，不保证相对次序。
    实测出现过辽宁（北纬四十二度）被排到吉林（北纬四十四度）以北的情形，
    这类颠倒读者一看便知，危害大于单格位置的微小偏差。

    分层指派之所以能保证次序，靠两点：按纬度分层使南北次序不可能颠倒；
    而逐层的一维指派在平方代价下，最优解本身即保持东西次序。两个方向的
    相对位置因此都与地理一致。

    另有一个附带好处：逐层指派的计算量随单元数近似线性增长，不会像二维
    指派那样在单元过千时变得不可用。

    参数:
        codes 单元名列表，顺序与 u、v 一致
        u     横向的理想格位，为连续值，已归一化到格位范围
        v     纵向的理想格位。**小值对应北方**，因为行号自上而下计数，
              第一行位于图幅上方
        ncol  列数
        nrow  行数

    返回布局字典。
    """
    from scipy.optimize import linear_sum_assignment

    n = len(codes)
    # 按 v 升序即由北向南，使第一行对应最北的单元
    order = np.argsort(np.asarray(v, dtype=float))

    # 切成 nrow 层，每层人数尽量相等。末层吸收余数
    cuts = np.linspace(0, n, nrow + 1).round().astype(int)

    layout = {}
    for r in range(nrow):
        idx = order[cuts[r]:cuts[r + 1]]
        if idx.size == 0:
            continue

        cols = np.arange(ncol, dtype=float)
        cost = (np.asarray(u, dtype=float)[idx][:, None] - cols[None, :]) ** 2
        rows_, cols_ = linear_sum_assignment(cost)

        for i, j in zip(rows_, cols_):
            layout[codes[idx[i]]] = (int(cols[j]) + 1, r + 1)

    return layout


def build_auto_layout(level=None, subset=None):
    """读取真实边界，按形心生成自动布局，并返回各单元的形心坐标。

    形心取**最大部件的中心**，而非整个几何的外框中心。沿海省份的几何含大量
    岛屿，外框中心会被拉向海域（如海南省含三沙，外框中心落至北纬十二度，
    远偏离海南岛）。取最大部件的中心才能代表该单元的实际主体位置。

    自动生成的布局是起点而非终点。脚本会把结果按可粘贴的字典格式打印，
    供调整相邻关系后写入 GRID_LAYOUTS。
    """
    import geopandas as gpd
    from shapely.geometry import MultiPolygon

    level = GEO_LEVEL if level is None else level
    subset = LAYOUT_SUBSET if subset is None else subset
    path = os.path.join(GEO_DIR, {
        "province": "china_provinces.json",
        "city": "china_cities.json",
        "county": "china_districts.json",
    }[level])
    if not os.path.exists(path):
        raise FileNotFoundError("边界数据不存在：" + path)

    g = gpd.read_file(path)
    if g.crs is None:
        g = g.set_crs("EPSG:4326")

    # 九段线只表示海域主张，无行政面积，不参与格网布局
    if "adchar" in g.columns:
        g = g[g["adchar"].astype(str) != "JD"]

    codes_all = g["adcode"].astype(str)
    if subset:
        s = str(subset)
        if level == "province":
            keep = codes_all == s
        else:
            plen = 2 if s.endswith("0000") else (4 if s.endswith("00") else 6)
            if level == "city":
                plen = min(plen, 2)
            keep = codes_all.str[:plen] == s[:plen]
        g = g[keep]
        if len(g) == 0:
            raise ValueError("LAYOUT_SUBSET=%s 在粒度 %s 下未匹配到任何单元"
                             % (subset, level))

    gp = g.to_crs(PROJ_AEA).copy()

    # 取最大部件的中心。部件按面积降序，首个即主体
    def main_part_center(geom):
        if geom is None or geom.is_empty:
            return (np.nan, np.nan)
        parts = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
        main = max(parts, key=lambda p: p.area)
        c = main.centroid
        return (c.x, c.y)

    centers = [main_part_center(geom) for geom in gp.geometry]
    xs = np.array([c[0] for c in centers], dtype=float)
    ys = np.array([c[1] for c in centers], dtype=float)
    names = g["name"].astype(str).tolist()

    ok = np.isfinite(xs) & np.isfinite(ys)
    if not ok.all():
        names = [n for n, k in zip(names, ok) if k]
        xs, ys = xs[ok], ys[ok]

    # 地理宽高比取选中单元的外框，而非形心跨度。形心跨度比实际范围窄，
    # 用它估算会把狭长的地区算得偏方正
    sel = gp[g["name"].astype(str).isin(set(names))]
    if len(sel):
        b = sel.total_bounds
        span_bx = max(float(b[2] - b[0]), 1.0)
        span_by = max(float(b[3] - b[1]), 1.0)
    else:
        b = gp.total_bounds
        span_bx = max(float(b[2] - b[0]), 1.0)
        span_by = max(float(b[3] - b[1]), 1.0)
    geo_aspect = span_bx / span_by

    # 画布可用区域的宽高比
    canvas_aspect = canvas_w_in() / max(canvas_h_in(), 1e-9)

    layout, ncol, nrow = auto_grid_layout(names, xs, ys, geo_aspect,
                                          canvas_aspect)
    print("     自动布局：%d 个单元排为 %d 列乘 %d 行"
          "（按最大部件中心定位，兼顾地理与画布比例）"
          % (len(names), ncol, nrow))
    print_layout_table(layout)
    return layout, xs, ys


def canvas_w_in():
    """画布中可供格网使用的宽度，单位英寸。色条及其轴标题占用的宽度已扣除。"""
    return max((CBAR_LEFT - CBAR_LABEL_GAP - MARGIN["left"]), 0.5) * FIG_WIDTH


def canvas_h_in():
    """画布中可供格网使用的高度，单位英寸。"""
    return max((MARGIN["top"] - MARGIN["bottom"]), 0.5) * FIG_HEIGHT


def print_layout_table(layout):
    """按可粘贴的字典格式打印布局，供写入 GRID_LAYOUTS 后手工调整。"""
    print("     布局表（可直接粘贴，再做手工微调）：")
    items = list(layout.items())
    for i in range(0, len(items), 4):
        chunk = items[i:i + 4]
        print("        " + " ".join('"%s": %s,' % (k, v) for k, v in chunk))


def make_mock_values(names, layout, seed=42):
    """按格网位置生成模拟数值。

    用列号作主要驱动、行号作次要驱动，复现东部或南部偏高、西部或北部偏低
    的格局，使格网地图呈现可读的分布形态。真实使用时传入 VALUE_BY_NAME。
    """
    rng = np.random.default_rng(seed)
    cols = np.array([layout[n][0] for n in names], dtype=float)
    rows = np.array([layout[n][1] for n in names], dtype=float)

    east = (cols - cols.min()) / max(cols.max() - cols.min(), 1.0)
    south = (rows - rows.min()) / max(rows.max() - rows.min(), 1.0)
    base = 16.0 * np.exp(2.0 * east) * (0.80 + 0.40 * south)
    vals = base * rng.lognormal(0.0, 0.32, base.size)
    return dict(zip(names, vals.tolist()))


def classify(values, scheme=None, k=None):
    """按指定方法分箱，返回档边界。与 D9.1 同一实现，模板各自独立不互导。"""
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


def fmt_ticks(bounds, top_open=False):
    """把档边界格式化为色条刻度标签，刻度取各档上界。"""
    labs = []
    n = len(bounds) - 1
    for i in range(1, len(bounds)):
        labs.append("%.2f +" % bounds[i] if (top_open and i == n)
                    else "%.2f" % bounds[i])
    return labs


def rel_luminance(face):
    """相对亮度，按 WCAG 定义。先对各通道做伽马校正再按感知权重加权。

    简单的加权平均在高饱和色上会误判，故用带伽马校正的相对亮度。
    """
    face = to_rgb(face) if isinstance(face, str) else face

    def f(c):
        c = float(c)
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = f(face[0]), f(face[1]), f(face[2])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def text_color_for(face):
    """按格底亮度选择格内文字颜色。

    深色块上的黑字不可读，浅色块上的白字同样不可读，故文字颜色须随底色
    切换。取舍标准是对比度：分别算出白字与黑字的对比度，取较高的一方，
    而不用固定亮度阈值。固定阈值在中等明度的色块上会选错。
    """
    lum = rel_luminance(face)
    white_contrast = 1.05 / (lum + 0.05)
    black_contrast = (lum + 0.05) / 0.05
    return "#ffffff" if white_contrast >= black_contrast else "#1f1f1f"


def resolve_cmap_range(base, n_bins=None, rng=None, min_contrast=None):
    """定出色带的截取区间，必要时自动加深最低档。

    返回 (下界, 上界) 两个相对位置。

    自动定的做法是从浅端起步逐步加深，取第一个使最低档与纸面的对比度
    达标的位置。只看名义位置不够：不同色带的明度曲线不同，同一个位置在
    Purples 上得到的颜色比在 Blues 上淡得多；同一色带在档数多时每档也更
    淡，故固定位置在大档数下会失效。按对比度判定则与色带与档数都无关。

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


def contrast_ratio(rgb, other):
    """算两色之间的对比度，取值自一至二十一。"""
    l1, l2 = rel_luminance(rgb), rel_luminance(other)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def draw_grid(ax, layout, values, bounds):
    """绘制格网地图。

   每个单元画一个等大的方块，方块之间留极窄的黑色格线作为界线。等大是本图的
    核心：面积不参与编码，所有单元的视觉权重相同。格线用黑色系而非白色，
    使各单元连成一片，同时提供格子的轮廓参照。

    返回配色对象，供色条使用。
    """
    names = list(layout.keys())
    n_bins = len(bounds) - 1
    base = plt.get_cmap(CMAP)
    lo, hi = resolve_cmap_range(base, n_bins)
    cmap = ListedColormap(base(np.linspace(lo, hi, max(n_bins, 1))),
                          name="%s_trunc" % CMAP)
    norm = BoundaryNorm(bounds, ncolors=n_bins, clip=True)

    cols = np.array([layout[n][0] for n in names], dtype=float)
    rows = np.array([layout[n][1] for n in names], dtype=float)
    # 行号自上而下计数，绘图时取负值使第一行位于上方
    y = -rows

    faces = {}
    for i, nm in enumerate(names):
        v = values.get(nm, np.nan)
        if np.isfinite(v):
            face = cmap(norm(v))
        else:
            face = matplotlib.colors.to_rgba(C_MISSING)
        faces[nm] = face

        ax.add_patch(Rectangle((cols[i], y[i]), 1.0, 1.0,
                               facecolor=face, edgecolor=C_BORDER,
                               linewidth=LW_BORDER, zorder=2))

    ax.set_xlim(cols.min() - 0.25, cols.max() + 1.25)
    # 下方多留一段空白带，供指标块使用。不这样留，指标文字会叠在格子上
    ax.set_ylim(y.min() - 0.25 - BLANK_ROWS, y.max() + 1.25)
    # 用 box 模式。坐标区外框已由 plot_grid_map 按格网比例设定，此处无需
    # 再让数据范围去迁就外框。若用 datalim 模式，数据范围会被拉伸以填满
    # 外框，反而在格网两侧造出新的空白
    ax.set_aspect("equal")
    ax.set_axis_off()
    # 填色随返回，供格内文字按底色亮度选色
    return ScalarMappable(cmap=cmap, norm=norm), faces


def draw_cell_labels(ax, layout, faces=None, cell_in=None):
    """在格内标注单元名，返回各格所用的字号。

    格网地图牺牲了真实形状，读者无法凭轮廓判断是哪个单元，故单元名是本图
    的必需元素，不可省略。

    字号按格子的实际边长反算。汉字近于正方，每个字约占一个字号的高度与
    宽度，故可容纳的字号约为格宽除以字数。按实数计算而非按字数分档，
    是因为同样四字的名称在宽格与窄格里能用的字号相差很多。

    文字颜色按格底亮度选，深色格用白字、浅色格用黑字，保证两种情形下都
    可读。
    """
    if not SHOW_LABELS:
        return []

    used = []
    for nm, (col, row) in layout.items():
        text = shorten_name(nm)
        fs = CELL_TEXT_FS
        if cell_in:
            fs = min(fs, cell_in * 0.90 * 72.0 / max(len(text), 1))
        color = text_color_for(faces[nm]) if faces else "#1f1f1f"
        ax.text(col + 0.5, -row + 0.5, text, fontsize=fs, color=color,
                ha="center", va="center", zorder=4)
        used.append(fs)
    return used


def warn_cell_font(used, ax=None):
    """格内字号过小时告警。

    单元名是本图的必需元素，字号小到不可辨时图的可用性下降。此时应改用
    更粗的粒度（县→市→省），或调大图幅尺寸。
    """
    if not used:
        return
    fs = min(used)
    if fs < CELL_TEXT_FS_FLOOR:
        print("     [告警] 格内文字最小字号 %.2f 磅，低于 %.1f 磅的下限，"
              "读者难以辨读。建议改用更粗的粒度，或调大 FIG_WIDTH 与 FIG_HEIGHT"
              % (fs, CELL_TEXT_FS_FLOOR))


def draw_metric_block(ax, values, anchor=None, title=None):
    """绘制指标块。与 D9.1 同一实现，模板各自独立不互导。"""
    anchor = METRIC_ANCHOR if anchor is None else anchor
    v = np.asarray(list(values.values()), dtype=float)
    v = v[np.isfinite(v)]
    if v.size == 0:
        return

    lines = []
    if title:
        lines.append(title)
    lines += ["均值 %.2f" % float(np.mean(v)),
              "中位数 %.2f" % float(np.median(v)),
              "标准差 %.2f" % float(np.std(v, ddof=1)) if v.size > 1
              else "标准差 -",
              "单元数 %d" % v.size]

    ax.text(anchor[0], anchor[1], "\n".join(lines),
            transform=ax.transAxes, fontsize=FS_METRIC, color="#1f1f1f",
            fontweight="bold", ha=METRIC_ALIGN, va="bottom",
            linespacing=1.45, zorder=9)


def plan_grid_frame(layout):
    """规划格网的坐标区外框，并为色条与指标块预留空间。

    三件事在同一个循环里相互牵制：格网的宽高比决定坐标区外框的尺寸，外框
    尺寸又决定每格的高度，而每格高度又决定安置指标块需要的空白带宽度。故
    先假定一个空白带，算出外框，再据以修正空白带，迭代几次即收敛。

    返回一个字典，含外框位置与尺寸、行列范围、每格边长、空白带宽度。
    """
    cs = [c for c, _r in layout.values()]
    rs = [r for _c, r in layout.values()]
    ncol = max(cs) - min(cs) + 1
    nrow = max(rs) - min(rs) + 1

    av_w, av_h = canvas_w_in(), canvas_h_in()
    # 指标块所需高度，按行数与字号估算，另加少量余量
    text_h_in = FS_METRIC * 1.45 * METRIC_LINES / 72.0 + 0.05

    strip = BLANK_ROWS
    w_in = h_in = 1.0
    for _ in range(5):
        total_h = (nrow - 1) + 0.5 + strip
        grid_aspect = ((ncol - 1) + 0.5) / total_h
        if av_w / av_h > grid_aspect:
            h_in, w_in = av_h, av_h * grid_aspect
        else:
            w_in, h_in = av_w, av_w / grid_aspect
        in_per_cell = h_in / total_h
        new_strip = text_h_in / max(in_per_cell, 1e-9)
        if abs(new_strip - strip) < 1e-3:
            strip = new_strip
            break
        strip = new_strip

    total_h = (nrow - 1) + 0.5 + strip
    grid_aspect = ((ncol - 1) + 0.5) / total_h
    if av_w / av_h > grid_aspect:
        h_in, w_in = av_h, av_h * grid_aspect
    else:
        w_in, h_in = av_w, av_w / grid_aspect

    return {
        "ncol": ncol,
        "nrow": nrow,
        "strip": strip,
        "x_lo": min(cs) - 0.25,
        "x_hi": max(cs) + 1.25,
        "y_lo": -max(rs) - 0.25 - strip,
        "y_hi": -min(rs) + 1.25,
        "w_in": w_in,
        "h_in": h_in,
        "cell_in": w_in / ((ncol - 1) + 0.5),
    }


def plot_grid_map(layout, values):
    """绘制格网地图并组装色条、指标块与图例。"""
    vals = np.array([values.get(n, np.nan) for n in layout], dtype=float)
    if not np.isfinite(vals).any():
        raise ValueError("无有效数值可绘制")

    bounds = classify(vals)

    fig = plt.figure(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    plan = plan_grid_frame(layout)
    ax_w = plan["w_in"] / FIG_WIDTH
    ax_h = plan["h_in"] / FIG_HEIGHT
    ax_l = MARGIN["left"] + (canvas_w_in() / FIG_WIDTH - ax_w) / 2.0
    ax_b = MARGIN["bottom"] + (canvas_h_in() / FIG_HEIGHT - ax_h) / 2.0
    ax = fig.add_axes([ax_l, ax_b, ax_w, ax_h])

    sm, faces = draw_grid(ax, layout, values, bounds)
    warn_cell_font(draw_cell_labels(ax, layout, faces, plan["cell_in"]),
                   ax=ax)

    if SHOW_CBAR:
        # 色条置于固定列，纵向对齐格子的区域，避开下方的空白带。
        # 位置固定而非紧跟格网，是因为其标签要占宽度，紧跟会把标签压在格子上
        y_lo, y_hi = plan["y_lo"], plan["y_hi"]
        strip_frac = plan["strip"] / max(y_hi - y_lo, 1e-9)
        cax_b = ax_b + ax_h * strip_frac
        cax_h = ax_h * (1.0 - strip_frac) * 0.985
        cax = fig.add_axes([CBAR_LEFT, cax_b, CBAR_WIDTH, cax_h])
        cbar = fig.colorbar(sm, cax=cax, ticks=bounds[1:])
        cbar.ax.set_yticklabels(fmt_ticks(bounds, TOP_OPEN),
                                fontsize=FS_CBAR_TICK)
        cbar.ax.yaxis.set_ticks_position("right")
        cbar.ax.yaxis.set_label_position("left")
        cbar.ax.tick_params(length=2.2, width=0.6, pad=1.8)
        cbar.outline.set_linewidth(0.6)
        cbar.set_label(LABEL_CBAR, fontsize=FS_AXIS, labelpad=3.0)

    if SHOW_METRICS:
        draw_metric_block(ax, values, title=LABEL_VALUE)

    # 缺失单元图例
    n_missing = int((~np.isfinite(vals)).sum())
    if n_missing > 0:
        ax.legend(handles=[Patch(facecolor=C_MISSING, edgecolor=C_BORDER,
                                 linewidth=LW_BORDER,
                                 label="数据缺失 (%d)" % n_missing)],
                  loc="lower right", fontsize=FS_TICK, frameon=False,
                  handlelength=1.1, handleheight=1.1,
                  handletextpad=0.45, borderaxespad=0.6)

    print("     粒度 %s，单元 %d，缺失 %d，共 %d 档"
          % (GEO_LEVEL, len(layout), n_missing, len(bounds) - 1))
    print("     档界: " + " | ".join("%.2f" % b for b in bounds))

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def lookup_region_name(adcode):
    """按行政区划代码反查地区名，用于自动命名输出文件。"""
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


def auto_out_names(level, subset, given=None):
    """按范围与粒度自动生成输出文件名，避免多次运行彼此覆盖。

    两段依次为范围与粒度：范围取「全国」或地区名，粒度取省级、市级、县级。
    与 D9.1 的命名规则一致，同一批图放在一起时便于对照。
    """
    if given:
        return given + ".svg", given + ".png"

    base = os.path.splitext(OUT_NAME)[0]
    lv_lab = {"province": "省级", "city": "市级", "county": "县级"}
    base += "_" + (lookup_region_name(subset) if subset else "全国")
    base += "_" + lv_lab.get(level, level)
    return base + ".svg", base + ".png"


def parse_args(argv=None):
    """解析命令行参数。参数优先于文件顶部的模块常量。"""
    ap = argparse.ArgumentParser(
        description="绘制格网地图。不传参数时按文件顶部的模块常量运行",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例：\n"
               "  python D9.2_格网地图.py --level city --subset 320000\n"
               "  python D9.2_格网地图.py --level county --subset 440100\n")
    ap.add_argument("--level", choices=["province", "city", "county"],
                    help="行政粒度，默认取模块常量 GEO_LEVEL")
    ap.add_argument("--subset", help="限定范围的六位行政区划代码")
    ap.add_argument("--no-labels", action="store_true",
                    help="不标注单元名，仅色块")
    ap.add_argument("--table", action="store_true",
                    help="改用手工布局表而非自动布局")
    ap.add_argument("--out", help="输出文件名前缀")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    global GEO_LEVEL, LAYOUT_SUBSET, SHOW_LABELS, LAYOUT_MODE
    lv = args.level or GEO_LEVEL
    sub = args.subset if args.subset else LAYOUT_SUBSET
    GEO_LEVEL = lv
    LAYOUT_SUBSET = sub
    if args.no_labels:
        SHOW_LABELS = False
    if args.table:
        LAYOUT_MODE = "table"

    os.makedirs(OUT_DIR, exist_ok=True)

    if LAYOUT_MODE == "auto":
        layout, _xs, _ys = build_auto_layout()
    else:
        if lv not in GRID_LAYOUTS:
            raise ValueError("手工布局表不含粒度 %s，请改用自动布局" % lv)
        layout = GRID_LAYOUTS[lv]

    names = list(layout.keys())
    values = (VALUE_BY_NAME if VALUE_BY_NAME is not None
              else make_mock_values(names, layout))

    fig = plot_grid_map(layout, values)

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
