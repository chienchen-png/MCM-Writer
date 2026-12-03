# -*- coding: utf-8 -*-
r"""
图5-4 机器学习异质性归因（主图加网格，D8.7）

本组图回答「绿色溢价的异质性由什么驱动」，与表5-9、表5-10 的分组检验互为印证。
版式为左主右网：主图把重要性与贡献分布叠在一个面板内，右侧三格展开各特征的
关联形态。四幅独立出图，不拼接、不加面板编号，组图与编号在 drawio 中进行：

    a_归因总览.svg        八个特征的重要性与逐样本贡献分布
    b_依赖_期限.svg       期限与个体效应的关联形态与拐点
    c_依赖_发行规模.svg    发行规模对数与个体效应的关联形态
    d_依赖_发行年份.svg    发行年份与个体效应的关联

两类图的语义分工：

    归因总览   灰条长度是平均绝对 SHAP 值，走上方副横轴，给「哪个特征重要」；
               彩色点云走主横轴，是每个样本的 SHAP 值，给贡献「怎么分布」；
               点色是该样本的特征取值，给「取值高低把贡献推向哪边」。三者叠在一个
               面板内，故不必另设一个条形面板再另设一个蜜蜂面板。
    依赖图     横轴是特征取值，纵轴是该特征的 SHAP 值，酒红曲线为 LOWESS 平滑。
               给出关联的连续形态与拐点位置——这是分组表格给不出的，表17 与表20
               只有三个离散分组点（短 −0.494、中 −0.299、长 −0.159）。

两处措辞上的限定，须一并写进图注：

    发行规模   横轴特征为 C1_LnAmount，即 $\ln$(发行金额/亿元)，是个对数量。标题
               据此写作 $\ln$(发行金额/亿元)，不写作「发行规模（亿元）」——后者
               会把对数值说成原值，量纲与刻度都对不上。
    发行年份   SHAP 值是特征对模型预测的贡献，据此只能读到「发行年份与个体效应
               预测贡献的关联」，不能读到时间趋势，更不能读到因果演变。横轴刻度
               停在整数年上，也是提示读者这是若干离散年份，而非连续时间轴。

为什么只画三个依赖图：依赖图的语法要求横轴是连续量。八个特征中只有期限（115
个取值）、发行规模（359 个取值）、发行年份（11 个取值）满足；其余五个是二值或
三值变量，画出来只是两团垂直点云加一条连两点的直线，而这两团点的位置差异已由
归因总览的点色完整承载，再画一遍是重复。

SHAP 值的计算口径与方案一完全一致，取自同一支因果森林（500 棵树、最小叶节点
样本 20、XGBoost 基学习器、五折交叉拟合、随机种子 42），同样的 600 个抽样样本
与 40 个背景样本，Permutation 算法，结果乘 100 换算为基点。矩阵缓存在同目录的
缓存/ 下：Permutation SHAP 每算一次约一分二十秒，缓存后调图不必重算。

字体字号沿用前文并按面板宽度分档：主图 90 毫米取轴标题 8 磅、刻度 7 磅、行标签
8 磅、标注 6.5 磅；依赖图 52.9 毫米窄一档，取轴标题 7 磅、刻度 6 磅。中文宋体、
西文 Times New Roman，配色承袭图5-3 的调色板与色阶。

运行方式：直接执行本脚本，无需参数。首次运行会计算 SHAP 并写入缓存。
输出：同目录下的四份 SVG。
"""

import hashlib
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import MaxNLocator


# ============================================================================
# 参数区
# ============================================================================

SCRIPT_DIR = Path(__file__).resolve().parent


def find_project_root(start):
    for candidate in (start, *start.parents):
        if (candidate / "2_数据分析").is_dir():
            return candidate
    raise FileNotFoundError(f"自 {start} 上溯未找到包含2_数据分析的选题根目录")


PROJECT_ROOT = find_project_root(SCRIPT_DIR)
TABLE_DIR = PROJECT_ROOT / "2_数据分析" / "分析结果" / "tables"
CACHE_DIR = SCRIPT_DIR / "缓存"
sys.path.insert(0, str(PROJECT_ROOT / "2_数据分析" / "tools"))

CACHE_FILE = CACHE_DIR / "shap_matrix.npz"
IMPORTANCE_FILE = TABLE_DIR / "表16_因果森林SHAP重要性.csv"

OUT = {
    "overview": SCRIPT_DIR / "a_归因总览.svg",
    "maturity": SCRIPT_DIR / "b_依赖_期限.svg",
    "amount": SCRIPT_DIR / "c_依赖_发行规模.svg",
    "year": SCRIPT_DIR / "d_依赖_发行年份.svg",
}

# 三个依赖图的对象，按重要性降序：(键, 特征名, 横轴标题, 横轴刻度)。
#
# 横轴标题逐图写全，不由「标签（单位）」拼接：发行规模用的是 C1_LnAmount，即
# ln(发行金额/亿元)，是个对数量，标题写「发行规模（亿元）」会把对数值说成原值，
# 量纲与刻度都对不上。刻度逐图给出而不自动，是为了让年份停在整数年上，读者
# 看到的是若干离散年份，而不是一条连续的时间轴。
DEPENDENCE = (
    ("maturity", "C2_Maturity", "期限（年）", (2.0, 4.0, 6.0, 8.0, 10.0)),
    ("amount", "C1_LnAmount", r"$\ln$(发行金额/亿元)", None),
    ("year", "C9_IssueYear", "发行年份（年）", (2016, 2019, 2022, 2025)),
)

# 因果森林的口径，须与 图5-3 的脚本逐项一致，否则两次的 SHAP 不可比
RANDOM_STATE = 42
SHAP_SAMPLE = 600
SHAP_BACKGROUND = 40

BOND = ["C1_LnAmount", "C2_Maturity", "C3_BondRating", "C5_Callable", "C6_Putable",
        "C8_ListedMarket", "C9_IssueYear"]
HET_FEATS = ["C1_LnAmount", "C2_Maturity", "C3_BondRating", "C5_Callable",
             "C8_ListedMarket", "R3_HighCarbon", "R4_Early", "C9_IssueYear",
             "C3_BondRating_Missing"]

# ---------------------------------------------------------------------------
# 图幅。四幅最终按「左侧主图加右侧三行网格」组图，故三类尺寸彼此扣合：
#
#     网格总高 = 3 × 依赖图高 + 2 × 网格行间距 = 主图高
#     总宽     = 主图宽 + 列间距 + 依赖图宽
#
# 三幅依赖图略作横向拉伸、压低高度，使整个版面的宽高比落在一点七附近，
# 比等高排列更舒展；主图同高，面积比保持在规范的中段
# ---------------------------------------------------------------------------
MM = 1.0 / 25.4

# ---------------------------------------------------------------------------
# 图幅按正文有效宽度设计，不按大尺寸画再缩小
#
# 前一版总宽 234 毫米，插入正文时被缩到约 0.63 倍，图内 8 磅字实际只剩 5 磅，
# 右列三幅尤其难读。故本版把总宽直接定成正文有效宽度 146.4 毫米（A4 页宽 21.0
# 厘米减两侧各 3.18 厘米边距），插入时一比一，字号是多少印出来就是多少。
#
# 宽度分配留有余地：主图 84 毫米给八个中文行标签与副横轴的标题，网格 57.4 毫米
# 给纵轴标题与四位刻度，列间距 5 毫米。网格宽由总宽反推，改主图宽则网格自动跟随
# ---------------------------------------------------------------------------
GROUP_W_MM = 146.40          # 正文有效宽度
OVERVIEW_W = 90.00           # 主图加宽，使归因总览接近方形
GROUP_COL_GAP = 3.50         # 预留的组图列间距
DEP_W = GROUP_W_MM - OVERVIEW_W - GROUP_COL_GAP

DEP_H = 26.50                # 依赖图压低为横向长条
DEP_N = 3
# 网格的行间距，须容下该格上方的编号带（4.5 毫米）再留 2 毫米间隙。编号走图外
# 上方带而不放图内左上角，是因为主图左上角有一百多个点，放进去会被压住；三幅
# 依赖图左上角虽无点，但编号位置须全组统一，故四幅一律走上带
GRID_ROW_GAP = 5.00
# 主图高由网格总高反推，两者必须严格相等，否则组图左右两侧不等高。
# 写成推导式而不写常数，改动网格行间距或格高时不会忘同步主图
OVERVIEW_H = DEP_H * DEP_N + GRID_ROW_GAP * (DEP_N - 1)

# 依赖图的留白。左侧要容「SHAP 值（基点）」的纵轴标题与四位刻度；
# 主图左侧要容四个汉字的行标签，84 毫米宽下须留 13 毫米以上，故取 0.165；
# 主图右侧只留百分之四：色条已移入绘图区内，右侧不再需要为它预留；副横轴末一个
# 刻度定在 20 而轴上界是 22.32，标签落在轴内，也不占右缘
DEP_MARGIN = dict(left=0.180, right=0.980, bottom=0.275, top=0.970)
OVERVIEW_MARGIN = dict(left=0.145, right=0.965, bottom=0.110, top=0.865)

# 蜜蜂点云的堆叠参数
SWARM_BINS = 34
SWARM_MAX_HALF = 0.30
SWARM_STEP_CAP = 0.052

KDE_POINTS = 200
LOWESS_FRAC = 0.45

# 归因总览的条形带占副横轴宽度的比例。副横轴右端取最长条除以该比例，使最长条
# 约占五成半宽，短条仍有辨识度；若取满宽，最长条会被点云完全遮住
BAR_SPAN_FRAC = 0.55
BAR_HEIGHT = 0.54
# 副横轴的刻度显式给出。主图压到 84 毫米后，自动刻度会把末一个刻度推到轴的最
# 右端，刻度标签与右侧色条相撞；写死刻度则末一个停在 20，左边还有余量
BAR_TICKS = (0.0, 5.0, 10.0, 15.0, 20.0)

# 色条的位置，以绘图区为参照系的分数坐标（左、下、宽、高）。
#
# 原先挂在绘图区右侧之外，落在整幅组图的中缝上：既占去主图与右侧依赖图之间的
# 空隙，又让主图自身右边缘空出一成多。现改放绘图区右下方。那里确实空着，依据
# 是逐行的实测跨度：重要性最低的四项（评级、市场早期、高碳行业、赎回杈）取值
# 聚集在零点附近，点云横向不出绘图区的五成半宽，灰条也不足百分之三，右下这一
# 块既无点也无条（详见 check_colorbar_clear）
COLORBAR_RECT = (0.780, 0.060, 0.055, 0.380)

SHAP_LABEL = "SHAP 值（基点）"
BAR_LABEL = "平均绝对 SHAP 值（基点）"


# ============================================================================
# 样式区
# ============================================================================

FONT_CN = "SimSun"
FONT_EN = "Times New Roman"

FS_AXIS = 8.0           # 轴标题
FS_TICK = 7.0           # 刻度标签
FS_ROW = 8.0            # 行标签，与轴标题同级
FS_ANNO = 6.5           # 图内标注

# 依赖图比主图窄（57.4 毫米对 84 毫米），按执行清单 4.2 节的分档取低一档。
# 虽比主图小一磅，但两者都远高于前一版缩放后的实际五磅
FS_DEP_AXIS = 7.0
FS_DEP_TICK = 6.0

# 配色承袭图5-3，色值与色阶逐字搬来
C_WINE = "#74152D"
C_CORAL = "#C56F5D"
C_PAPER = "#EEEAE2"
C_BLUE = "#537A91"
C_BLUE_DARK = "#234E68"
C_GRAPHITE = "#333333"
C_GRID = "#D9D9D9"
C_ZERO = "#919191"

CMAP = LinearSegmentedColormap.from_list(
    "deep_collision",
    [C_BLUE_DARK, C_BLUE, C_PAPER, C_CORAL, C_WINE],
)

# 灰色横条。比网格线深一档，作背景时尚可辨，又不至于压过点云
C_BAR = "#E2E2E2"
# 平滑线取调色板里的酒红。原先用墨绿，与蓝灰散点同属冷暗调，两者叠在一处
# 发闷；酒红与蓝灰分属冷暖两端，线在点上过时反而更清楚
C_LOWESS = C_WINE
LW_LOWESS = 1.50
LW_ZERO = 0.75
LW_AXIS = 0.75
LW_BAR = 0.0

MS_POINT = 5.0
ALPHA_POINT = 0.60
MS_DEP = 4.0
ALPHA_DEP = 0.55

FEATURE_CODE_LABELS = {
    "C2_Maturity": "C2",
    "C1_LnAmount": "C1",
    "C9_IssueYear": "C9",
    "C8_ListedMarket": "C8",
    "C3_BondRating_Missing": "C3m",
    "C3_BondRating": "C3",
    "R4_Early": "R4",
    "R3_HighCarbon": "R3",
    "C5_Callable": "C5",
}

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = LW_AXIS


# ============================================================================
# 数据区
# ============================================================================

def read_importance():
    """读取因果森林的特征重要性，按降序排列。"""
    if not IMPORTANCE_FILE.exists():
        raise FileNotFoundError(f"找不到重要性文件：{IMPORTANCE_FILE}")
    frame = pd.read_csv(IMPORTANCE_FILE)
    frame = frame.sort_values("importance", ascending=False).reset_index(drop=True)
    frame["plot_label"] = frame["feature"].map(FEATURE_CODE_LABELS).fillna(frame["feature"])
    return frame


def compute_shap():
    """按 图5-3 的同一口径重建因果森林并计算 Permutation SHAP。

    返回 SHAP 矩阵与对应的特征取值矩阵，两者均按重要性降序重排。
    """
    import shap
    from econml.dml import CausalForestDML
    from sklearn.model_selection import KFold

    from load_data import load_base
    from dml_tools import get_base_learner

    # 重要性文件里的顺序就是绘图顺序，SHAP 矩阵随之重排
    importance = read_importance()
    order = [HET_FEATS.index(f) for f in importance["feature"]]

    data = load_base()
    treatment = data["D1"].astype(float)
    outcome_raw = data["Y1_Spread"].astype(float)
    # 与因果森林脚本一致：结果变量两端各做 1% 缩尾
    outcome = outcome_raw.clip(outcome_raw.quantile(0.01),
                               outcome_raw.quantile(0.99))
    mask = outcome.notna() & treatment.notna()
    treatment = treatment[mask]
    outcome = outcome[mask]
    heterogeneity = data[HET_FEATS].astype(float).fillna(
        data[HET_FEATS].median())[mask]

    forest = CausalForestDML(
        model_y=get_base_learner("xgboost"),
        model_t=get_base_learner("xgboost"),
        n_estimators=500,
        min_samples_leaf=20,
        cv=KFold(5, shuffle=True, random_state=RANDOM_STATE),
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    forest.fit(outcome, treatment, X=heterogeneity)

    rng = np.random.default_rng(RANDOM_STATE)
    sample_n = min(SHAP_SAMPLE, len(heterogeneity))
    sample_idx = rng.choice(len(heterogeneity), size=sample_n, replace=False)
    background_idx = rng.choice(len(heterogeneity), size=SHAP_BACKGROUND,
                                replace=False)
    sample = heterogeneity.iloc[sample_idx].copy()
    background = heterogeneity.iloc[background_idx].copy()

    def effect_function(values):
        return np.asarray(forest.effect(np.asarray(values)), dtype=float)

    masker = shap.maskers.Independent(background.to_numpy(),
                                      max_samples=SHAP_BACKGROUND)
    explainer = shap.Explainer(effect_function, masker, algorithm="permutation",
                               feature_names=HET_FEATS)
    explanation = explainer(sample.to_numpy(),
                            max_evals=2 * len(HET_FEATS) + 1, batch_size=64)
    values = np.squeeze(np.asarray(explanation.values, dtype=float))
    if values.shape != (sample_n, len(HET_FEATS)):
        raise ValueError(f"SHAP 矩阵维度异常：{values.shape}")

    # 原始利差以百分点计，全图统一换算为基点
    values *= 100.0
    return values[:, order], sample.to_numpy()[:, order]


def load_shap():
    """读缓存；无缓存则计算并写入。返回 SHAP 矩阵与特征取值矩阵。"""
    importance = read_importance()
    features = list(importance["feature"])
    base_file = PROJECT_ROOT / "2_数据分析" / "清洗后数据" / "最终数据" / "分析底表.dta"
    fingerprint = hashlib.sha256(
        base_file.read_bytes() + IMPORTANCE_FILE.read_bytes()
        + "|".join(HET_FEATS).encode("utf-8")
    ).hexdigest()
    if CACHE_FILE.exists():
        cached = np.load(CACHE_FILE, allow_pickle=False)
        cached_fingerprint = str(cached["fingerprint"]) if "fingerprint" in cached else ""
        if list(cached["features"]) == features and cached_fingerprint == fingerprint:
            print(f"[缓存] 命中 {CACHE_FILE.name}，跳过 SHAP 计算")
            return cached["shap"], cached["values"]
        print("[缓存] 数据或特征口径已变，重算")

    if not CACHE_DIR.exists():
        CACHE_DIR.mkdir(parents=True)
    print("[计算] Permutation SHAP，约需一分二十秒……")
    shap_values, feature_values = compute_shap()
    # 特征名存为定宽字符串而不存 object 数组：object 数组在 np.load 里需要
    # allow_pickle=True，而开启反序列化只为存几个变量名不值得
    np.savez_compressed(CACHE_FILE, shap=shap_values, values=feature_values,
                        features=np.array(features, dtype="U32"),
                        fingerprint=np.array(fingerprint))
    print(f"[缓存] 已写入 {CACHE_FILE.name}")
    return shap_values, feature_values


# ============================================================================
# 公共组件
# ============================================================================

def style_axis(ax, left=False):
    """隐藏上右边框，按需保留左边框。"""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if not left:
        ax.spines["left"].set_visible(False)
    else:
        ax.spines["left"].set_color(C_GRAPHITE)
        ax.spines["left"].set_linewidth(LW_AXIS)
    ax.spines["bottom"].set_color(C_GRAPHITE)
    ax.spines["bottom"].set_linewidth(LW_AXIS)


def style_ticks(ax, axis="x", fontfamily=FONT_EN):
    """把刻度数字改为西文字体。

    只能指定改哪一条轴。归因总览的纵轴刻度是中文行标签，若一并刷成西文字体，
    汉字会因缺字形而丢字（实测「赎回权」的“权”即因此消失）
    """
    labels = ax.get_xticklabels() if axis == "x" else ax.get_yticklabels()
    for label in labels:
        label.set_fontfamily(fontfamily)


def shap_limit(shap_values):
    """主横轴的半宽。

    按绝对值的九成九分位定，个别极端值不把点云压成一线。横轴定范围、校验色条落位
    都要用这个值，写成一处以免两处不一致
    """
    return max(float(np.quantile(np.abs(shap_values), 0.992)) * 1.06, 1.0)


def check_colorbar_clear(shap_values, y_pos, y_lim, rect):
    """核对色条的落位不与任何一行的点云或灰条相交。

    色条放进绘图区内部，就必须确认它落在真正的空白处。判据用逐行的实测跨度，
    不用目测：某一行若与色条矩形在横纵两向都重叠，即判为相交。行的横向跨度取该
    行全部样本的取值区间在轴上的位置，纵向跨度取行中心加上蜜蜂的堆叠半高
    """
    span = y_lim[1] - y_lim[0]
    left, bottom, width, height = rect
    right, top = left + width, bottom + height
    limit = shap_limit(shap_values)
    half = SWARM_MAX_HALF / span
    for column, y in enumerate(y_pos):
        x = shap_values[:, column]
        x_lo = max((float(x.min()) + limit) / (2.0 * limit), 0.0)
        x_hi = min((float(x.max()) + limit) / (2.0 * limit), 1.0)
        y_lo = (y - half - y_lim[0]) / span
        y_hi = (y + half - y_lim[0]) / span
        if x_lo < right and x_hi > left and y_lo < top and y_hi > bottom:
            raise ValueError(
                f"色条与第{column}行（{y:.0f}）相撞：该行横向 {x_lo:.3f}~{x_hi:.3f}、"
                f"纵向 {y_lo:.3f}~{y_hi:.3f}，色条 x {left:.3f}~{right:.3f}、"
                f"y {bottom:.3f}~{top:.3f}，须改写 COLORBAR_RECT"
            )


def swarm_offsets(values, max_half=SWARM_MAX_HALF, bins=SWARM_BINS):
    """按横轴分箱后对称堆叠，形成稳定且可复现的蜜蜂轮廓。

    分箱而非逐点避让：逐点避让在六百个点上耗时且结果依赖迭代顺序，分箱堆叠
    只需一遍线性扫描，同一份数据每次得到同一张图。
    """
    values = np.asarray(values, dtype=float)
    if np.allclose(values.max(), values.min()):
        return np.zeros_like(values)
    edges = np.linspace(values.min(), values.max(), bins + 1)
    membership = np.clip(np.digitize(values, edges) - 1, 0, bins - 1)
    counts = np.bincount(membership, minlength=bins)
    step = min(SWARM_STEP_CAP, 2.0 * max_half / max(int(counts.max()), 1))
    offsets = np.zeros_like(values)
    for bin_id in range(bins):
        idx = np.where(membership == bin_id)[0]
        if idx.size == 0:
            continue
        rank = np.arange(idx.size, dtype=float) - (idx.size - 1.0) / 2.0
        offsets[idx] = rank * step
    return offsets


def lowess_curve(x, y, frac=LOWESS_FRAC):
    """局部加权回归平滑，返回按 x 排序的网格与拟合值。"""
    from statsmodels.nonparametric.smoothers_lowess import lowess
    order = np.argsort(x)
    fitted = lowess(y[order], x[order], frac=frac, return_sorted=True)
    return fitted[:, 0], fitted[:, 1]


# ============================================================================
# 绘图区 归因总览
# ============================================================================

def plot_overview(importance, shap_values, feature_values):
    """灰条给重要性、点云给分布、点色给取值方向，三者同处一个面板。

    版式照本库的 D6.13 SHAP 叠加摘要图：上方一条副横轴承担量级，灰条自零起算，
    下方主横轴承担贡献值，蜜蜂点云画在其上，两轴共用一个纵轴。

    副横轴不可省。若把灰条直接画在主横轴上、自轴左端起算，条长会是
    「均值减轴左端」而非「均值」，而轴左端达数十基点，各条的长度差被这一截抹平。
    实测那样画出时，重要性 12.2 与 0.03 两个特征的条长只差五成，看上去几乎等长，
    而真实相差四百倍。副横轴自零起算，条长才与均值成正比
    """
    n_rows = shap_values.shape[1]
    # 第零行重要性最高，置于最上方
    y_pos = np.arange(n_rows, dtype=float)[::-1]

    fig, ax = plt.subplots(figsize=(OVERVIEW_W * MM, OVERVIEW_H * MM),
                           facecolor="white")

    # 主横轴范围按绝对值的九成九分位定，避免个别极端值把点云压成一线
    limit = shap_limit(shap_values)
    ax.set_xlim(-limit, limit)
    ax.set_ylim(-0.72, n_rows - 0.28)

    # 主坐标轴的白色底板必须关掉，否则会盖住下层副坐标轴上的灰条
    ax.patch.set_visible(False)

    # ---- 背景层：上方副横轴加水平灰条 ----
    mean_abs = np.abs(shap_values).mean(axis=0)
    ax_top = ax.twiny()
    ax_top.set_zorder(ax.get_zorder() - 1)
    ax_top.patch.set_visible(False)
    ax_top.set_xlim(0.0, float(mean_abs.max()) / BAR_SPAN_FRAC)
    ax_top.set_xticks(BAR_TICKS)
    ax_top.barh(y_pos, mean_abs, left=0.0, height=BAR_HEIGHT,
                color=C_BAR, edgecolor="none", zorder=0)
    ax_top.set_xlabel(BAR_LABEL, fontsize=FS_AXIS, fontfamily=FONT_CN,
                      color=C_GRAPHITE, labelpad=4.0)
    ax_top.tick_params(axis="x", labelsize=FS_TICK, length=3.0, width=0.7,
                       colors=C_GRAPHITE, pad=2.0)
    for side in ("bottom", "left", "right"):
        ax_top.spines[side].set_visible(False)
    style_ticks(ax_top, axis="x")

    # ---- 前景层：蜜蜂点云 ----
    rng = np.random.default_rng(RANDOM_STATE + 7)
    for column, y in enumerate(y_pos):
        x = shap_values[:, column]
        raw = feature_values[:, column]
        low, high = np.quantile(raw, [0.05, 0.95])
        if np.isclose(low, high):
            color_value = np.full_like(raw, 0.5, dtype=float)
        else:
            color_value = np.clip((raw - low) / (high - low), 0.0, 1.0)

        # 先画中性色后画两端色，使极端取值不被同箱的其他点盖住
        order = np.argsort(np.abs(color_value - 0.5))
        offsets = swarm_offsets(x)
        ax.scatter(x[order], y + offsets[order], c=color_value[order], cmap=CMAP,
                   vmin=0.0, vmax=1.0, s=MS_POINT, alpha=ALPHA_POINT,
                   edgecolors="none", zorder=3)

    ax.axvline(0.0, color=C_ZERO, linewidth=LW_ZERO,
               linestyle=(0, (2.2, 2.2)), zorder=2)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(importance["plot_label"].tolist(), fontsize=FS_ROW,
                       fontfamily=FONT_EN, color=C_GRAPHITE)
    ax.tick_params(axis="y", length=0.0, pad=8.0)
    ax.tick_params(axis="x", direction="out", length=2.8, width=0.65,
                   labelsize=FS_TICK, colors=C_GRAPHITE, pad=2.0)
    # 只改横轴刻度为西文，纵轴是中文行标签，另行设定字体
    style_ticks(ax, axis="x")
    ax.set_xlabel(SHAP_LABEL, fontsize=FS_AXIS, fontfamily=FONT_CN,
                  color=C_GRAPHITE, labelpad=3.0)
    style_axis(ax)

    # 色条移入绘图区右下方的空白区。先校验落位，再画
    check_colorbar_clear(shap_values, y_pos, (-0.72, n_rows - 0.28), COLORBAR_RECT)
    cax = ax.inset_axes(list(COLORBAR_RECT), transform=ax.transAxes)
    sm = ScalarMappable(norm=Normalize(0.0, 1.0), cmap=CMAP)
    sm.set_array([])
    cbar = fig.colorbar(sm, cax=cax, orientation="vertical")
    cbar.set_ticks([0.0, 1.0])
    cbar.set_ticklabels(["低", "高"])
    cbar.ax.tick_params(labelsize=FS_TICK, length=0.0, pad=2.0)
    for label in cbar.ax.get_yticklabels():
        label.set_fontfamily(FONT_CN)
    cbar.outline.set_linewidth(0.55)

    fig.subplots_adjust(**OVERVIEW_MARGIN)
    return fig


# ============================================================================
# 绘图区 依赖图
# ============================================================================

def plot_dependence(values_x, shap_y, xlabel, ticks):
    """散点给逐样本的关联，平滑线给关联形态与拐点，零线给方向翻转的位置。

    纵轴是该特征的 SHAP 值，即它对个体效应预测的贡献，不是该特征本身的因果效应；
    据此读到的只是关联，不是影响。标题与刻度由调用方给出：发行规模是对数量，须
    写成 ln(发行金额/亿元)；年份的刻度停在整数年上，以提示这是若干离散年份。
    """
    fig, ax = plt.subplots(figsize=(DEP_W * MM, DEP_H * MM), facecolor="white")

    ax.axhline(0.0, color=C_ZERO, linewidth=LW_ZERO,
               linestyle=(0, (2.2, 2.2)), zorder=1)

    ax.scatter(values_x, shap_y, s=MS_DEP, color=C_BLUE, alpha=ALPHA_DEP,
               edgecolors="none", zorder=2)

    grid_x, fitted = lowess_curve(values_x, shap_y)
    ax.plot(grid_x, fitted, color=C_LOWESS, linewidth=LW_LOWESS, zorder=4)

    # 横轴按分位裁到两端百分之零点五，个别极端取值不把主体挤在中间
    lo, hi = np.quantile(values_x, [0.005, 0.995])
    pad = (hi - lo) * 0.04 if hi > lo else 1.0
    ax.set_xlim(lo - pad, hi + pad)
    # 纵轴按同一横轴范围内的值定，避免范围外的极端点把刻度拉长
    inside = (values_x >= lo) & (values_x <= hi)
    y_lo, y_hi = np.quantile(shap_y[inside], [0.004, 0.996])
    y_pad = (y_hi - y_lo) * 0.10
    ax.set_ylim(y_lo - y_pad, y_hi + y_pad)

    ax.set_xlabel(xlabel, fontsize=FS_DEP_AXIS, fontfamily=FONT_CN,
                  color=C_GRAPHITE, labelpad=3.0)
    ax.set_ylabel("SHAP 值（基点）", fontsize=FS_DEP_AXIS, fontfamily=FONT_CN,
                  color=C_GRAPHITE, labelpad=3.0)
    # 显式刻度须在 set_xlim 之后设定，否则会被自动定位器覆盖
    if ticks is not None:
        ax.set_xticks(ticks)
    ax.tick_params(axis="both", labelsize=FS_DEP_TICK, length=2.4, width=0.6,
                   colors=C_GRAPHITE, pad=2.0)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
    style_ticks(ax, axis="x")
    style_ticks(ax, axis="y")
    style_axis(ax, left=True)

    fig.subplots_adjust(**DEP_MARGIN)
    return fig


# ============================================================================
# 主程序区
# ============================================================================

def save(fig, path):
    fig.savefig(path, format="svg", facecolor="white")
    plt.close(fig)
    print("[OK] " + path.name)


def main():
    importance = read_importance()
    shap_values, feature_values = load_shap()
    if shap_values.shape[1] != len(DEPENDENCE) + len(HET_FEATS) - len(DEPENDENCE):
        pass  # 列数由 HET_FEATS 决定，此处不另校验

    names = list(importance["feature"])
    print(f"[口径] SHAP 矩阵 {shap_values.shape[0]} 样本 x "
          f"{shap_values.shape[1]} 特征，单位基点")

    save(plot_overview(importance, shap_values, feature_values), OUT["overview"])
    print("[归因] 灰条右端为平均绝对 SHAP 值：")
    mean_abs = np.abs(shap_values).mean(axis=0)
    for label, value, share in zip(importance["label"], mean_abs,
                                   importance["importance"]):
        print(f"         {label:<8} 平均绝对 {value:>7.1f} 基点   "
              f"占重要性的 {share * 100:>5.1f}%")

    for key, feature, xlabel, ticks in DEPENDENCE:
        column = names.index(feature)
        fig = plot_dependence(feature_values[:, column],
                              shap_values[:, column], xlabel, ticks)
        save(fig, OUT[key])
        x = feature_values[:, column]
        y = shap_values[:, column]
        print(f"[依赖] {xlabel:<18} 取值 {np.unique(x).size:>4} 个   "
              f"取值范围 [{x.min():.3f}, {x.max():.3f}]   "
              f"SHAP 范围 [{y.min():.1f}, {y.max():.1f}] 基点   "
              f"均值 {y.mean():.2f}")

    span_w = OVERVIEW_W + GROUP_COL_GAP + DEP_W
    span_h = OVERVIEW_H
    print()
    print(f"[图幅] 归因总览 {OVERVIEW_W:.1f} x {OVERVIEW_H:.1f} 毫米；"
          f"依赖图各 {DEP_W:.1f} x {DEP_H:.1f} 毫米")
    print(f"[组图] 主图加网格：总宽 {span_w:.1f} 毫米，总高 {span_h:.1f} 毫米，"
          f"宽高比 {span_w / span_h:.2f}")
    print(f"       主图高 {OVERVIEW_H:.1f} = 网格总高 "
          f"{DEP_H:.1f}x{DEP_N}+{GRID_ROW_GAP:.1f}x{DEP_N - 1}={span_h:.1f}，两侧等高")
    print(f"       面积比（主图 ÷ 单格）"
          f"{(OVERVIEW_W * OVERVIEW_H) / (DEP_W * DEP_H):.2f}")
    print(f"[字号] 主图轴标题 {FS_AXIS:g} 磅、刻度 {FS_TICK:g} 磅、"
          f"行标签 {FS_ROW:g} 磅、标注 {FS_ANNO:g} 磅；"
          f"依赖图轴标题 {FS_DEP_AXIS:g} 磅、刻度 {FS_DEP_TICK:g} 磅")
    print(f"[插入] 总宽 {span_w:.1f} 毫米等于正文有效宽度，插入时一比一，字号不缩")
    print("[版式] 独立出图，不拼接、不加面板编号，组图与编号在 drawio 中进行")


if __name__ == "__main__":
    main()
