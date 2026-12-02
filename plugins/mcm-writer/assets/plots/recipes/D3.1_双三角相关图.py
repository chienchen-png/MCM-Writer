# -*- coding: utf-8 -*-
"""
D3.1 相关矩阵连线图

**一个图型，两个形态**。两形态共用同一套工具（相关、曼特尔检验、分档、色带）与同一
套深色撞色发散色带，差别在矩阵的数目、格内是否写字、连线带不带符号通道。

| 形态 | 矩阵 | 格内 | 连线 |
| :--- | :--- | :--- | :--- |
| dual 双三角错开 | 一个方阵载两个样本组 | 不写 | 弧线，两束各朝一侧张开 |
| single 单一下三角 | 三角矩阵载一组变量的两两相关 | 写数值与星号 | 显著者弧、不显著者直线，线型表正负 |

两形态都在矩阵之外放若干「对象」，用曼特尔检验连出「哪些因子与对象关联得紧」。这是
它们的共同骨架，也是它们合成一个编号的理由：换的是版面与通道，不是信息任务。

--------------------------------------------------------------------- dual

一行环境因子在两个样本组下各有一套相关系数矩阵。矩阵是对称的，**一套完整方阵有一半
是冗余的**；本图把两个三角**对角错开**放置，中间空出一条斜带，带上放两个测试对象节点，
弧线自各组的各因子连到节点：

    左下三角   第一个样本组（列名在下方、行名在左侧）
    右上三角   第二个样本组（列名在上方、行名在右侧）
    中间斜带   两个测试对象节点，弧线自两组的各因子连到两节点

**为什么错开而不是并排放两个方阵。** 错开使两个三角的空缺区（左矩阵的右上、右矩阵
的左下）相对，中间自然让出一条斜带；节点与弧线落在带内，既不长距离穿越矩阵，也不
额外占版面。并排放则要在图外另辟一块放网络，图会散成两半。

**坐标与朝向**：行自上而下、列自左向右，故格 (i, j) 画在 (j, i)。左下三角取 i 不小于
j（对角线及其下方），右上三角取 i 不大于 j（对角线及其上方）。纵坐标向下增大，与屏幕
一致，行号可直接用作纵坐标——**这一点弄反会让两个三角的朝向整个颠倒，且高度会算成
负数**。

四类信息分属四个通道，互不混用：

| 通道 | 编码 |
| :--- | :--- |
| 方格填色 | 皮尔逊相关的正负（发散色带，**正为深藏青、负为深砖红**） |
| 方格边长 | 皮尔逊相关的强度（弱相关的格留出白边） |
| 弧线颜色 | 曼特尔检验的显著性（四档，不显著者用浅灰后退） |
| 弧线粗细 | 曼特尔相关的强度（三档） |

**两组必须共用一套色阶。** 各自归一化后，两个三角的深浅分布都会与本组数据对齐，
看起来差不多，而「两组差在哪里」正是本图要回答的问题。

------------------------------------------------------------------- single

变量两两相关写在格内，成**严格下三角**（对角留白），右侧放若干对象，直线与弧线自各
变量的对角格连到对象。五个通道：

| 通道 | 编码 |
| :--- | :--- |
| 方格填色 | 相关系数（同一套发散色带与色条） |
| 格内文字 | 相关系数的数值与显著性星号（按底色对比度择色） |
| 连线颜色 | 曼特尔检验的显著性（三档） |
| 连线粗细 | 曼特尔相关的强度（三档） |
| 连线线型 | 曼特尔相关的符号（**正实线、负虚线**） |

**为什么这一形态要多一条线型通道。** 显著性只分三档、色相只有两个，符号必须另有通道
才能读出来；主形态的色相有四档、已够用，也就没做。

**对角格留白**（`SINGLE_SHOW_DIAGONAL` 为假时）。相关系数与自身恒为一，无信息量却是
每块里最深的格；对角格同时又是连线的起点，留白后连线才有了可见的出发点。

------------------------------------------------------------------ 共同要点

**曼特尔检验对每个因子分别做，不按整组做。** 按整组算时，同一组对同一对象只有一组 r
与 p，各条连线会共用一种颜色与线宽，彼此分不出差别；而「哪些因子与对象关系更强」正是
本图要回答的问题。

**连线不删，不显著者也画出。** 只留显著的连线图面更简洁，但读者无法判断「没有线」
是因为不显著还是因为未做检验。浅灰的线使读者一眼看出整体格局，也看出哪些关系其实
不成立。

**造模拟数据前先标定曼特尔 r 与普通相关的换算关系**（见 `make_data_single` 的说明）：
曼特尔 r 远小于普通相关，按直觉造数会让四十二条线全部落进不显著档。

运行方式：直接执行本脚本（默认 dual 形态），加 `--single` 或 `--dual` 可临时切换。
无需任何外部数据文件。输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件，文件名按形态
加后缀。
"""

import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.lines import Line2D
from matplotlib.path import Path


# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
# 输出文件名按形态加后缀。两形态共用一套色带与通道分配，放在一起看是一套图，
# 但它们是两张不同的图，文件名必须分得开，否则后者会盖掉前者
OUT_BASE = "D3.1_相关矩阵连线图"

SEED = 42

# 版式形态。两形态共用同一批工具（相关、曼特尔检验、分档、色带）与同一套套色带，
# 差别在矩阵的数目、格内是否写字、连线带不带符号通道
#   dual   双三角错开：一个方阵载两个样本组，弧线连两个测试对象，格内不写字
#   single 单一下三角：变量两两相关写在格内，直线连若干外部对象，线型表符号
LAYOUT = "dual"

# 两个样本组。顺序即版式：第一个放**左下三角**，第二个放**右上三角**
SAMPLE_GROUPS = ["With N", "Without N"]
GROUP_N = [24, 24]          # 各组的样本量。八个处理乘三次重复，故二十四

# 环境因子。顺序即矩阵的行列顺序，按惯例把 pH 与养分指标排在前
VARIABLES = ["pH", "TN", "AN", "TP", "AP", "E-Ca", "E-Mg", "SOC", "AK"]

# 中间的两个测试对象。第一个在上、第二个在下
TARGETS = ["Composition", "Keystone taxa"]

# ---- 单三角形态的参数 ----

# 变量。顺序即矩阵的行列顺序。与主形态不共用一套变量：两形态演示的场合不同，
# 这一形态更适合「一批理化指标加若干样本」这类结构，变量数也多（下三角格内写字
# 要够宽，九个变量已经接近下限）
SINGLE_VARS = ["N", "P", "K", "Ca", "Mg", "S", "Al", "Fe", "Mn", "Zn", "Mo",
               "Baresoil", "Humdepth", "pH"]

# 外部对象，在矩阵右侧自上而下排列
SINGLE_TARGETS = ["Spec01", "Spec02", "Spec03"]

# 格内是否写数值与显著性星号。写出来使读者不必凭颜色反查色条，但变量多时格小、
# 会拥挤；与格边长一起判断，格边长不足约 0.22 英寸时应关闭
SINGLE_SHOW_VALUES = True
# 对角格是否作图。相关系数与自身恒为一，无信息量却是每块里最深的格
SINGLE_SHOW_DIAGONAL = False
# 格内相关的种类，取 spearman 或 pearson
SINGLE_CORR_KIND = "spearman"

# 数值接口。置 None 时生成模拟观测，以便模板独立运行。
# 格式：{样本组名: {变量名: 一维数组, ...}, ...}
DATA = None
# 曼特尔结果接口。置 None 时由 DATA 现算。
# 格式：{(样本组名, 因子名, 对象名): (曼特尔 r, 曼特尔 p)}
MANTEL = None

# 单三角形态的数值接口，格式同上（不带样本组一层）
# 格式：{变量名: 一维数组, ...} 与 {对象名: 一维数组, ...}
SINGLE_DATA = None
# 格式：{(变量名, 对象名): (曼特尔 r, 曼特尔 p)}
SINGLE_MANTEL = None

N_PERM = 1999               # 置换次数。检验的最小 p 值即为其倒数，故需多于一千才能
                            # 报出 p 小于 0.001；再高则耗时增长而区分度无益

# ---- 方格的填色 ----

# 深色撞色发散色带，**正相关为深藏青、负相关为深砖红**——两极的归属与参考图一致
# （参考图的色条自下而上为粉白蓝，即正为蓝）。两端取深、中段取暖白（不用纯白，
# 免得与纸面混为一色）：浅色端在导出 PDF 或缩小后容易发白，深色端则始终清楚
COLOR_RAMP = ["#7E1D11", "#BF5433", "#E7A98C", "#F4F3EF",
              "#A9C6E0", "#3E76AE", "#123A6B"]

VMAX_PCTL = 99.0            # 色阶上限取该分位数，避免极端系数把整片色阶压扁
VMAX = None

# ---- 方格的大小 ----

# 方格边长是否随相关系数的绝对值缩放。开启后弱相关的格留出白边，多一条表达强度
# 的通道，读者在缩小的图幅上仍能看出强弱。**因子超过约十五个时格太小、边长差
# 看不出来，应关闭**，此时只靠颜色表达
SIZE_BY_R = True
SIZE_MIN = 0.14
SIZE_MAX = 0.96

# 对角线是否置为中性灰。因子与自身的相关系数恒为一，无信息量，却是每块里颜色最深
# 的格；两个三角的对角线又都醒目，一排最深的格会把视线从有内容的格上引开
MUTE_DIAGONAL = True

# ---- 曼特尔弧线 ----

# 显著性是有序的，故用同一梯度内的四个色，但取四个不同色相以拉开档次（参考图的
# 做法）。四个色相的深度都比参考图深一档：浅绿与浅紫印出来会发白
SIG_RAMP = ["#B4622A", "#1E7A5E", "#4C4099"]   # p 的三个显著档
C_NS = "#C8C8C3"                                # 不显著，浅灰后退

P_BINS = (0.001, 0.01, 0.05)   # 曼特尔 p 的分档上界
R_BINS = (0.20, 0.40)          # 曼特尔 r 的分档上界
LINE_WIDTHS = (0.45, 1.00, 1.75)

CURVE_ALPHA_SIG = 0.95
CURVE_ALPHA_NS = 0.80
BULGE_FRAC = 0.13              # 弧线的外凸量，取两端点距离的比例。再大则长弧会绕到
                               # 节点上方再折回，看着像飘带而不像扇骨

# 弧线向哪一侧外凸。**两束各取一个固定方向，而不是两束共用同一条旋转侧**——这一条
# 是本图观感的关键。共用同一条旋转侧时，两束弧线会同向倾斜，看着是两条平行的飘带；
# 各取一侧时两束各自向外张开，中间斜带被两把扇子的外缘包成一枚外扩的三角。
# 纵坐标向下增大，故 (0, -1) 是屏幕上方、(-1, 0) 是屏幕左方
BOW_REF = {"low": (0.0, -1.0), "up": (-1.0, 0.0)}

# 不显著者画成**直线**，且线宽不随 r 分档。参考图即如此：自节点辐条般射出的极细
# 直线是未通过的检验，带弧度的粗线是通过的。直线使一束里只有少数几条抢眼，而
# 给不显著者也分档粗细，会让读者以为它们同样有强弱之分
LW_NS = 0.34

# ---- 单三角形态的曼特尔分档 ----
#
# **只分三档，不设「小于 0.001」那一档。** 两形态在这一项上不同，属于参考图本身的
# 差异，不应强行统一：可报的最小 p 值是置换次数的倒数，多一档就要把置换次数抬到
# 几千，而这一形态的橙档已经由「小于 0.01」承担了「最显著」的语义
SINGLE_P_BINS = (0.01, 0.05)
SINGLE_SIG_RAMP = ["#E08A1E", "#1E9E76"]       # 橙、绿
SINGLE_C_NS = "#C4C4C4"                        # 不显著，浅灰
SINGLE_R_BINS = (0.20, 0.40)                   # 曼特尔 r 的分档上界
SINGLE_LINE_WIDTHS = (0.30, 0.70, 1.30)
SINGLE_ALPHA_SIG = 0.95
SINGLE_ALPHA_NS = 0.42                         # 灰线淡，一束里只有少数几条抢眼
# 符号用线型编码：正相关实线、负相关虚线。**这是上一形态没有的通道**——两形态都
# 用颜色表显著性，但这一形态的色相只有两档，符号另占一线型，信息量才够
SINGLE_DASH_NEG = (0, (3.0, 2.2))              # 负相关的短虚线

# ---- 方格边框 ----

# 方格要描边。不描边时一个个色块浮在白底上，方阵的格网结构看不出来，读者无法
# 从行列位置直接读到「第 i 行第 j 列」，也就无法循格去找弧线的起端。线取细、色取
# 深灰：太浅与纸面混为一色，太深则几十条线连成的网格会盖住填色
C_CELL_EDGE = "#7f7f7f"
LW_CELL = 0.40

# ---- 版式几何，单位为格 ----

TARGET_CELL = 0.300         # 每格的边长，单位为英寸
FIG_WIDTH_MAX = 6.89        # 通栏宽度上限，超出则整体缩格

OFFSET_X_FRAC = 0.86        # 右上矩阵相对左下矩阵的横偏移，取因子数的比例
OFFSET_Y_FRAC = -0.28       # 纵偏移。**取负值**：纵坐标向下增大，上移即减

NODE_DX = (0.55, 0.90)      # 两节点的横坐标，自右上矩阵左缘起算
NODE_DY_FRAC = (0.40, 0.72)
NODE_R = 0.155

LABEL_GAP = 0.34            # 因子名距矩阵边缘
ROW_LABEL_PAD = 0.20        # 右侧因子名的左端距矩阵右缘
GROUP_BOX_GAP = 0.92        # 分组名红框距矩阵边缘

LEGEND_X = 1.10             # 图例区左端距最右侧的因子名之外
LEGEND_W = 2.60
LEGEND_ROW_H = 2.55         # 三块图例之间的纵向间隔，单位为格
CBAR_H = 2.40               # 色条高度，单位为格

# ---- 单三角形态的版式，单位为格 ----

S_LEGEND_W = 5.10           # 左侧图例区宽
S_NODE_GAP = 1.15           # 对象节点距矩阵右缘
S_NODE_Y_FRAC = (0.20, 0.66, 0.94)
S_NODE_R = 0.145
S_TARGET_PAD = 0.26         # 对象名距节点的横向间隔
S_CBAR_H = 3.10             # 左下色条高
S_LEG_ROW_H = 1.95          # 左侧四块图例之间的纵向间隔
S_CBAR_GAP = 1.15           # 色条块与上三块之间额外拉开的距离。色条块自带标题，
                            # 按统一步长排会被上一块的末行标签压住
S_BULGE_FRAC = 0.105        # 单三角弧线的外凸量。比主形态更小：这一形态的弦多数
                            # 横跨整个矩阵宽度，同一比例下外凸的绝对量会大得多
S_FIRST_BLOCK_FRAC = 0.06   # 第一块图例距矩阵顶端向下的距离，按变量数取比例
FS_VALUE = 5.3              # 格内数值字号
FS_LEG_TITLE = 7.3          # 图例块标题字号

# ---- 样式常量 ----

FS_VAR = 7.0
FS_NODE = 7.5
FS_GROUP = 7.2
FS_LEGEND = 6.6
FS_TICK = 6.4

C_CELL_BG = "#ffffff"
C_DIAGONAL = "#ebebeb"
C_TEXT = "#1f1f1f"
C_TEXT_LIGHT = "#ffffff"
C_NODE_FILL = "#d1332e"     # 节点用正红，与方格的蓝红两端都区分得开
C_NODE_EDGE = "#8f1f1b"
C_GROUP_BOX = "#d1332e"
C_GROUP_TEXT = "#b02a25"

# 单三角形态的格线取**白**，与主形态的深灰相反。两形态的格与格关系不同：主形态
# 的格内只有色块，格线要交代方阵的行列位置；这一形态的格内有数值，格线的作用变成
# 把相邻数字隔开，白缝比深灰线更轻，不至于与数字笔画争抢
C_CELL_EDGE_S = "#ffffff"
LW_CELL_S = 0.55
# 单三角形态的对象节点用黑，与灰线同一色系，读者的视线不会被节点本身抢走
C_NODE_S = "#1a1a1a"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Arial"]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"


# ============================================================================
# 工具函数区
# ============================================================================

def corr_coef(a, b):
    """皮尔逊相关系数。"""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    ac = a - a.mean()
    bc = b - b.mean()
    den = np.sqrt((ac * ac).sum() * (bc * bc).sum())
    return float((ac * bc).sum() / den) if den > 0.0 else 0.0


def corr_matrix(arr):
    """由一组因子取值算相关系数方阵。"""
    n = len(arr)
    m = np.empty((n, n))
    for i in range(n):
        for j in range(n):
            m[i, j] = 1.0 if i == j else corr_coef(arr[i], arr[j])
    return m


def rankdata(a):
    """秩。并列者取平均秩。不调 scipy，省一次导入。

    做法是先取得每个观测在去重后取值表中的位置，再按各取值的计数算出它的秩区间。
    并列者的秩取区间中点，故秩的和与样本量无关地保持恒定，斯皮尔曼相关才正确。
    """
    a = np.asarray(a, dtype=float)
    _uniq, inv = np.unique(a, return_inverse=True)
    inv = np.asarray(inv).ravel()
    counts = np.bincount(inv)
    cum = np.cumsum(counts)
    start = cum - counts
    avg = (start + cum + 1) / 2.0
    return avg[inv]


def corr_value(a, b, kind=SINGLE_CORR_KIND):
    """格内的相关系数。spearman 为先取秩再算皮尔逊，pearson 为直接算。"""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if kind == "spearman":
        a, b = rankdata(a), rankdata(b)
    return corr_coef(a, b)


def corr_p_value(r, n):
    """相关系数的显著性，双侧 t 检验。

    不必另调统计库：t 统计量服从自由度 n-2 的 t 分布，而 t 分布的尾概率就是正则化
    不完全贝塔函数，可直接算出。r 已取到正负一附近时 t 发散，故先夹一次。
    """
    from scipy.special import betainc

    if n <= 2:
        return 1.0
    r = float(np.clip(r, -0.9999999, 0.9999999))
    t2 = r * r * (n - 2.0) / (1.0 - r * r)
    return float(betainc(0.5 * (n - 2.0), 0.5, t2 / (t2 + n - 2.0)))


def star_mark(p, bins=(0.001, 0.01, 0.05)):
    """按 p 值给星号。"""
    for k, b in enumerate(bins):
        if p < b:
            return "*" * (len(bins) - k)
    return ""


def mantel_test(x, y, n_perm=N_PERM, seed=SEED):
    """两个一维观测的曼特尔检验，用置换法给出 p 值。

    曼特尔检验比较的是两个距离矩阵的相关。一元情形下，距离只由观测之差决定，故不必
    真的构造距离矩阵，直接取成对的绝对差作为距离向量即可，省去一半内存。

    **置换向量化。** 逐次循环置换时，一千次已经吃力，而报出 p 小于 0.001 需要上千次，
    两者矛盾。把全部置换一次生成、用矩阵运算同时算完，代价从「次数乘对数」降为一次
    矩阵乘法，于是可以用足够多的次数。

    p 值用「置换结果不小于观测值的比例」估计，加一修正使其不取到零；故最小可报的
    p 值即置换次数的倒数。
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = x.size
    iu, ju = np.triu_indices(n, k=1)

    va = np.abs(x[iu] - x[ju])
    vb = np.abs(y[iu] - y[ju])

    def r_of(a, b):
        ac = a - a.mean()
        bc = b - b.mean()
        den = np.sqrt((ac * ac).sum() * (bc * bc).sum())
        return float((ac * bc).sum() / den) if den > 0.0 else 0.0

    obs = r_of(va, vb)

    rng = np.random.default_rng(seed)
    # 每行一个置换。用 argsort 而非 permutation 逐次调用，可得整批置换
    perm = np.argsort(rng.random((n_perm, n)), axis=1)
    yp = y[perm]                                  # (n_perm, n)
    d = np.abs(yp[:, iu] - yp[:, ju])             # (n_perm, m)

    dc = d - d.mean(axis=1, keepdims=True)
    vc = va - va.mean()
    num = dc @ vc
    den = np.sqrt((dc * dc).sum(axis=1) * (vc * vc).sum())
    rs = num / np.where(den > 0.0, den, 1.0)

    cnt = int((rs >= obs).sum())
    return obs, (cnt + 1.0) / (n_perm + 1.0)


def bin_index(p, bins):
    """按分档上界给出档号，自零起。"""
    for k, b in enumerate(bins):
        if p < b:
            return k
    return len(bins)


def sig_color_by_index(k):
    """显著弧线按档号取色。落在最后一档（不显著）时返回浅灰。"""
    return SIG_RAMP[k] if k < len(SIG_RAMP) else C_NS


def line_width_for_r(r, bins=R_BINS, widths=LINE_WIDTHS):
    """曼特尔相关取对应线宽。"""
    for k, b in enumerate(bins):
        if r < b:
            return widths[k]
    return widths[-1]


def make_data():
    """生成模拟观测：复现原文两个氮处理下的关系格局。

    **两组的关系格局必须造得不一样，否则本图没有意义。** 原文的结论是：不施氮时
    群落组成与关键类群都与多数环境因子显著相关；施氮后这些关联明显减弱，关键类群
    仅与全氮仍显著。故两组的生成方式不同：

    - **With N（左下）**：各因子主要承载自身的特异成分，彼此近乎独立，相关矩阵上
      只有零星的中等相关。全氮与关键类群共享同一成分，故只有这一条弧线显著。
    - **Without N（右上）**：多数因子共享一个强公共成分，形成相关块；两个群落指标
      也加载该成分，曼特尔相关因此显著且强，弧线又粗又有色。
    """
    rng = np.random.default_rng(SEED)
    nv = len(VARIABLES)
    i_tn = VARIABLES.index("TN")

    outlines = {}
    for gi, gname in enumerate(SAMPLE_GROUPS):
        n = GROUP_N[min(gi, len(GROUP_N) - 1)]
        own = [rng.normal(0.0, 1.0, n) for _ in range(nv)]
        common = rng.normal(0.0, 1.0, n)

        data = {}
        if gi == 0:
            # With N：因子近乎独立，公共成分的载荷低且交错，形成零星中等相关
            for k, v in enumerate(VARIABLES):
                load = 0.46 if k % 2 == 0 else 0.16
                data[v] = (load * common + 1.00 * own[k]
                           + rng.normal(0.0, 0.42, n))
            data[TARGETS[0]] = 0.32 * common + rng.normal(0.0, 1.05, n)
            data[TARGETS[1]] = (1.30 * own[i_tn] + 0.16 * common
                                + rng.normal(0.0, 0.78, n))
        else:
            # Without N：强公共成分，且多数因子对它的载荷高，形成相关块
            for k, v in enumerate(VARIABLES):
                load = 1.00 if k % 3 != 2 else 0.66
                data[v] = (load * common + 0.52 * own[k]
                           + rng.normal(0.0, 0.38, n))
            data[TARGETS[0]] = 1.15 * common + rng.normal(0.0, 0.80, n)
            data[TARGETS[1]] = (1.05 * common + 0.20 * own[i_tn]
                                + rng.normal(0.0, 0.80, n))

        outlines[gname] = data

    return outlines


def load_data():
    """取各组的观测。外部数据缺省时改用内置的模拟数据。"""
    if DATA is not None:
        return {g: {v: np.asarray(DATA[g][v], dtype=float)
                    for v in VARIABLES + TARGETS} for g in SAMPLE_GROUPS}
    return make_data()


def compute_mantel(obs):
    """算每个「样本组 × 因子 × 对象」的曼特尔 r 与 p。

    **检验做在单个因子与对象之间，不是整组因子与对象之间。** 若按整组算，同一组对
    同一对象只有一组 r 与 p，九条弧线会共用一种颜色与线宽，弧线之间分不出差别，而
    「哪些因子与对象关系更强」正是本图要回答的问题。
    """
    out = {}
    for g in SAMPLE_GROUPS:
        for k, v in enumerate(VARIABLES):
            for j, t in enumerate(TARGETS):
                if MANTEL is not None and (g, v, t) in MANTEL:
                    out[(g, v, t)] = MANTEL[(g, v, t)]
                    continue
                out[(g, v, t)] = mantel_test(
                    obs[g][v], obs[g][t], N_PERM,
                    seed=SEED + 31 * k + 97 * j + 13 * len(g))
    return out


def make_data_single():
    """单三角形态的模拟观测。

    **造数之前先标定过曼特尔 r 与普通相关的换算关系**，否则系数会全部落在不显著档，
    图上一片灰线，看不出任何格局。实测（样本量四十六，一千次置换）：

    | 普通相关 | 0.30 | 0.40 | 0.50 | 0.60 | 0.70 | 0.80 | 0.90 |
    | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
    | 曼特尔 r | 0.02 | 0.16 | 0.19 | 0.28 | 0.39 | 0.55 | 0.81 |

    曼特尔 r 远小于普通相关，且低段变化很慢。本图的分档是「大于 0.25 进最显著档、
    0.13 至 0.25 进次档」，故**要让某条线进最显著档，普通相关须达到约零点七五**。
    我的第一版按「相关系数零点五就算强」来造数，结果四十二条线全是灰的。

    两个层次分开设计：

    - **矩阵要成块**：前五个变量共享一个成分（组内普通相关约零点六），中间四个共享
      另一个，于是矩阵上有两个深色块；后几个各有各的成因，与谁都无关。
    - **连线要大多数不显著**：对象与变量的**特异成分**相关，同时沾一点公共成分。
      沾公共成分是为了把「与它同组的那些变量」也测成中等显著（绿档），而与它无特异
      相关的组则彻底落进灰档。若对象只由公共成分生成，同组变量会全部进最显著档，
      图面挤满粗线。
    """
    rng = np.random.default_rng(SEED + 7)
    n = 46
    common = rng.normal(0.0, 1.0, n)
    acid = rng.normal(0.0, 1.0, n)
    own = {v: rng.normal(0.0, 1.0, n) for v in SINGLE_VARS}
    fresh = [rng.normal(0.0, 1.0, n) for _ in range(len(SINGLE_TARGETS))]

    data = {}
    for k, v in enumerate(SINGLE_VARS):
        if k < 5:                       # 前五个：共享公共成分，彼此中等相关
            a = 0.75 * common + 0.66 * own[v]
        elif k < 9:                     # 中间四个：共享另一成分
            a = 0.75 * acid + 0.66 * own[v]
        elif k < 11:                    # 再两个：只沾一点公共成分
            a = 0.40 * common + 0.92 * own[v]
        else:                           # 最后三个：近乎独立
            a = 0.20 * common + 0.98 * own[v]
        data[v] = a / a.std()

    # 每个对象各与两三个变量的特异成分相关，另沾一点公共成分（把同组变量带进次档）
    data[SINGLE_TARGETS[0]] = (1.10 * own["N"] + 0.55 * own["Ca"]
                               + 0.50 * own["K"] + 0.60 * common
                               + 0.50 * fresh[0])
    data[SINGLE_TARGETS[1]] = (1.10 * own["S"] + 0.55 * own["Fe"]
                               + 0.50 * own["Al"] + 0.60 * acid
                               + 0.50 * fresh[1])
    data[SINGLE_TARGETS[2]] = (1.20 * own["pH"] + 0.55 * own["Baresoil"]
                               + 0.50 * own["Humdepth"] + 0.25 * common
                               + 0.55 * fresh[2])
    return data


def load_data_single():
    """取单三角形态的观测。"""
    if SINGLE_DATA is not None:
        return {v: np.asarray(SINGLE_DATA[v], dtype=float)
                for v in SINGLE_VARS + SINGLE_TARGETS}
    return make_data_single()


def compute_mantel_single(obs):
    """算每个「变量 × 对象」的曼特尔 r 与 p。"""
    out = {}
    for k, v in enumerate(SINGLE_VARS):
        for j, t in enumerate(SINGLE_TARGETS):
            if SINGLE_MANTEL is not None and (v, t) in SINGLE_MANTEL:
                out[(v, t)] = SINGLE_MANTEL[(v, t)]
                continue
            out[(v, t)] = mantel_test(
                obs[v], obs[t], N_PERM, seed=SEED + 41 * k + 83 * j)
    return out


def plan_geometry(n):
    """解算版面。版式以「格」为单位，方阵占 n 乘 n。

    整图尺寸由目标格边长与内容范围相乘得到，超出通栏上限时按比例缩格——缩格使所有
    元素等比缩小，不会出现某一处被压扁。

    **纵向留白只需容下旋转的因子名**。留白给多了会在图的上方形成一条空白带，图幅
    显得松散；图例已改为自右上矩阵顶端向下排开，不再需要额外的顶部空间。

    **纵坐标是反的（向下增大），故两个端点的命名须按数值而非按方位。**
    y_min 是数值最小者、在图的**上方**；y_max 是数值最大者、在图的**下方**。
    """
    ox = OFFSET_X_FRAC * n
    oy = OFFSET_Y_FRAC * n

    def lab_w(s):
        """字符串的宽度，单位为格。中文一字约一个字号，拉丁字母约半个。"""
        return sum(FS_VAR if ord(c) > 0x2E80 else FS_VAR * 0.56
                   for c in s) / 72.0 / TARGET_CELL

    max_lab = max(lab_w(v) for v in VARIABLES)
    left_w = max_lab + LABEL_GAP
    legend_x = ox + n + ROW_LABEL_PAD + max_lab + LEGEND_X

    x_min = -left_w
    x_max = legend_x + LEGEND_W
    # 旋转的列名自锚点向外伸出一个字串长度，上下两侧都要计入
    y_min = oy - (LABEL_GAP + max_lab + 0.30)
    y_max = n + LABEL_GAP + max_lab + 0.30

    c = TARGET_CELL
    w = (x_max - x_min) * c
    if w > FIG_WIDTH_MAX:
        c *= FIG_WIDTH_MAX / w
    w = (x_max - x_min) * c
    h = (y_max - y_min) * c

    return dict(n=n, ox=ox, oy=oy, cell=c, x_min=x_min, x_max=x_max,
                y_min=y_min, y_max=y_max, fig_w=w, fig_h=h,
                label_w=max_lab, legend_x=legend_x)


def plan_geometry_single(n):
    """单三角形态的版面。

    版式与主形态不同：矩阵的顶点在**左上**，图例整块挪到**左侧**，对象节点在矩阵
    **右侧**。左侧图例区、矩阵、右侧对象各占一段，横向并列而不叠置。

    图例放左侧而非右侧，是因为这一形态的矩阵顶点在左、右下方渐渐变宽，**右下角没有
    空位**；而左下角空出来一大片，正是放图例的地方。主形态把图例放右上，是同一个
    道理：图例要落在矩阵的空缺一侧。
    """
    ox = 0.0
    oy = 0.0

    def lab_w(s):
        return sum(FS_VAR if ord(c) > 0x2E80 else FS_VAR * 0.56
                   for c in s) / 72.0 / TARGET_CELL

    row_w = max(lab_w(v) for v in SINGLE_VARS)
    tar_w = max(lab_w(t) for t in SINGLE_TARGETS)

    x_min = -(S_LEGEND_W + LABEL_GAP + row_w)
    x_max = ox + n + S_NODE_GAP + 2.0 * S_NODE_R + S_TARGET_PAD + tar_w
    # 上方留白：以最远的那个变量为起点、以最上的那个对象为终点的弦，向外凸出后
    # 会越过矩阵顶端，必须给它留位；不给就会把弧线的顶点切在画布外
    y_min = oy - (LABEL_GAP + max(lab_w(v) for v in SINGLE_VARS) + 0.30)
    y_max = float(n) + 0.95

    c = TARGET_CELL
    w = (x_max - x_min) * c
    if w > FIG_WIDTH_MAX:
        c *= FIG_WIDTH_MAX / w
    w = (x_max - x_min) * c
    h = (y_max - y_min) * c

    return dict(n=n, ox=ox, oy=oy, cell=c, x_min=x_min, x_max=x_max,
                y_min=y_min, y_max=y_max, fig_w=w, fig_h=h,
                label_w=row_w, target_w=tar_w,
                legend_x=x_min + 0.10)


# ============================================================================
# 绘图函数区
# ============================================================================

def draw_triangle(ax, rmat, n, ox, oy, which, cmap, norm, amax):
    """画一个三角矩阵。

    which 取 "low" 时画左下三角（行号不小于列号），取 "up" 时画右上三角（行号不
    大于列号）。两种朝向是同一条对角线的两侧，故错开后恰好一上一下。

    每格先铺一层白底再叠按系数缩放的内层色块：白底使方阵的格网结构不因内层缩小
    而散开，内层小则露出较多底色、看上去就淡，这是除颜色之外的又一条强度通道。

    **格线另起一遍画。** 若在画每格时一并描边，后画的格会用白底把先画那格的右边
    与下边盖掉一半，格线只剩断续的点；待底色与色块全部铺完再统一描边，格网才连得
    起来。也正因如此，弧线的层次不必变：格线仍在弧线之下。
    """
    cells = []
    for i in range(n):
        for j in range(n):
            inside = (i >= j) if which == "low" else (i <= j)
            if not inside:
                continue
            x0 = float(j) if which == "low" else ox + float(j)
            y0 = float(i) if which == "low" else oy + float(i)
            cells.append((x0, y0, i, j))

    # 第一遍：白底与色块
    for x0, y0, i, j in cells:
        if i == j and MUTE_DIAGONAL:
            ax.add_patch(mpatches.Rectangle(
                (x0, y0), 1.0, 1.0, facecolor=C_DIAGONAL,
                edgecolor="none", zorder=2))
            continue

        r = float(rmat[i, j])
        face = cmap(norm(r))
        frac = 1.0
        if SIZE_BY_R:
            frac = SIZE_MIN + (SIZE_MAX - SIZE_MIN) * min(
                abs(r) / amax if amax > 0 else 0.0, 1.0)
        off = (1.0 - frac) / 2.0

        ax.add_patch(mpatches.Rectangle(
            (x0, y0), 1.0, 1.0, facecolor=C_CELL_BG,
            edgecolor="none", zorder=3))
        ax.add_patch(mpatches.Rectangle(
            (x0 + off, y0 + off), frac, frac, facecolor=face,
            edgecolor="none", zorder=4))

    # 第二遍：格线
    for x0, y0, _i, _j in cells:
        ax.add_patch(mpatches.Rectangle(
            (x0, y0), 1.0, 1.0, facecolor="none", edgecolor=C_CELL_EDGE,
            linewidth=LW_CELL, joinstyle="miter", zorder=5))


def draw_var_labels(ax, n, ox, oy):
    """因子名。

    左下矩阵的名在**左侧与下方**，右上矩阵的名在**上方与右侧**——各自贴着自己那个
    三角的两条直角边。两个矩阵用的是同一批因子，若标签都放同一侧，读者会分不清
    哪一排名属于哪个三角。
    """
    for k, v in enumerate(VARIABLES):
        # 左下矩阵：行名在左，列名在下。列名旋转九十度自下而上读
        ax.text(-LABEL_GAP, k + 0.5, v, fontsize=FS_VAR, color=C_TEXT,
                ha="right", va="center", zorder=7)
        ax.text(k + 0.5, n + LABEL_GAP, v, fontsize=FS_VAR, color=C_TEXT,
                ha="right", va="center", rotation=90, zorder=7)

        # 右上矩阵：列名在上，行名在右
        ax.text(ox + k + 0.5, oy - LABEL_GAP, v, fontsize=FS_VAR,
                color=C_TEXT, ha="left", va="center", rotation=90, zorder=7)
        ax.text(ox + n + ROW_LABEL_PAD, oy + k + 0.5, v, fontsize=FS_VAR,
                color=C_TEXT, ha="left", va="center", zorder=7)


def draw_group_box(ax, x, y, text, ha):
    """分组名的红框。

    红框的位置取**各自矩阵对角线的端点**：左下矩阵的框在其左上角（对角线的起点），
    右上矩阵的框在其右下角（对角线的终点）。放在对角线的端点而不是矩阵的几何中心，
    是为了与「这一组的数据自对角线向一侧展开」的读法呼应；放在中心则会压在格上。

    红框同时把「这是哪一组」与图上的红点、红边呼应起来。
    """
    ax.text(x, y, text, fontsize=FS_GROUP, color=C_GROUP_TEXT,
            ha=ha, va="center", zorder=8,
            bbox=dict(boxstyle="square,pad=0.34", facecolor="#ffffff",
                      edgecolor=C_GROUP_BOX, linewidth=1.0))


def draw_nodes(ax, nodes):
    """画两个测试对象节点。节点用正红实心圆，压在任何底色上都可辨。

    Composition 的名在节点**左侧**、Keystone taxa 的名在节点**下方**：两支弧线都自
    左侧与上方涌入节点，名放右侧或上方会与弧线相交。
    """
    for name, (nx, ny) in nodes.items():
        ax.add_patch(mpatches.Circle(
            (nx, ny), radius=NODE_R, facecolor=C_NODE_FILL,
            edgecolor=C_NODE_EDGE, linewidth=0.7, zorder=9))
    ax.text(nodes[TARGETS[0]][0] - NODE_R - 0.16, nodes[TARGETS[0]][1],
            TARGETS[0], fontsize=FS_NODE, color=C_TEXT, ha="right",
            va="center", zorder=9)
    ax.text(nodes[TARGETS[1]][0] - NODE_R - 0.16, nodes[TARGETS[1]][1] - 0.30,
            TARGETS[1], fontsize=FS_NODE, color=C_TEXT, ha="right",
            va="center", zorder=9)


def arc_path(p0, p1, bow, curved=True, bulge_frac=BULGE_FRAC):
    """两端点之间的一条三次贝塞尔曲线；curved 为假时是一条直线。

    控制点放在连线的四分之一与四分之三处，再沿垂直方向外移一段；外移量取两端点
    距离的比例，故长弧与短弧的外凸程度一致，不会出现短弧弯得比长弧更厉害。

    垂线有两个方向，取哪个由 bow 定：算出两个垂向，取与 bow 同向的那一个。弧线因
    此总是朝 bow 那一侧鼓出，而非按各自的走向各鼓一边。
    """
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    d = p1 - p0
    length = float(np.hypot(d[0], d[1]))
    if length <= 0.0:
        return None
    perp = np.array([d[1], -d[0]]) / length
    if float(perp @ np.asarray(bow, dtype=float)) < 0.0:
        perp = -perp
    off = perp * length * (bulge_frac if curved else 0.0)
    return Path([tuple(p0), tuple(p0 + d * 0.25 + off),
                 tuple(p0 + d * 0.75 + off), tuple(p1)],
                [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4])


def draw_curves(ax, mantel, n, ox, oy, nodes):
    """自两组的各因子连到两个节点。

    起点取该因子在各自矩阵里的**对角格朝中带的那只角**（左下矩阵取右上角、右上矩阵
    取左下角）。对角格是每个因子在方阵中的坐标，固定且唯一，读者循着格找即可；取角
    而不取中心，是因为角正对着中带，连线不必先穿过自己的半格才出来。

    **通过的检验画弧、未通过的画直线**（参考图的做法）。弧线只有几条，一眼看得出
    是哪几个因子与对象关联得紧；直线只是补全「这个因子也测过」这一事实，细而直，
    自动后退。

    连线绘在方格之下（zorder 较小），故只在中带与方格之外可见，不压在格上干扰读色。
    """
    for gi, g in enumerate(SAMPLE_GROUPS):
        bow = BOW_REF["low" if gi == 0 else "up"]
        for k, v in enumerate(VARIABLES):
            src = ((k + 1.0, float(k)) if gi == 0
                   else (ox + float(k), oy + k + 1.0))
            for tname, dst in nodes.items():
                r, p = mantel[(g, v, tname)]
                ki = bin_index(p, P_BINS)
                sig = ki < len(SIG_RAMP)
                path = arc_path(src, dst, bow, curved=sig)
                if path is None:
                    continue
                ax.add_patch(mpatches.PathPatch(
                    path, facecolor="none", edgecolor=sig_color_by_index(ki),
                    lw=(line_width_for_r(r) if sig else LW_NS),
                    alpha=(CURVE_ALPHA_SIG if sig else CURVE_ALPHA_NS),
                    capstyle="round", zorder=6))


# ---------------------------------------------------------------- 单三角形态


def contrast_text_color(face):
    """按底色的对比度选字色。

    **不能用「亮度超过某个阈值就用黑字」这种固定判据。** 中等明度的底色上，固定阈值
    选白字或黑字都可能选到对比更差的那个；须按 WCAG 的相对亮度公式算出白字与黑字各自
    的对比度，取大的一个。亮度要先做伽马校正再加权，否则在暖色上会判错。
    """
    r, g, b = face[:3]

    def lin(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    lum = (0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b))
    return C_TEXT if (lum + 0.05) / 0.05 > 1.05 / (lum + 0.05) else C_TEXT_LIGHT


def draw_triangle_single(ax, rmat, pmat, n, ox, oy, cmap, norm):
    """单三角形态的矩阵：**严格下三角**，格内写数值与星号。

    对角格不画（`SINGLE_SHOW_DIAGONAL` 为假时）：相关系数与自身恒为一，无信息量，
    却是每块里最深的格；而且格内若写「1.00」会把整块的读法带偏。

    **格内数值按底色择色**，深底白字、浅底黑字。这一点在这一形态里比在主形态里更要紧：
    格内不只有色块，还有必须能读出来的数字，而最深的那几格恰是相关系数最大的格，
    正是读者最要看的那几个数。
    """
    for i in range(n):
        for j in range(n):
            inside = (i >= j) if SINGLE_SHOW_DIAGONAL else (i > j)
            if not inside:
                continue
            x0 = ox + float(j)
            y0 = oy + float(i)
            r = float(rmat[i, j])

            if i == j:
                ax.add_patch(mpatches.Rectangle(
                    (x0, y0), 1.0, 1.0, facecolor=C_CELL_BG,
                    edgecolor="none", zorder=3))
                _cell_frame(ax, x0, y0)
                continue

            face = cmap(norm(r))
            ax.add_patch(mpatches.Rectangle(
                (x0, y0), 1.0, 1.0, facecolor=face,
                edgecolor="none", zorder=3))
            _cell_frame(ax, x0, y0)

            if SINGLE_SHOW_VALUES:
                ax.text(x0 + 0.5, y0 + 0.5,
                        "%.2f%s" % (r, star_mark(float(pmat[i, j]))),
                        fontsize=FS_VALUE,
                        color=contrast_text_color(face),
                        ha="center", va="center", zorder=7)


def _cell_frame(ax, x0, y0):
    """格的边框。另起一遍画，免得相邻格互相盖掉对方的边。"""
    ax.add_patch(mpatches.Rectangle(
        (x0, y0), 1.0, 1.0, facecolor="none", edgecolor=C_CELL_EDGE_S,
        linewidth=LW_CELL_S, joinstyle="miter", zorder=5))


def draw_var_labels_single(ax, n, ox, oy):
    """单三角形态的变量名：行名在左、列名在下，列名旋转九十度。"""
    for k, v in enumerate(SINGLE_VARS):
        ax.text(ox - LABEL_GAP, oy + k + 0.5, v, fontsize=FS_VAR,
                color=C_TEXT, ha="right", va="center", zorder=8)
        ax.text(ox + k + 0.5, oy + n + LABEL_GAP, v, fontsize=FS_VAR,
                color=C_TEXT, ha="right", va="center", rotation=90, zorder=8)


def nodes_single(geo, n):
    """三个对象节点的坐标，在矩阵右侧自上而下排开。"""
    x = geo["ox"] + n + S_NODE_GAP
    return {t: (x, geo["oy"] + frac * n)
            for t, frac in zip(SINGLE_TARGETS, S_NODE_Y_FRAC)}


def draw_nodes_single(ax, nodes):
    """对象节点：黑实心圆，名在右侧。名放右侧而不放左侧，因为弧线自左侧涌入。"""
    for t, (nx, ny) in nodes.items():
        ax.add_patch(mpatches.Circle(
            (nx, ny), radius=S_NODE_R, facecolor=C_NODE_S,
            edgecolor="#ffffff", linewidth=0.6, zorder=9))
        ax.text(nx + S_NODE_R + S_TARGET_PAD, ny, t, fontsize=FS_NODE,
                color=C_TEXT, ha="left", va="center", zorder=9)


def draw_curves_single(ax, mantel, n, ox, oy, nodes):
    """自各变量的对角格连到各对象。

    起点取**对角格**——对角格是每个变量在方阵中的坐标，固定且唯一，读者循着格找即可。

    三个通道同时用上：颜色表曼特尔 p、粗细表 |曼特尔 r|、**线型表曼特尔 r 的符号**
    （正实线、负虚线）。主形态的色相有四档、信息量够，这一形态只两档，符号必须另占
    一条通道，否则正负分不开。

    **只有显著的画弧，不显著的画直线。** 不显著者占多数（三四十条），若都画成弧，数十
    条曲线会在上方缠成一团；画成直线则是自对角格向对象射出的辐条，整齐且自动后退，
    而少数弧线浮在辐条之上，一眼就能挑出来。

    **连线绘在一切方格之下（zorder 小于底白的 3）。** 这一条与主形态同源，但在这里更
    要紧：主形态的连线只穿过矩阵的空缺区，压不着格；这一形态的矩阵是实心的，连线若画
    在格上，会把格内的数值划得读不出来。置于格下后，连线只在两处可见——对角格的留白
    处（于是读者仍看得出它从哪个格出发）与矩阵外的空白处。
    """
    for k, v in enumerate(SINGLE_VARS):
        src = (ox + float(k), oy + float(k))
        for t in SINGLE_TARGETS:
            dst = nodes[t]
            r, p = mantel[(v, t)]
            ki = bin_index(p, SINGLE_P_BINS)
            sig = ki < len(SINGLE_SIG_RAMP)
            path = arc_path(src, dst, (0.0, -1.0), curved=sig,
                            bulge_frac=S_BULGE_FRAC)
            if path is None:
                continue
            ax.add_patch(mpatches.PathPatch(
                path, facecolor="none",
                edgecolor=(SINGLE_SIG_RAMP[ki] if sig else SINGLE_C_NS),
                lw=SINGLE_LINE_WIDTHS[
                    bin_index(abs(r), SINGLE_R_BINS)],
                linestyle=("solid" if r >= 0.0 else SINGLE_DASH_NEG),
                alpha=(SINGLE_ALPHA_SIG if sig else SINGLE_ALPHA_NS),
                capstyle="round", zorder=1.5))
        # 起点的小圆点画在格之上：它是「这个格引出了一束线」的锚点，
        # 被格盖住就没了
        ax.add_patch(mpatches.Circle(
            src, radius=S_NODE_R * 0.62, facecolor=C_NODE_S,
            edgecolor="#ffffff", linewidth=0.5, zorder=8))


def add_legends_single(fig, geo, cmap, norm):
    """左侧四块图例：Mantel's r sign、Mantel's r abs、Mantel's p、spearman's r。

    四块**自上而下纵排**，与矩阵的纵向范围对齐；色条压在最下一块的位置，因为图例读
    序以线型、粗细、颜色三块通道说明为先，色条是给格内填色用的，与前三条不是同一套
    通道，排在最后才不会与前面的读法混在一起。

    标题加粗、样例线在左、标签在右——参考图即如此，一块图例只占一行的纵向空间。
    """
    x0 = geo["legend_x"]
    y_min, y_max = geo["y_min"], geo["y_max"]
    h = y_max - y_min

    def fy(y):
        return (y_max - y) / h

    def fx(x):
        return (x - geo["x_min"]) / (geo["x_max"] - geo["x_min"])

    def line_block(title, entries, y_top):
        hs, ls = [], []
        for lw, ls_style, color, lab in entries:
            hs.append(Line2D([0], [0], color=color, lw=lw,
                             linestyle=ls_style, solid_capstyle="butt"))
            ls.append(lab)
        fig.legend(hs, ls, loc="upper left",
                   bbox_to_anchor=(fx(x0), fy(y_top)), frameon=False,
                   fontsize=FS_LEGEND, ncol=1, handlelength=1.9,
                   labelspacing=0.42, handletextpad=0.62,
                   borderaxespad=0.0, title=title,
                   title_fontproperties={"weight": "bold",
                                         "size": FS_LEG_TITLE})

    def r_label(k, bins=SINGLE_R_BINS):
        if k == 0:
            return "< %.1f" % bins[0]
        if k == len(bins):
            return ">= %.1f" % bins[-1]
        return "%.1f-%.1f" % (bins[k - 1], bins[k])

    y = geo["oy"] + S_FIRST_BLOCK_FRAC * geo["n"]

    line_block("Mantel's r sign",
               [(0.9, SINGLE_DASH_NEG, "#4a4a4a", "Negative"),
                (0.9, "solid", "#4a4a4a", "Positive")], y)

    y += S_LEG_ROW_H
    line_block("Mantel's r abs",
               [(SINGLE_LINE_WIDTHS[k], "solid", "#4a4a4a", r_label(k))
                for k in range(len(SINGLE_LINE_WIDTHS))], y)

    y += S_LEG_ROW_H
    line_block("Mantel's p",
               [(0.9, "solid", SINGLE_SIG_RAMP[0],
                 "< %.2f" % SINGLE_P_BINS[0]),
                (0.9, "solid", SINGLE_SIG_RAMP[1],
                 "%.2f-%.2f" % SINGLE_P_BINS),
                (0.9, "solid", SINGLE_C_NS,
                 ">= %.2f" % SINGLE_P_BINS[-1])], y)

    y += S_LEG_ROW_H + S_CBAR_GAP
    cax = fig.add_axes([fx(x0) + 0.012, fy(y + S_CBAR_H),
                        geo["cell"] * 0.34 / geo["fig_w"], S_CBAR_H / h])
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax)
    cb.set_ticks([-0.4, 0.0, 0.4, 0.8])
    cb.ax.tick_params(labelsize=FS_TICK, length=2.4, width=0.6, pad=2.0)
    cb.outline.set_linewidth(0.6)
    cb.ax.set_title("%s's r" % SINGLE_CORR_KIND, fontsize=FS_LEG_TITLE,
                    pad=5.0, loc="left", fontweight="bold")


def add_legends(fig, geo, cmap, norm):
    """在图幅右侧加三块图例：Mantel's p、Mantel's r、Pearson's r。

    三块**自右上矩阵顶端向下排开**，与矩阵的纵向范围对齐。若把它们堆在矩阵上方，
    图幅会多出一条空白带（色条更是会跑到画布之外，被 bbox_inches 拉出一大片空白）。

    三块分开而不合成一张：读者须分别查对——先看颜色判断显著性，再看粗细判断强度，
    最后查方格颜色读系数。合成一张会分不清哪个样例管哪个通道。
    """
    oy = geo["oy"]
    y_min, y_max = geo["y_min"], geo["y_max"]
    h = y_max - y_min
    x0 = geo["legend_x"]

    def fy(y):
        return (y_max - y) / h

    def fx(x):
        return (x - geo["x_min"]) / (geo["x_max"] - geo["x_min"])

    def block(title, entries, y_top):
        hs, ls = [], []
        for color, lw, lab in entries:
            hs.append(Line2D([0], [0], color=color, lw=lw,
                             solid_capstyle="butt"))
            ls.append(lab)
        fig.legend(hs, ls, loc="upper left",
                   bbox_to_anchor=(fx(x0), fy(y_top)), frameon=False,
                   fontsize=FS_LEGEND, ncol=1, handlelength=1.8,
                   labelspacing=0.60, handletextpad=0.55, borderaxespad=0.0,
                   title=title, title_fontsize=FS_LEGEND)

    y = oy + 0.10
    block("Mantel's p",
          [(SIG_RAMP[k], 1.9, "< %g" % P_BINS[k])
           for k in range(len(P_BINS))]
          + [(C_NS, 1.9, ">= %g" % P_BINS[-1])], y)

    y += LEGEND_ROW_H
    block("Mantel's r",
          [("#4a4a4a", LINE_WIDTHS[k], "< %.1f" % R_BINS[k])
           for k in range(len(R_BINS))]
          + [("#4a4a4a", LINE_WIDTHS[-1], ">= %.1f" % R_BINS[-1])], y)

    y += LEGEND_ROW_H
    cax = fig.add_axes([fx(x0), fy(y + CBAR_H),
                        geo["cell"] * 0.34 / geo["fig_w"], CBAR_H / h])
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax)
    cb.set_ticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    cb.ax.tick_params(labelsize=FS_TICK, length=2.4, width=0.6, pad=1.8)
    cb.outline.set_linewidth(0.6)
    cb.ax.set_title("Pearson's r", fontsize=FS_LEGEND, pad=5.0)


# ============================================================================
# 主程序区
# ============================================================================

def out_names():
    """按当前形态给出输出文件名。"""
    suffix = "双三角" if LAYOUT == "dual" else "单三角"
    return "%s_%s.svg" % (OUT_BASE, suffix), "%s_%s.png" % (OUT_BASE, suffix)


def save_figures(fig):
    """存 SVG 与 PNG，并打印去向。两形态共用。"""
    svg_name, png_name = out_names()
    fig.savefig(os.path.join(OUT_DIR, svg_name), format="svg",
                bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, png_name), format="png", dpi=600,
                bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("[OK] svg: " + svg_name)
    print("[OK] png: " + png_name)
    print("     dir: " + OUT_DIR)


def print_mantel(lines):
    """打印曼特尔检验结果，一行一个对象。"""
    for head, cells in lines:
        print("       " + head)
        print("         " + "  ".join(cells))


def main_dual():
    os.makedirs(OUT_DIR, exist_ok=True)

    obs = load_data()
    n = len(VARIABLES)
    geo = plan_geometry(n)

    rmats = {g: corr_matrix([obs[g][v] for v in VARIABLES])
             for g in SAMPLE_GROUPS}
    both = np.concatenate([np.abs(rmats[g]).ravel() for g in SAMPLE_GROUPS])
    amax = float(VMAX) if VMAX is not None else float(
        np.percentile(both, VMAX_PCTL))
    amax = max(amax, 0.10)
    cmap = LinearSegmentedColormap.from_list("corr", COLOR_RAMP, N=256)
    norm = Normalize(vmin=-amax, vmax=amax)

    mantel = compute_mantel(obs)

    ox, oy = geo["ox"], geo["oy"]
    nodes = {
        TARGETS[0]: (ox + NODE_DX[0], oy + NODE_DY_FRAC[0] * n),
        TARGETS[1]: (ox + NODE_DX[1], oy + NODE_DY_FRAC[1] * n),
    }

    fig = plt.figure(figsize=(geo["fig_w"], geo["fig_h"]), facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(geo["x_min"], geo["x_max"])
    # 纵坐标向下增大，与屏幕一致：行号与列号的方向因此相同，格 (i, j) 画在 (j, i)
    ax.set_ylim(geo["y_max"], geo["y_min"])
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # 弧线先画、方格后画：弧线因此只在中带露出，不压在格上干扰读色
    draw_curves(ax, mantel, n, ox, oy, nodes)
    draw_triangle(ax, rmats[SAMPLE_GROUPS[0]], n, ox, oy, "low",
                  cmap, norm, amax)
    draw_triangle(ax, rmats[SAMPLE_GROUPS[1]], n, ox, oy, "up",
                  cmap, norm, amax)
    draw_var_labels(ax, n, ox, oy)
    draw_group_box(ax, 0.0, -GROUP_BOX_GAP, SAMPLE_GROUPS[0], "left")
    draw_group_box(ax, ox + n, oy + n + GROUP_BOX_GAP, SAMPLE_GROUPS[1],
                   "right")
    draw_nodes(ax, nodes)
    add_legends(fig, geo, cmap, norm)

    save_figures(fig)

    # ---- 诊断输出 ----
    print("     因子 %d 个，样本组 %s（样本量 %s），测试对象 %s"
          % (n, "、".join(SAMPLE_GROUPS),
             "、".join("%d" % obs[g][VARIABLES[0]].size
                       for g in SAMPLE_GROUPS), "、".join(TARGETS)))
    print("     弧线 %d 条，置换 %d 次。色阶范围正负 %.2f"
          % (len(SAMPLE_GROUPS) * n * len(TARGETS), N_PERM, amax))

    for g in SAMPLE_GROUPS:
        m = rmats[g]
        off = m[~np.eye(n, dtype=bool)]
        print("     %-10s 非对角系数 %.2f 至 %.2f，绝对值均值 %.3f"
              % (g, off.min(), off.max(), np.abs(off).mean()))

    print("     Mantel 检验（* p<0.05，** p<0.01，*** p<0.001）：")
    lines = []
    for g in SAMPLE_GROUPS:
        for t in TARGETS:
            cells = []
            for v in VARIABLES:
                r, p = mantel[(g, v, t)]
                cells.append("%s %+.2f%s" % (v, r, star_mark(p)))
            lines.append(("%-10s 对 %-14s" % (g, t), cells))
    print_mantel(lines)


def main_single():
    os.makedirs(OUT_DIR, exist_ok=True)

    obs = load_data_single()
    n = len(SINGLE_VARS)
    geo = plan_geometry_single(n)

    rmat = np.empty((n, n))
    pmat = np.empty((n, n))
    nn = obs[SINGLE_VARS[0]].size
    for i, a in enumerate(SINGLE_VARS):
        for j, b in enumerate(SINGLE_VARS):
            r = 1.0 if i == j else corr_value(
                obs[a], obs[b], SINGLE_CORR_KIND)
            rmat[i, j] = r
            pmat[i, j] = 1.0 if i == j else corr_p_value(r, nn)

    # 色阶范围**只取非对角元素**：对角恒为一，收进来会把整条色带压扁
    off = rmat[~np.eye(n, dtype=bool)]
    amax = float(VMAX) if VMAX is not None else float(
        np.percentile(np.abs(off), VMAX_PCTL))
    amax = max(amax, 0.10)
    cmap = LinearSegmentedColormap.from_list("corr", COLOR_RAMP, N=256)
    norm = Normalize(vmin=-amax, vmax=amax)

    mantel = compute_mantel_single(obs)
    ox, oy = geo["ox"], geo["oy"]
    nodes = nodes_single(geo, n)

    fig = plt.figure(figsize=(geo["fig_w"], geo["fig_h"]), facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(geo["x_min"], geo["x_max"])
    ax.set_ylim(geo["y_max"], geo["y_min"])
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # 连线先画、方格后画：连线因此只在白缝与矩阵外露出，不压在格内的数字上
    draw_curves_single(ax, mantel, n, ox, oy, nodes)
    draw_triangle_single(ax, rmat, pmat, n, ox, oy, cmap, norm)
    draw_var_labels_single(ax, n, ox, oy)
    draw_nodes_single(ax, nodes)
    add_legends_single(fig, geo, cmap, norm)

    save_figures(fig)

    # ---- 诊断输出 ----
    print("     变量 %d 个，外部对象 %s，样本量 %d"
          % (n, "、".join(SINGLE_TARGETS), nn))
    print("     格内相关取 %s，连线 %d 条，置换 %d 次。色阶范围正负 %.2f"
          % (SINGLE_CORR_KIND, n * len(SINGLE_TARGETS), N_PERM, amax))
    print("     非对角系数 %.2f 至 %.2f，绝对值均值 %.3f"
          % (off.min(), off.max(), np.abs(off).mean()))

    print("     Mantel 检验（* p<0.05，** p<0.01，*** p<0.001）：")
    lines = []
    for t in SINGLE_TARGETS:
        cells = []
        for v in SINGLE_VARS:
            r, p = mantel[(v, t)]
            cells.append("%s %+.2f%s" % (v, r, star_mark(p)))
        lines.append(("对 %s" % t, cells))
    print_mantel(lines)


def main():
    if LAYOUT == "dual":
        main_dual()
    else:
        main_single()


if __name__ == "__main__":
    # 命令行可临时切形态，便于在同一份文件里对照两形态的效果；不改参数区的默认值
    import sys
    if "--single" in sys.argv:
        LAYOUT = "single"
    elif "--dual" in sys.argv:
        LAYOUT = "dual"
    main()
