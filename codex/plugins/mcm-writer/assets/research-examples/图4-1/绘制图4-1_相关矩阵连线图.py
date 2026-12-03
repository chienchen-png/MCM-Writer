# -*- coding: utf-8 -*-
"""图4-1 关键变量的相关矩阵连线图（双三角错开形态）。

版式承 research-figures 的 D3.1「相关矩阵连线图」dual 形态，数据与配色换成本项目的。

双三角错开的道理
----------------
相关矩阵是对称的，一套完整方阵有一半是冗余的。本图把那冗余的一半用起来：

    左下三角    普通债券（对照组），列名在下方、行名在左侧
    右上三角    绿色债券（处理组），列名在上方、行名在右侧
    中间斜带    两个对象节点，弧线自两组各变量的对角格连至节点

两个三角沿对角线错开，各自的空缺区（左下的右上、右上的左下）相对，中间自然让出
一条斜带；节点与弧线落在带内，既不长途穿越矩阵，也不另占版面。

**为什么按绿色身份切分，不按上市状态。** 公司特征与渠道代理来自财务报表与持股
明细，非上市发行主体根本没有这些数据——按上市状态切分时，非上市一侧十个变量全为
零，右下大半个矩阵会是白的，那不是「结构不同」而是「变量不存在」。按绿色身份切分
则两侧都有值，矩阵画得满，且论证更直接：两类债券的变量关联结构是否一致。

**D1 必须整幅剔除。** 按绿色身份切分后，普通债券一侧 D1 恒为零、绿色债券一侧恒为
一，两侧方差均为零，相关系数的分母为零，相关无定义；作对象时曼特尔检验的距离向量
也全为零。故 D1 既不入矩阵，也不作对象。

曼特尔检验的低内存实现
----------------------
库内模板一次生成全部置换的距离矩阵，形状 (n_perm, n(n-1)/2)。演示用的 n 是二十四，
尚可；本项目 n 为 1500 时该矩阵要 8.96e6 乘 1500 乘 8 字节，即 107 GB，必然溢出。
故改为**分批置换**：每批十余次，中间矩阵峰值压在数百兆以内，代价是逐批循环。

计算口径
--------
矩阵系数用**全样本**（与第四章表4-4、表4-5 及数据分析报告 §3.5 同口径，可逐格核对）；
曼特尔检验用**等量随机子样本**（每组一千五百只），以控制计算量并使两侧精度相当。
二者样本不同，图注须说明。

运行方式：直接执行本脚本，无需参数。
输出：同目录下的 SVG 与 PNG 预览。
"""

import sys
import time
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.path import Path as MplPath
from matplotlib.textpath import TextPath
from scipy.stats import t as t_dist

warnings.filterwarnings("ignore")


# ============================================================================
# 路径
# ============================================================================

SCRIPT_DIR = Path(__file__).resolve().parent


def find_project_root(start):
    """自脚本所在目录向上找到项目根。

    **不写死 parents 的下标。** 本脚本会随图号调整而被移进子目录（如 4-1、4-2），
    每移一层下标就要改一次，改漏了便静默读不到数据。改为按标志物上溯：项目根是
    那个含 2_数据分析 的目录，找法不随层级变化
    """
    for candidate in (start, *start.parents):
        if (candidate / "2_数据分析").is_dir():
            return candidate
    raise FileNotFoundError(f"自 {start} 上溯未找到含 2_数据分析 的项目根")


PROJECT_ROOT = find_project_root(SCRIPT_DIR)
DATA_FILE = (PROJECT_ROOT / "2_数据分析" / "清洗后数据" / "最终数据"
             / "分析底表.dta")

OUT_SVG = SCRIPT_DIR / "图4-1_相关矩阵连线图.svg"


# ============================================================================
# 变量
# ============================================================================

# 矩阵内的十二个变量，顺序即行列顺序。按角色分段排列，使矩阵的分块结构可读：
# 债券特征、公司特征、渠道代理、宏观。标签用正文的变量号，定义见表4-2
MATRIX_VARS = (
    ("C1_LnAmount", "C1"),
    ("C2_Maturity", "C2"),
    ("C11_Size", "C11"),
    ("C12_Lev", "C12"),
    ("C13_ROA", "C13"),
    ("C14_ROE", "C14"),
    ("M1_NonfundInstHolding", "M1"),
    ("M2_FundHolding", "M2"),
    ("M4_Media", "M4"),
    ("M8_DeltaROA", "M8"),
    ("M12_DeltaGreenInnov", "M12"),
    ("C27_ProvinceGDP", "C27"),
)

# 中央斜带上的两个对象。第一个在上、第二个在下
TARGET_VARS = (
    ("Y1_Spread", "Y1"),
    ("C3_BondRating", "C3"),
)

# 分组变量。它决定两个三角的归属，本身方差在组内为零，故既不入矩阵也不作对象
GROUP_VAR = "D1"

SAMPLE_GROUPS = ("普通债券", "绿色债券")

# 样本量硬校验，取自第四章表4-4、表4-5
EXPECT_N_ALL = 7620
EXPECT_N_NON_GREEN = 5733
EXPECT_N_GREEN = 1887
EXPECT_MEAN_ALL = 1.4855379
EXPECT_MEAN_GREEN = 1.2667675
EXPECT_MEAN_NON_GREEN = 1.5575455
EXPECT_MEDIAN_ALL = 1.05715
CHECK_TOL = 1e-4


# ============================================================================
# 计算口径
# ============================================================================

SEED = 42

# 曼特尔检验的子样本量。取两侧等量，使相关系数与显著性在两组间可比；两侧各
# 一千五百只，是计算量与精度的折中（更详细的取舍见图注与需求文档）
MANTEL_N = 1500

# 置换次数。最小可报的 p 值即置换次数的倒数，故取九百九十九可报出 p 小于 0.001
N_PERM = 999

# 每批置换的次数。中间矩阵形状为 (batch, 对数)，对数在 n=1500 时为 1.12e6，
# 故 batch 取二十时峰值约五百四十兆，可容
PERM_BATCH = 20

MIN_PAIR_N = 30        # 成对样本少于该数则不计算相关系数
MIN_MANTEL_N = 30      # 曼特尔子样本少于该数则不作检验


# ============================================================================
# 版式
# ============================================================================

# 目标格边长与整图宽度上限。宽度上限取正文版心宽（A4 宽 21.00 减去左右页边距
# 各 3.18，即 14.64 厘米），故整图插入时不缩放
TARGET_CELL = 0.30              # 英寸
FIG_W_MAX = 14.64 / 2.54        # 英寸

# 右上三角相对左下三角的偏移，取变量数的比例。横偏移决定中带的宽窄
# （中带宽 = 横偏移减纵偏移），纵偏移取负值使右上三角整体上移
OFFSET_X_FRAC = 0.86
OFFSET_Y_FRAC = -0.28

NODE_DX = (0.50, 0.86)          # 两节点横坐标，自右上矩阵左缘起算
NODE_DY_FRAC = (0.30, 0.70)     # 两节点纵坐标，取变量数的比例。拉开一些，使两束
                                # 弧线不至于挤在一处
NODE_R = 0.20                   # 节点半径，单位为格。取大一些，使红点在弧线中仍可辨

# 连线起点处的圆点半径。直径比节点小一档，使读者一眼分得出主点与次点；
# 但太小时印出来只是个小黑点，故取到零点一五格
ORIGIN_R = 0.15

# 起点自格中心向下的微调量，单位为格。纵坐标向下增大，故取正值即下移
ORIGIN_DY = 0.16

LABEL_GAP_IN = 0.09             # 变量名距矩阵边缘，折合英寸，用于解格边长
ROW_LABEL_PAD = 0.20            # 右侧行名左端距矩阵右缘，单位为格
GROUP_LABEL_GAP = 0.90          # 分组名距矩阵边缘，单位为格

# 列名斜排的角度。斜排兼得横排与竖排之长：横排的标签一排齐整但占宽，竖排省宽
# 却使长名向下伸出一大截，图幅底部白占一条宽边。本图变量名短（二至三个字符），
# 斜排四十五度后横向投影半格不到，既省空间又一排齐整
XLAB_ANGLE = 45.0

# 图例列。**置于整图最左**，三块沿同一条中心线纵向排开。
#
# 列在以左而非右：右上矩阵的行名在最右、对角格外的弧线又向右鼓出，右侧再塞一列
# 图例会与行名抢位；而最左侧除了左下矩阵的行名之外全是空白，图例落在这里不挤。
LEGEND_W = 3.40                 # 列宽，单位为格。见下条关于宽度的说明

# 列右缘距行名左端。**留得宽一些，使图例与正图之间有明确的分隔**：
# 两者本来靠得很近，图例的数值与行名几乎贴在一起，读时容易串行
LEGEND_GAP = 1.45

# 列宽须容得下最宽的一行图例文字。图例条目形如「$< 0.001$」，六点五磅字号下
# 约需二点九格，加上线型样例与间隔约三点二格，故取三点四格。先前取二点八格时，
# 末位数字被图幅右缘裁掉（「0.001」显示为「0.00」）
#
# 三块图例之间的纵向间隔。每块为一个标题加四行条目，按六点五磅的字号与
# 零点五五的行距算约需三点七格。
#
# **间距按矩阵高度反推，使三块正好铺满矩阵的纵向范围，而不是紧贴在顶部。**
# 矩阵高十二格，三块的起点依次落在此范围内：首块顶对齐矩阵顶，末块（色条）
# 底距矩阵底留一点。先前取四点一格并把起点锚在**图幅顶缘**，图上便出现三块挤在
# 左上角一小片、底下一大片空白的局面
#
# **库内模板取二点五五格，是因其每块只有三行条目（曼特尔 p 与 r 各三档）；
# 本项目各四档，行数多一行，照搬模板会三块互叠**
LEGEND_ROW_H = 4.60
LEGEND_TOP_PAD = 0.10           # 首块图例顶距矩阵顶，单位为格
CBAR_H = 2.40                   # 色条高度，单位为格
CBAR_W = 0.62                   # 色条宽度，单位为格。取宽一些，使它在填充上仍读作
                                # 一个色块而非一根线（原取 0.52 乘格边，偏细）

# 每格先铺白底再叠按系数缩放的内层色块：白底使格网结构不因内层缩小而散开，
# 内层小则露出较多底色、看上去就淡，这是颜色之外又一条强度通道
C_CELL_BG = "#FFFFFF"
C_CELL_EDGE = "#7F7F7F"
LW_CELL = 0.38
C_DIAGONAL = "#E9E7E1"          # 对角格。变量与自身恒为一，无信息量却最深，故置中性

# 方格边长是否随相关系数绝对值缩放。**本图关闭。** 关尺后每格填满，读者循行循列
# 定位时不受内层小方块干扰；强度已由颜色深浅承担（发散色阶），不必再占一个通道。
# 库内模板默认开启，是因其因子数少（九个）、格大，边长差看得清；本图十二个变量，
# 格边约零点四七厘米，内层缩放会把格网拆得零碎
SIZE_BY_R = False
SIZE_MIN = 0.16
SIZE_MAX = 0.96

VMAX_PCTL = 99.0                # 色阶上限取该分位数，避免极端系数把色阶压扁
VMAX_MIN = 0.80                 # 但不得低于此值，否则零点九这类强相关会被截断得同色
VMAX_STEP = 0.20                # 色阶上限向上取整到该档的倍数
TICK_STEP = 0.50                # 色条刻度间隔


# ============================================================================
# 字体与配色。字号按执行清单 4.2 节的三档，配色承袭本项目统一色阶
# ============================================================================

FONT_CN = "SimSun"
FONT_EN = "Times New Roman"

FS_VAR = 8.0            # 变量名（行标签）
FS_NODE = 10.0          # 对象名略大于变量名，以维持层级但避免抢占视觉重心
FS_GROUP = 8.0          # 分组名
FS_LEGEND = 6.5         # 图例
FS_TICK = 7.0           # 色条刻度

C_WINE = "#74152D"
C_CORAL = "#C56F5D"
C_PAPER = "#EEEAE2"
C_BLUE = "#537A91"
C_BLUE_DARK = "#234E68"
C_OCHRE = "#AF8248"
C_GRAPHITE = "#333333"
C_GRID = "#D9D9D9"
C_ZERO = "#919191"

C_TEXT = C_GRAPHITE

# 方格填色：发散色阶。正相关为深蓝端、负相关为深酒红端，零附近为米白
COLOR_RAMP = [C_WINE, C_CORAL, C_PAPER, C_BLUE, C_BLUE_DARK]

# 弧线颜色按曼特尔 p 值分四档。三档显著色都取色阶暖端的近邻，与方格的冷端
# （正相关）拉开；不显著者用浅灰后退，使一束线里只有少数几条抢眼
SIG_RAMP = (C_WINE, C_CORAL, C_OCHRE)
C_NS = C_GRID
P_BINS = (0.001, 0.01, 0.05)

# 弧线粗细按曼特尔 r 分三档。
#
# **分档界依实际分布定，不照搬模板。** 库内模板的演示数据是生态指标，曼特尔 r 可
# 达零点四以上，故其分档界取 0.20 与 0.40。本项目的曼特尔 r 实测落在 −0.12 至
# +0.15 之间，按 0.20 分档会使全部连线落进第一档，粗细全同——这正是先前「看着
# 粗细一样」的由来。故分档界改取 0.05 与 0.10，使三档都用得上
R_BINS = (0.05, 0.10)

# 三档线宽保留相关强度层级，同时降低最粗档的视觉重量
LINE_WIDTHS = (0.70, 1.15, 1.80)
LW_NS = 0.45                    # 不显著者画直线，线宽不分档

ALPHA_SIG = 0.95
ALPHA_NS = 0.85
BULGE_FRAC = 0.13               # 弧线外凸量，取两端点距离的比例

# 弧线向哪一侧外凸。两束各取一个固定方向，而非共用同一条旋转侧——共用时两束
# 会同向倾斜、看着像两条平行飘带；各取一侧则两束向外张开。纵坐标向下增大，
# 故 (0,-1) 是屏幕上方、(-1,0) 是屏幕左方
BOW_REF = {"low": (0.0, -1.0), "up": (-1.0, 0.0)}

C_NODE_FILL = C_WINE
C_NODE_EDGE = "#FFFFFF"
# 连线起点的圆点与对象节点同色，表明「这是同一条线的两端」；外面再围一道深色细边，
# 使这个小点在浅底、格线、弧线交叠处都定得住，不会糊成一个点
C_ORIGIN = C_WINE
C_ORIGIN_EDGE = C_GRAPHITE
C_GROUP_BOX = C_GRAPHITE

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"


# ============================================================================
# 数据读取与校验
# ============================================================================

def load_observations():
    """读底表，返回 {变量名: 一维数组}。"""
    import pandas as pd

    if not DATA_FILE.exists():
        raise FileNotFoundError(f"找不到底表：{DATA_FILE}")

    names = [v for v, _ in MATRIX_VARS] + [v for v, _ in TARGET_VARS]
    frame = pd.read_stata(DATA_FILE, convert_categoricals=False)

    missing = [v for v in names + [GROUP_VAR] if v not in frame.columns]
    if missing:
        raise ValueError("底表缺少字段：" + "、".join(missing))

    obs = {v: frame[v].astype(float).to_numpy() for v in names}
    obs[GROUP_VAR] = frame[GROUP_VAR].astype(float).to_numpy()
    return obs


def verify_sample(obs):
    """核对样本量与描述统计，与第四章表4-4、表4-5 一致。不通过即停。"""
    spread = obs["Y1_Spread"]
    green = obs[GROUP_VAR] == 1.0
    valid = np.isfinite(spread)

    checks = {
        "全样本有效观测": (float(valid.sum()), EXPECT_N_ALL, 0.0),
        "普通债券观测": (float((valid & ~green).sum()), EXPECT_N_NON_GREEN, 0.0),
        "绿色债券观测": (float((valid & green).sum()), EXPECT_N_GREEN, 0.0),
        "全样本均值": (float(spread[valid].mean()), EXPECT_MEAN_ALL, CHECK_TOL),
        "绿色债券均值": (float(spread[valid & green].mean()), EXPECT_MEAN_GREEN, CHECK_TOL),
        "普通债券均值": (float(spread[valid & ~green].mean()), EXPECT_MEAN_NON_GREEN, CHECK_TOL),
        "全样本中位数": (float(np.median(spread[valid])), EXPECT_MEDIAN_ALL, CHECK_TOL),
    }
    bad = []
    for label, (actual, expect, tol) in checks.items():
        if abs(actual - expect) > tol:
            bad.append(f"  {label}：实测 {actual:,.4f}，应为 {expect:,.4f}")
    if bad:
        raise ValueError("样本核对未通过：\n" + "\n".join(bad))
    return checks


# ============================================================================
# 相关系数与曼特尔检验
# ============================================================================

def pairwise_corr(data):
    """成对删除的相关系数矩阵与有效样本量矩阵。

    成对删除与 Stata 的 pwcorr 一致，也是第四章报告 §3.5 的口径。改用完整案例
    会因公司特征只有约六百个观测而把整张矩阵的样本压到五百以下。
    """
    n = len(data)
    corr_m = np.full((n, n), np.nan)
    size_m = np.zeros((n, n), dtype=int)

    for i in range(n):
        corr_m[i, i] = 1.0
        size_m[i, i] = int(np.isfinite(data[i]).sum())
        for j in range(i + 1, n):
            a, b = data[i], data[j]
            mask = np.isfinite(a) & np.isfinite(b)
            size_m[i, j] = size_m[j, i] = int(mask.sum())
            x, y = a[mask], b[mask]
            if x.size < MIN_PAIR_N:
                continue
            xc, yc = x - x.mean(), y - y.mean()
            den = np.sqrt(float(xc @ xc) * float(yc @ yc))
            if den > 0.0:
                corr_m[i, j] = corr_m[j, i] = float(xc @ yc / den)
    return corr_m, size_m


def corr_p_value(r, n):
    """相关系数的双侧 p 值，用 t 分布。"""
    if not np.isfinite(r) or n < 3 or abs(r) >= 1.0:
        return np.nan
    stat = abs(r) * np.sqrt((n - 2.0) / (1.0 - r * r))
    return float(2.0 * t_dist.sf(stat, n - 2))


def star_mark(p, bins=(0.001, 0.01, 0.05)):
    """按 p 值给星号。"""
    if not np.isfinite(p):
        return ""
    for mark, edge in zip(("***", "**", "*"), bins):
        if p < edge:
            return mark
    return ""


def mantel_test(x, y, n_perm=N_PERM, seed=SEED, batch=PERM_BATCH):
    """一元情形的曼特尔检验：比较两组成对绝对差的相关，置换法给 p 值。

    一元时距离只由观测之差决定，故不必真构造距离矩阵，直接取成对的绝对差即可。
    观测统计量算一次；置换分布**分批**生成，以避免库内模板一次生成
    (n_perm, 对数) 矩阵所导致的内存溢出。
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    x, y = x[mask], y[mask]
    n = x.size
    if n < MIN_MANTEL_N:
        return np.nan, np.nan

    iu, ju = np.triu_indices(n, k=1)
    distances = np.abs(x[iu] - x[ju])
    dist_c = distances - distances.mean()
    dist_ss = float(dist_c @ dist_c)
    if dist_ss <= 0.0:
        return np.nan, np.nan

    def r_of(vector):
        """向量或向量批与固定距离向量的相关。"""
        centered = vector - vector.mean(axis=-1, keepdims=True)
        num = centered @ dist_c
        den = np.sqrt((centered * centered).sum(axis=-1) * dist_ss)
        safe = np.where(den > 0.0, den, 1.0)
        return np.where(den > 0.0, num / safe, 0.0)

    observed = float(r_of(np.abs(y[iu] - y[ju])))

    rng = np.random.default_rng(np.random.SeedSequence([seed, n]))
    exceed, done = 0, 0
    while done < n_perm:
        size = min(batch, n_perm - done)
        permuted = np.array([rng.permutation(y) for _ in range(size)])
        rs = r_of(np.abs(permuted[:, iu] - permuted[:, ju]))
        exceed += int((rs >= observed).sum())
        done += size

    return observed, (exceed + 1.0) / (n_perm + 1.0)


def compute_mantel(obs):
    """两组的各变量对两对象各作一次曼特尔检验。

    按变量逐个做，不按整组做：按整组做时同一组对同一对象只有一组 r 与 p，
    各条连线会共用一种颜色与线宽，彼此分不出差别，而「哪些变量与对象关联得
    更紧」正是本图要回答的问题。

    两侧各抽等量子样本，使精度相当、视觉可比。
    """
    group = obs[GROUP_VAR] == 1.0
    result = {}

    for gi, gname in enumerate(SAMPLE_GROUPS):
        idx = np.flatnonzero(group) if gi == 1 else np.flatnonzero(~group)
        if idx.size > MANTEL_N:
            idx = np.random.default_rng(
                np.random.SeedSequence([SEED, gi])).choice(
                    idx, MANTEL_N, replace=False)
            idx = np.sort(idx)
        for var, _label in MATRIX_VARS:
            x = obs[var][idx]
            for target, _tlabel in TARGET_VARS:
                result[(gname, var, target)] = mantel_test(x, obs[target][idx])
    return result


# ============================================================================
# 版面解算
# ============================================================================

def label_inches(text, fontsize, family=FONT_EN):
    """字串的物理宽度，单位为英寸。

    **用 matplotlib 实测字形宽度，不用“中文字号、拉丁半个”的经验系数。** 经验系数
    对等宽字体尚可，对 Time New Roman 这种比例字体则误差可观：大写 M 约占一个全角，
    比系数估的高出一成有多，于是最宽的那个标签被图幅左缘裁掉（M12 显示为 VI12）。
    实测之法对字体与字串都自适应，改字号或改字体都不必重调系数。
    """
    prop = FontProperties(family=family, size=fontsize)
    return float(TextPath((0.0, 0.0), text, prop=prop).get_extents().width) / 72.0


def plan_geometry(n, row_label_in, col_label_in):
    """解算版面，返回格边长与坐标范围（单位为格）。

    **格边长须由宽度方程解出，不能用固定的目标格边长。** 目标格边长是每格的物理
    尺寸，而变量名的宽度是固定的物理量（字号决定），不随格缩放。若先按目标格边长
    布局、再用上限缩格，标签的物理宽度不变而可用格数变小，标签就会被裁或互相重叠。

    故令 core 为不含标签的横向格数，解

        core * c + 左行名 + 右行名 + 边距 = 整图宽

    得 c = (整图宽 - 标签总宽 - 边距) / core。左右两侧都有行名（左下矩阵的在左、
    右上矩阵的在右），故行名宽度计入两次。
    """
    ox = OFFSET_X_FRAC * n
    oy = OFFSET_Y_FRAC * n

    core_x = ox + n + ROW_LABEL_PAD + LEGEND_W + LEGEND_GAP
    margin = 0.26
    c = (FIG_W_MAX - row_label_in * 2.0 - margin) / core_x
    c = min(c, TARGET_CELL)

    gap_cell = LABEL_GAP_IN / c
    # 列名区：斜排四十五度，标签以本列中心为锚、向两侧各伸一半，纵向占位为字串
    # 长度乘四十五度的正弦。再加名与矩阵的距离与一行余量
    slope = np.sin(np.deg2rad(XLAB_ANGLE))
    col_h_cell = (col_label_in * slope + LABEL_GAP_IN + 0.06) / c

    # 最左侧留出图例列。行名（左下矩阵的）在图例列之右
    x_min = -(LEGEND_W + LEGEND_GAP + row_label_in / c + gap_cell)
    x_max = ox + n + ROW_LABEL_PAD + row_label_in / c + gap_cell
    y_min = oy - (gap_cell + col_h_cell)
    y_max = n + gap_cell + col_h_cell

    return dict(n=n, ox=ox, oy=oy, cell=c, x_min=x_min, x_max=x_max,
                y_min=y_min, y_max=y_max, gap_cell=gap_cell,
                fig_w=(x_max - x_min) * c, fig_h=(y_max - y_min) * c)


def node_positions(geo):
    """两个对象节点的数据坐标。"""
    n, ox, oy = geo["n"], geo["ox"], geo["oy"]
    return [
        (ox + NODE_DX[k], oy + NODE_DY_FRAC[k] * n)
        for k in range(len(TARGET_VARS))
    ]


# ============================================================================
# 绘图
# ============================================================================

def draw_triangle(ax, rmat, n, ox, oy, which, cmap, norm, amax):
    """画一个三角矩阵。

    which 取 "low" 画左下三角（行号不小于列号），取 "up" 画右上三角。两种朝向
    是同一条对角线的两侧，故错开后恰好一上一下。

    每格先铺白底再叠按系数缩放的内层色块。**格线另起一遍画**：若在画每格时一并
    描边，后画的格会用白底把先画那格的右边与下边盖掉一半，格线只剩断续的点；待
    底色与色块全部铺完再统一描边，格网才连得起来。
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

    for x0, y0, i, j in cells:
        if i == j:
            ax.add_patch(mpatches.Rectangle(
                (x0, y0), 1.0, 1.0, facecolor=C_DIAGONAL,
                edgecolor="none", zorder=2))
            continue

        r = float(rmat[i, j])
        if not np.isfinite(r):
            continue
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

    for x0, y0, _i, _j in cells:
        ax.add_patch(mpatches.Rectangle(
            (x0, y0), 1.0, 1.0, facecolor="none", edgecolor=C_CELL_EDGE,
            linewidth=LW_CELL, joinstyle="miter", zorder=5))


def draw_var_labels(ax, geo):
    """变量名。

    四个方向各一排：左下矩阵的名在**左侧与下方**，右上矩阵的名在**上方与右侧**——
    各自贴着自己那个三角的两条直角边。两个三角用的是同一批变量，若名都放同一侧，
    读者会分不清哪一排名属于哪个三角。

    列名**斜排四十五度**，**以本列中心为锚**，故一排标签齐整地沿同一条斜线展开。
    库内模板把列名旋转九十度，长名会向下伸出一大截，图幅底部白占一条宽边；横排
    而奇偶列交错两行则使同一排的标签一上一下，读起来要来回跳。斜排兼得两者。
    行名不旋转，由格中心定位，左矩阵右对齐、右矩阵左对齐。
    """
    n, ox, oy = geo["n"], geo["ox"], geo["oy"]
    gap = geo["gap_cell"]

    for k, (_v, label) in enumerate(MATRIX_VARS):
        # 左下矩阵：行名在左，列名在下方
        ax.text(-gap, k + 0.5, label, fontsize=FS_VAR, color=C_TEXT,
                fontfamily=FONT_EN, ha="right", va="center", zorder=7)
        ax.text(k + 0.5, n + gap, label, fontsize=FS_VAR, color=C_TEXT,
                fontfamily=FONT_EN, ha="center", va="top",
                rotation=XLAB_ANGLE, rotation_mode="anchor", zorder=7)
        # 右上矩阵：列名在上方，行名在右
        ax.text(ox + k + 0.5, oy - gap, label, fontsize=FS_VAR, color=C_TEXT,
                fontfamily=FONT_EN, ha="center", va="bottom",
                rotation=XLAB_ANGLE, rotation_mode="anchor", zorder=7)
        ax.text(ox + n + ROW_LABEL_PAD, oy + k + 0.5, label, fontsize=FS_VAR,
                color=C_TEXT, fontfamily=FONT_EN, ha="left", va="center",
                zorder=7)


def draw_group_box(ax, x, y, text, ha):
    """分组名。

    位置取各自矩阵对角线的端点：左下矩阵的名在其左上角（对角线起点），右上矩阵的
    名在其右下角（对角线终点）。放在端点而非矩阵几何中心，是与「这一组的数据自
    对角线向一侧展开」的读法呼应；放在中心则会压在格上。

    **不套方框。** 图例与色条已占去右侧，方框反而把名字从图中“框”出来、显得笨重；
    故改用加粗文字，与变量名、对象名拉开区分即可。
    """
    ax.text(x, y, text, fontsize=FS_GROUP, color=C_TEXT,
            fontfamily=FONT_CN, fontweight="bold", ha=ha, va="center",
            zorder=8)


def draw_nodes(ax, nodes):
    """两个对象节点与各自的名称。**两个名称分置不同侧，不是一条规则。**

    Y1 在节点右上、C3 在节点左下，各自挑空白处落位：

        Y1   右上。它的右侧是右上三角之外的空白，上方又是两个三角之间的中带，
             名放这里不与任何元素相撞
        C3   左下。它的右侧密集着右上三角的方格、与那些向右鼓出的弧线，右下同样
             拥挤；左下才是空白，且中带下方的弧线较少，放得下

    把两者都放到左下是错的做法：C3 那里确实空，但 Y1 左下会与斜向的粗弧线交叉。
    """
    # 每个名称的落位：相对节点的偏移（格）与对齐方式
    placements = (
        (+NODE_R + 0.12, 0.0, "left", "center"),        # Y1，右侧居中
        (-NODE_R - 0.14, +NODE_R + 0.16, "right", "top"),  # C3，左下
    )
    for k, (_v, label) in enumerate(TARGET_VARS):
        nx, ny = nodes[k]
        ax.add_patch(mpatches.Circle(
            (nx, ny), radius=NODE_R, facecolor=C_NODE_FILL,
            edgecolor=C_NODE_EDGE, linewidth=0.9, zorder=10))
        dx, dy, ha, va = placements[k]
        ax.text(nx + dx, ny + dy, label, fontsize=FS_NODE, color=C_TEXT,
                fontfamily=FONT_EN, fontweight="normal", ha=ha, va=va,
                zorder=10)


def arc_path(p0, p1, bow, curved=True, bulge_frac=BULGE_FRAC):
    """两端点间的一条三次贝塞尔曲线；curved 为假时是一条直线。

    控制点放在连线的四分之一与四分之三处，再沿垂直方向外移一段；外移量取两端点
    距离的比例，故长弧与短弧的外凸程度一致。垂线有两个方向，取与 bow 同向的那
    一个，弧线因此总朝 bow 侧鼓出。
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
    return MplPath([tuple(p0), tuple(p0 + d * 0.25 + off),
                    tuple(p0 + d * 0.75 + off), tuple(p1)],
                   [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4,
                    MplPath.CURVE4])


def bin_index(p, bins):
    """按分档上界给出档号，自零起。"""
    if not np.isfinite(p):
        return len(bins)
    for k, edge in enumerate(bins):
        if p < edge:
            return k
    return len(bins)


def sig_color(k):
    """显著弧线按档号取色；落在最后一档时返回浅灰。"""
    return SIG_RAMP[k] if k < len(SIG_RAMP) else C_NS


def line_width(r):
    """曼特尔相关取对应线宽。"""
    if not np.isfinite(r):
        return LW_NS
    for k, edge in enumerate(R_BINS):
        if r < edge:
            return LINE_WIDTHS[k]
    return LINE_WIDTHS[-1]


def draw_curves(ax, mantel, geo, nodes):
    """自两组的各变量连到两个对象。

    **起点取对角格外侧那个空白方格的正中，不在三角内。** 左下矩阵取对角格右郴的
    那一格（列号为行号加一），右上矩阵取对角格左郴的那一格（列号为行号减一）；
    两处都在三角之外，格内无填色，点在正中一目了然。

    放在对角格内部是错的：对角格在三角内、又有填色（本图置中性灰），圆点混在格
    与格线里，读者看不出那是数据还是标记；且几十条线都自三角内部钻出来，看着乱。

    通过的检验画弧、未通过的画直线。弧线只有几条，一眼看出是哪几个变量与对象
    关联得紧；直线只补全「这个变量也测过」这一事实，细而直，自动后退。

    连线绘在方格之下（zorder 较小），故只在中带与方格之外可见，不压格干扰读色。
    """
    n, ox, oy = geo["n"], geo["ox"], geo["oy"]
    for gi, gname in enumerate(SAMPLE_GROUPS):
        bow = BOW_REF["low" if gi == 0 else "up"]
        for k, (var, _label) in enumerate(MATRIX_VARS):
            # 对角格外侧那个空白方格的正中，再向下压少许：格中心与上一行的弧线
            # 挨得太近，下压后点与线分得开。纵坐标向下增大，故加一个正量即下移
            src = ((k + 1.5, k + 0.5 + ORIGIN_DY) if gi == 0
                   else (ox + k - 0.5, oy + k + 0.5 + ORIGIN_DY))
            for tk, (target, _tlabel) in enumerate(TARGET_VARS):
                r, p = mantel[(gname, var, target)]
                ki = bin_index(p, P_BINS)
                significant = ki < len(SIG_RAMP)
                path = arc_path(src, nodes[tk], bow, curved=significant)
                if path is None:
                    continue
                ax.add_patch(mpatches.PathPatch(
                    path, facecolor="none", edgecolor=sig_color(ki),
                    lw=(line_width(r) if significant else LW_NS),
                    alpha=(ALPHA_SIG if significant else ALPHA_NS),
                    capstyle="round", zorder=6))
            # 起点圆点。压在弧线之上，使线的出处不被线本身盖住；向外圈一道深色
            # 边线，小点在浅底、格线、弧线交叠处都定得住
            ax.add_patch(mpatches.Circle(
                src, radius=ORIGIN_R, facecolor=C_ORIGIN,
                edgecolor=C_ORIGIN_EDGE, linewidth=0.55, zorder=8))


def nice_scale_max(value, step):
    """上限向上取整到整数档，使刻度落在范围内而不超出。"""
    return float(np.ceil(value / step) * step)


def scale_ticks(vmax, step):
    ticks, t = [], -vmax
    while t <= vmax + 1e-9:
        ticks.append(round(t, 6))
        t += step
    return ticks


def add_legends(fig, geo, cmap, norm, amax):
    """三块图例：曼特尔 p、曼特尔 r、皮尔逊 r。**置于整图最左侧，沿同一条中心线对齐。**

    列在以左而非右：右上矩阵的行名在最右、对角格外的弧线又向右鼓出，右侧再塞一列
    图例会与行名抢位；而最左侧除了左下矩阵的行名之外全是空白。

    三块分开而不合成一张：读者须分别查对——先看颜色判断显著性，再看粗细判断强度，
    最后查方格颜色读系数。合成一张会分不清哪个样例管哪个通道。

    **三块共一条中心线，是本节的关键。** 前两块是图例框，用 loc="upper center" 把
    框的水平中心锚在中心线上；第三块是色条，它没有「框」——真正占位的是色条条身与
    右侧那一列刻度数字。若按左缘对齐（fig.add_axes 的 x 即左缘），条身便会落在列的
    最左边，与上两块的居中位置错开半个列宽，看上去「反复往左偏」。故改为按**条身
    中心**定位：cax 的左缘取中心线减半个条宽。刻度数字向右伸出，仍在列内（列宽
    三点四格，条身零点六二格加数字约一点一格，合计不超过列宽）。
    """
    y_min, y_max = geo["y_min"], geo["y_max"]
    height = y_max - y_min
    x_center = geo["x_min"] + LEGEND_W / 2.0

    def fy(y):
        return (y_max - y) / height

    def fx(x):
        return (x - geo["x_min"]) / (geo["x_max"] - geo["x_min"])

    def block(title, entries, y_top):
        handles = [Line2D([0], [0], color=c, lw=w, solid_capstyle="butt")
                   for c, w, _lab in entries]
        labels = [lab for _c, _w, lab in entries]
        fig.legend(handles, labels, loc="upper center",
                   bbox_to_anchor=(fx(x_center), fy(y_top)), frameon=False,
                   fontsize=FS_LEGEND, ncol=1, handlelength=1.25,
                   labelspacing=0.55, handletextpad=0.45, borderaxespad=0.0,
                   title=title, title_fontsize=FS_LEGEND)

    # 首块顶对齐矩阵顶，而非图幅顶：矩阵自 oy 向下延伸十二格，图幅在此之下还留
    # 有列名区与下侧余量，若锚在图幅顶缘，三块会全挤在矩阵上方的空白里
    y = geo["oy"] + LEGEND_TOP_PAD
    block("曼特尔检验 $p$",
          [(SIG_RAMP[k], 1.9, "$< %g$" % P_BINS[k])
           for k in range(len(P_BINS))]
          + [(C_NS, 1.9, r"$\geq %g$" % P_BINS[-1])], y)

    y += LEGEND_ROW_H
    block("曼特尔相关 $r$",
          [("#4A4A4A", LINE_WIDTHS[k], "$< %.2f$" % R_BINS[k])
           for k in range(len(R_BINS))]
          + [("#4A4A4A", LINE_WIDTHS[-1], r"$\geq %.2f$" % R_BINS[-1])], y)

    y += LEGEND_ROW_H
    # 条身占图幅宽的比例。CBAR_W 是格数，乘格边长得到英寸，再除以图幅宽
    strip = CBAR_W * geo["cell"] / geo["fig_w"]
    cax = fig.add_axes([fx(x_center) - strip / 2.0, fy(y + CBAR_H),
                        strip, CBAR_H / height])
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax)
    cb.set_ticks(scale_ticks(amax, TICK_STEP))
    cb.ax.tick_params(labelsize=FS_TICK, length=2.4, width=0.6, pad=1.8)
    cb.outline.set_linewidth(0.6)
    cb.ax.set_title("皮尔逊 r", fontsize=FS_LEGEND, pad=5.0)

# ============================================================================
# 主程序
# ============================================================================

def main():
    started = time.monotonic()

    obs = load_observations()
    verify_sample(obs)
    print(f"[校验] 样本量与均值、中位数与第四章表4-4、表4-5 一致")

    n = len(MATRIX_VARS)
    row_label_in = max(label_inches(lab, FS_VAR) for _v, lab in MATRIX_VARS)
    col_label_in = max(label_inches(lab, FS_VAR) for _v, lab in MATRIX_VARS)
    geo = plan_geometry(n, row_label_in, col_label_in)
    print(f"[版面] 变量 {n} 个，格边长 {geo['cell']:.4f} 英寸 "
          f"= {geo['cell'] * 2.54:.3f} 厘米")
    print(f"[版面] 整图 {geo['fig_w'] * 2.54:.2f} x {geo['fig_h'] * 2.54:.2f} 厘米")

    # 相关系数矩阵用全样本，与报告 §3.5 同口径
    group = obs[GROUP_VAR] == 1.0
    data = [obs[v] for v, _ in MATRIX_VARS]

    rmats, size_mats = {}, {}
    for gi, gname in enumerate(SAMPLE_GROUPS):
        keep = group if gi == 1 else ~group
        masked = [np.where(keep, arr, np.nan) for arr in data]
        rmats[gname], size_mats[gname] = pairwise_corr(masked)

    both = np.concatenate([np.abs(rmats[g]).ravel() for g in SAMPLE_GROUPS])
    both = both[np.isfinite(both)]
    amax = float(np.percentile(both, VMAX_PCTL))
    amax = max(amax, VMAX_MIN)
    amax = nice_scale_max(amax, VMAX_STEP)

    cmap = LinearSegmentedColormap.from_list("corr", COLOR_RAMP, N=256)
    norm = Normalize(vmin=-amax, vmax=amax)

    print(f"[相关] 非对角系数 "
          + "；".join(
              f"{g} {np.nanmin(m):.2f} 至 {np.nanmax(m):.2f}"
              for g, m in rmats.items()))
    print(f"[色阶] 上限 {amax:.2f}（取其 {VMAX_PCTL:.0f} 分位后按 {VMAX_STEP} 取整）")

    print(f"[曼特尔] 两侧各抽 {MANTEL_N} 只，置换 {N_PERM} 次"
          f"（每批 {PERM_BATCH} 次），共 "
          f"{len(SAMPLE_GROUPS) * n * len(TARGET_VARS)} 对……")
    mantel = compute_mantel(obs)
    print(f"[曼特尔] 完成，耗时 {(time.monotonic() - started) / 60:.1f} 分钟")

    nodes = node_positions(geo)
    fig = plt.figure(figsize=(geo["fig_w"], geo["fig_h"]), facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(geo["x_min"], geo["x_max"])
    # 纵坐标向下增大，与屏幕一致：行号与列号方向相同，格 (i, j) 画在 (j, i)
    ax.set_ylim(geo["y_max"], geo["y_min"])
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # 弧线先画、方格后画：弧线因此只在中带露出，不压在格上干扰读色
    draw_curves(ax, mantel, geo, nodes)
    draw_triangle(ax, rmats[SAMPLE_GROUPS[0]], n, geo["ox"], geo["oy"],
                  "low", cmap, norm, amax)
    draw_triangle(ax, rmats[SAMPLE_GROUPS[1]], n, geo["ox"], geo["oy"],
                  "up", cmap, norm, amax)
    draw_var_labels(ax, geo)
    draw_group_box(ax, 0.0, -GROUP_LABEL_GAP, SAMPLE_GROUPS[0], "left")
    draw_group_box(ax, geo["ox"] + n, geo["oy"] + n + GROUP_LABEL_GAP,
                   SAMPLE_GROUPS[1], "right")
    draw_nodes(ax, nodes)
    add_legends(fig, geo, cmap, norm, amax)

    fig.savefig(OUT_SVG, format="svg", facecolor="white")
    plt.close(fig)

    # ---- 诊断输出 ----
    print()
    print(f"[OK] {OUT_SVG.name}")
    print()
    print("曼特尔检验结果（* p<0.05，** p<0.01，*** p<0.001）：")
    for gname in SAMPLE_GROUPS:
        for target, tlabel in TARGET_VARS:
            cells = []
            for var, vlabel in MATRIX_VARS:
                r, p = mantel[(gname, var, target)]
                cells.append(f"{vlabel} {r:+.2f}{star_mark(p)}")
            print(f"  {gname} 对 {tlabel}：")
            print("    " + "  ".join(cells))

    print()
    print("最高的六对相关（全样本内）：")
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            r = rmats[SAMPLE_GROUPS[0]][i, j]
            if np.isfinite(r):
                pairs.append((abs(r), MATRIX_VARS[i][1], MATRIX_VARS[j][1], r))
    for _a, la, lb, r in sorted(pairs, reverse=True)[:6]:
        print(f"  {la} 与 {lb}：{r:+.3f}")

    print()
    print(f"[未改] 版式承 D3.1 dual 形态；配色承本项目统一色阶")
    print(f"[口径] 矩阵系数用全样本（成对删除），曼特尔检验用等量子样本"
          f"（每组 {MANTEL_N} 只）")


if __name__ == "__main__":
    main()
