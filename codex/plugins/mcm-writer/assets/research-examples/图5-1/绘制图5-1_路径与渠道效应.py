# -*- coding: utf-8 -*-
"""
图5-1 绿色溢价的路径与渠道效应

一幅两面板组图。两个面板共用同一份正式结果与同一套聚类重抽样记录，各自独立
出图，排版时再拼合：

    面板a  森林图加山脊密度。八项效应的点估计与百分位区间为骨架，行内再叠一条
           重抽样密度脊线，误差棒给出精度、脊线给出分布形状。
    面板b  路径分解散点图。横轴为第一段路径系数 β、纵轴为第二段路径系数 γ，
           叠加十字区间与等乘积等值线，用于读出传导断在哪一环。

数据口径：N=708 只债券，其中绿色债券 240 只，涉及 289 个发行人，聚类重抽样
499 次。全部数值从正式 CSV 与重抽样记录读取，不在脚本内手录，也不从 Markdown
表格反算。

运行方式：直接执行本脚本，无需参数。
输出：同目录下的两份 SVG，供排版时按组图布版。
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from scipy.stats import gaussian_kde


# ============================================================================
# 参数区
# ============================================================================

SCRIPT_DIR = Path(__file__).resolve().parent
def find_project_root(start):
    """向上查找包含数据分析目录的选题根目录。"""
    for candidate in (start, *start.parents):
        if (candidate / "2_数据分析").is_dir():
            return candidate
    raise FileNotFoundError(f"自 {start} 上溯未找到包含2_数据分析的选题根目录")


PROJECT_ROOT = find_project_root(SCRIPT_DIR)
TABLE_DIR = PROJECT_ROOT / "2_数据分析" / "分析结果" / "tables"
TOOLS_DIR = PROJECT_ROOT / "2_数据分析" / "tools"

PATH_TABLE = TABLE_DIR / "表7_渠道中介分解.csv"
SUMMARY_TABLE = TABLE_DIR / "表7_渠道汇总.csv"
BOOTSTRAP_JSONL = (
    PROJECT_ROOT / "2_数据分析" / "代码" / "机制分析代码"
    / "渠道不显著诊断" / "stage5_formal_main_bootstrap.jsonl"
)

OUT_A = SCRIPT_DIR / "图5-1_a.svg"
OUT_B = SCRIPT_DIR / "图5-1_b.svg"

EXPECTED_N = 708
EXPECTED_N_GREEN = 240
EXPECTED_N_ISSUERS = 289
EXPECTED_BOOTSTRAP = 499

# 图幅取三比二，两个面板同尺寸。单位换算后的实际尺寸为 12.30 x 8.20 厘米
FIG_HEIGHT = 8.20 / 2.54
FIG_WIDTH = FIG_HEIGHT * 3.0 / 2.0

# 四项代理与四项汇总的顺序，两个面板共用。顺序固定，不按估计值重排
PATH_ORDER = ["M1_NonfundInstHolding", "M2_FundHolding",
              "M8_DeltaROA", "M12_DeltaGreenInnov"]
PATH_LABELS = {
    "M1_NonfundInstHolding": r"$\mathrm{M1}$",
    "M2_FundHolding": r"$\mathrm{M2}$",
    "M8_DeltaROA": r"$\mathrm{M8}$",
    "M12_DeltaGreenInnov": r"$\mathrm{M12}$",
}
# 面板b的散点标签。点都聚在零点附近，长名会互相压住，故用短名
PATH_SHORT = {
    "M1_NonfundInstHolding": r"$\mathrm{M1}$",
    "M2_FundHolding": r"$\mathrm{M2}$",
    "M8_DeltaROA": r"$\mathrm{M8}$",
    "M12_DeltaGreenInnov": r"$\mathrm{M12}$",
}
PATH_GROUP = ["pref", "pref", "fund", "fund"]

SUM_ORDER = ["pref", "fund", "NDE", "tau_total"]
SUM_LABELS = {
    "pref": r"$\mathrm{NIE}_{\mathrm{p}}$",
    "fund": r"$\mathrm{NIE}_{\mathrm{f}}$",
    "NDE": r"$\mathrm{NDE}$",
    "tau_total": r"$\widehat{\tau}_{\mathrm{S}}$",
}

# 面板a 的八行纵向位置：移除M7后保留原有分组与汇总行的位置
Y_POSITIONS = [9.0, 8.2, 6.6, 5.8, 4.5, 3.7, 2.4, 1.6]
# 两条分组虚线的位置：代理路径与渠道汇总之间、渠道汇总与定价效应之间
DIVIDER_Y = (5.10, 3.05)

X_LABEL_EFFECT = "效应（基点）"

# 面板a 的山脊密度参数。原先是只占行距四分之一、填充极淡的半眼，看上去像贴在
# 行线上的装饰片；现按山脊图的处理放大加实，使分布成为行内的一层数据：
#
#   RIDGE_H      脊高。对行距 0.8 即占五成七。上限由分组虚线卡住——偏好渠道行
#                在 4.5、上一条虚线在 5.10，故脊高加基线偏移不得超过 0.55
#   RIDGE_OFFSET 基线与行线的距离，留一点是为了让误差棒的端帽露出来
#   RIDGE_ALPHA  填充不透明度。与第五章其余分布图统一取 0.55，使缩小排版后
#                色彩仍有足够浓度，同时保留误差棒与点标记的辨识度
#   RIDGE_TAIL   尾部截断，取峰高的千分之八
RIDGE_H = 0.46
RIDGE_OFFSET = 0.05
RIDGE_ALPHA = 0.55
RIDGE_TAIL = 0.008

# 面板b 的等乘积等值线。两段路径的乘积即渠道分量，故曲线兼作乘积等值线，
# 点落在哪一支以内，其路径乘积便不超过该档
PRODUCT_LEVELS = [0.005, 0.010, 0.020]
# 曲线在原点两侧的截断量。双曲线在 β 趋近零时趋于竖直渐近线，不截断会聚成
# 一条竖带横穿数据簇
BETA_CLIP = 0.06

# 面板b 的标签偏移，单位为点。五个点连同十字臂都挤在零点一带，标签一律外推
# 到各自的十字外侧，让文字落在臂与臂之间的空隙里：
#
#   M2_FundHolding   十字右上。点在最上方，右上方恰好无臂
#   M8_DeltaROA      十字左上，纵向压低。原先贴到基金持股的横臂上，现下移到
#                    自身横臂与基金持股横臂的正中
#   M1_NonfundInstHolding 十字右下。右移量以本行文字不撞上绿色创新的竖臂为限
#   M12_GreenInnov   十字右下，越过机构持股横臂的右端，落在横臂之下的空当
LBL_OFFSETS = {
    "M2_FundHolding": (13, 13),
    "M8_DeltaROA": (-9, 7),
    "M1_NonfundInstHolding": (3, -11),
    "M12_DeltaGreenInnov": (13, -6),
}


# ============================================================================
# 样式区
# ============================================================================

FONT_CN = "SimSun"
FONT_EN = "Times New Roman"
FS_AXIS = 8.0
FS_TICK = 7.0
FS_ROW = 8.0
FS_ANNO = 6.5
FS_FORMULA_ROW = 9.2
FS_FORMULA_AXIS = 10.0
FS_FORMULA_ANNO = 7.5

C_WINE = "#74152D"
C_CORAL = "#C56F5D"
C_BLUE = "#537A91"
C_BLUE_DARK = "#234E68"
C_GRAPHITE = "#333333"
C_GRID = "#D9D9D9"
C_ZERO = "#919191"

# 与图5-2至图5-4共用红蓝发散色系，并保留渠道与效应的固定颜色语义
C_PREF = C_BLUE
C_FUND = C_CORAL
C_DIRECT = C_WINE
C_TOTAL = C_GRAPHITE
# 面板B的线、气泡与图例使用色阶两端，增强小幅组图中的颜色辨识度
C_PREF_B = C_BLUE_DARK
C_FUND_B = C_WINE
C_AXIS = "#333333"
C_DIVIDER = C_GRID
C_PRODUCT = "#B0B0B0"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"


# ============================================================================
# 数据区
# ============================================================================

def read_csv(path):
    """读取正式 CSV，并兼容常见中文编码。"""
    if not path.exists():
        raise FileNotFoundError(f"找不到数据文件：{path}")
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return pd.read_csv(path, encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise UnicodeError(f"无法识别 CSV 编码：{path}")


def require_columns(frame, columns, source):
    missing = [column for column in columns if column not in frame.columns]
    if missing:
        raise ValueError(f"{source}缺少字段：{', '.join(missing)}")


def validate_sample(frame, source):
    """核对样本口径与聚类重抽样次数。"""
    checks = {
        "n": EXPECTED_N,
        "n_green": EXPECTED_N_GREEN,
        "n_issuers": EXPECTED_N_ISSUERS,
        "bootstrap_valid": EXPECTED_BOOTSTRAP,
    }
    for column, expected in checks.items():
        values = set(pd.to_numeric(frame[column], errors="raise").astype(int))
        if values != {expected}:
            raise ValueError(f"{source}的{column}应全部为{expected}，实际为{sorted(values)}")


def load_mediator_scales():
    """返回正式共同样本中四项中介变量的样本标准差。"""
    sys.path.insert(0, str(TOOLS_DIR))
    try:
        from load_data import get_main_sample, load_base
    finally:
        sys.path.pop(0)

    sample = get_main_sample(load_base()).dropna(subset=PATH_ORDER)
    if len(sample) != EXPECTED_N:
        raise ValueError(
            f"中介变量标准化样本应为{EXPECTED_N}只债券，实际为{len(sample)}"
        )
    scales = sample[PATH_ORDER].astype(float).std(ddof=1)
    if scales.isna().any() or (scales <= 0).any():
        raise ValueError("中介变量标准差缺失或非正")
    return scales


def load_paths():
    """读取路径结果，并将两段系数换算到标准化中介量纲。"""
    frame = read_csv(PATH_TABLE)
    required = [
        "mediator", "beta", "beta_ci_low", "beta_ci_high",
        "gamma", "gamma_ci_low", "gamma_ci_high",
        "NIE", "NIE_ci_low", "NIE_ci_high",
        "n", "n_green", "n_issuers", "bootstrap_valid",
    ]
    require_columns(frame, required, PATH_TABLE.name)
    validate_sample(frame, PATH_TABLE.name)

    selected = frame.set_index("mediator").reindex(PATH_ORDER)
    if selected.index.has_duplicates or selected.isna().all(axis=1).any():
        raise ValueError("路径效应表缺少核心代理或存在重复代理")

    def col(name):
        return pd.to_numeric(selected[name], errors="raise").to_numpy() * 100.0

    scales = load_mediator_scales().reindex(PATH_ORDER).to_numpy(dtype=float)

    return pd.DataFrame({
        "key": PATH_ORDER,
        "label": [PATH_LABELS[k] for k in PATH_ORDER],
        "short": [PATH_SHORT[k] for k in PATH_ORDER],
        "group": PATH_GROUP,
        "style": ["path_pref", "path_pref", "path_fund", "path_fund"],
        "bootstrap_key": [f"{k}:NIE" for k in PATH_ORDER],
        "estimate": col("NIE"),
        "low": col("NIE_ci_low"),
        "high": col("NIE_ci_high"),
        "beta": selected["beta"].to_numpy(dtype=float) / scales,
        "beta_low": selected["beta_ci_low"].to_numpy(dtype=float) / scales,
        "beta_high": selected["beta_ci_high"].to_numpy(dtype=float) / scales,
        "gamma": selected["gamma"].to_numpy(dtype=float) * scales,
        "gamma_low": selected["gamma_ci_low"].to_numpy(dtype=float) * scales,
        "gamma_high": selected["gamma_ci_high"].to_numpy(dtype=float) * scales,
    })


def load_summary():
    """读取渠道汇总与同样本参考总效应，单位统一为基点。"""
    frame = read_csv(SUMMARY_TABLE)
    required = [
        "channel", "estimate", "ci_low", "ci_high",
        "n", "n_green", "n_issuers", "bootstrap_valid",
    ]
    require_columns(frame, required, SUMMARY_TABLE.name)
    validate_sample(frame, SUMMARY_TABLE.name)

    selected = frame.set_index("channel").reindex(SUM_ORDER)
    if selected.index.has_duplicates or selected.isna().all(axis=1).any():
        raise ValueError("渠道汇总表缺少指定结果或存在重复渠道")

    return pd.DataFrame({
        "key": SUM_ORDER,
        "label": [SUM_LABELS[k] for k in SUM_ORDER],
        "group": SUM_ORDER,
        "style": ["sum_pref", "sum_fund", "NDE", "tau_total"],
        "bootstrap_key": SUM_ORDER,
        "estimate": pd.to_numeric(selected["estimate"], errors="raise").to_numpy() * 100.0,
        "low": pd.to_numeric(selected["ci_low"], errors="raise").to_numpy() * 100.0,
        "high": pd.to_numeric(selected["ci_high"], errors="raise").to_numpy() * 100.0,
    })


def read_bootstrap(paths, summary):
    """读取逐次重抽样估计，返回键到基点序列的映射。

    路径系数与渠道分量在 CSV 中均为百分点，读取后统一乘一百转为基点，
    与图上的量纲一致。
    """
    if not BOOTSTRAP_JSONL.exists():
        raise FileNotFoundError(f"找不到重抽样记录：{BOOTSTRAP_JSONL}")

    records = []
    with BOOTSTRAP_JSONL.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                records.append(json.loads(line))

    replicates = [int(record["replicate"]) for record in records]
    if len(records) != EXPECTED_BOOTSTRAP or len(set(replicates)) != EXPECTED_BOOTSTRAP:
        raise ValueError("重抽样记录数或编号不符合正式口径")

    keys = list(summary["bootstrap_key"])
    for key in paths["key"]:
        keys.extend([f"{key}:NIE", f"{key}:beta", f"{key}:gamma"])

    draws = {}
    for key in keys:
        values = np.asarray([record["values"][key] for record in records
                             if key in record.get("values", {})], dtype=float)
        values = values[np.isfinite(values)]
        if len(values) != EXPECTED_BOOTSTRAP:
            raise ValueError(f"{key}有效重抽样次数不是{EXPECTED_BOOTSTRAP}")
        draws[key] = values * 100.0
    return draws


def check_interval(paths, summary, draws):
    """核对正式表所载的百分位区间与重抽样记录的分位数一致。

    图上的区间必须来自正式表，不得由标准误反算，故两侧对得上才算通过。
    """
    for frame in (paths, summary):
        for _, row in frame.iterrows():
            low, high = np.quantile(draws[row["bootstrap_key"]], [0.025, 0.975])
            if not np.allclose([low, high], [row["low"], row["high"]], atol=1e-9):
                raise ValueError(f"{row['bootstrap_key']}的重抽样分位数与正式表不一致")


def load_all():
    paths, summary = load_paths(), load_summary()
    draws = read_bootstrap(paths, summary)
    check_interval(paths, summary, draws)
    return paths, summary, draws


# ============================================================================
# 绘图区 公用件
# ============================================================================

def new_figure():
    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")
    return fig, ax


def style_axis(ax):
    """隐藏上右边框，保留左、下边框。"""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(C_AXIS)
        ax.spines[side].set_linewidth(0.75)


def draw_point(ax, y, row, color, marker, hollow, line_width, marker_size):
    """绘制一行的点估计与百分位区间。"""
    estimate, low, high = row["estimate"], row["low"], row["high"]
    ax.errorbar(
        estimate, y,
        xerr=np.array([[estimate - low], [high - estimate]]),
        fmt=marker, markersize=marker_size,
        markerfacecolor="white" if hollow else color,
        markeredgecolor=color, markeredgewidth=1.0,
        ecolor=color, elinewidth=line_width,
        capsize=2.0, capthick=0.85, zorder=5,
    )


def style_of(group):
    """返回面板B的渠道颜色与点形。"""
    if group == "pref":
        return C_PREF_B, "o"
    if group == "fund":
        return C_FUND_B, "s"
    if group == "NDE":
        return C_DIRECT, "D"
    return C_TOTAL, "o"


# ============================================================================
# 绘图区 面板a 森林图加山脊密度
# ============================================================================

def point_styles():
    """面板a 六类行的点形、线宽与点径。汇总行取空心，与代理路径区分。"""
    return {
        "path_pref": (C_PREF, "o", False, 1.05, 4.0),
        "path_fund": (C_FUND, "s", False, 1.05, 4.0),
        "sum_pref": (C_PREF, "o", True, 1.15, 5.0),
        "sum_fund": (C_FUND, "s", True, 1.15, 5.0),
        "NDE": (C_DIRECT, "D", False, 1.25, 5.0),
        "tau_total": (C_TOTAL, "o", True, 1.40, 5.6),
    }


def density_curve(values, x_lo, x_hi):
    """求一条重抽样分布的核密度，并截去尾部。

    核平滑会造出原数据没有的连续性，故在峰值以下截断，使曲线只覆盖样本
    实际落到的范围；截断越松形状越完整，越紧越接近样本的真实边界。
    """
    spread = max(float(np.std(values, ddof=1)), 0.35)
    lo = max(x_lo, float(np.min(values)) - 0.45 * spread)
    hi = min(x_hi, float(np.max(values)) + 0.45 * spread)
    grid = np.linspace(lo, hi, 400)
    density = gaussian_kde(values, bw_method="scott")(grid)

    visible = density >= density.max() * RIDGE_TAIL
    grid, density = grid[visible], density[visible]
    # 每条脊线各自归一化到同一高度：脊高只表形状，量级由横轴的宽度给出，
    # 宽度不足十四基点的行因此也能立起来
    return grid, density / density.max() * RIDGE_H


def style_panel_a_axis(ax, frame):
    """面板a 的坐标区：共用横轴、两条分组虚线、行名置于坐标区左侧。"""
    ax.axvline(0, color=C_ZERO, linewidth=0.70, linestyle=(0, (2.2, 2.2)), zorder=1)

    ax.set_xlim(-85, 10)
    ax.set_xticks([-80, -60, -40, -20, 0])
    ax.set_ylim(1.0, 9.55)
    ax.set_yticks([])
    ax.set_xlabel(X_LABEL_EFFECT, fontsize=FS_AXIS, fontfamily=FONT_CN)
    ax.tick_params(axis="x", direction="out", length=3.0, width=0.7,
                   labelsize=FS_TICK, colors=C_AXIS)
    for label in ax.get_xticklabels():
        label.set_fontfamily(FONT_EN)
    style_axis(ax)
    ax.spines["left"].set_visible(False)

    transform = ax.get_yaxis_transform()
    for y, text in zip(Y_POSITIONS, frame["label"].tolist()):
        ax.text(-0.035, y, text, transform=transform, ha="right", va="center",
                fontsize=FS_FORMULA_ROW, fontfamily=FONT_EN,
                color=C_AXIS, clip_on=False)

    for y in DIVIDER_Y:
        ax.axhline(y, color=C_DIVIDER, linewidth=0.75,
                   linestyle=(0, (4.0, 3.0)), zorder=1)


def plot_panel_a(paths, summary, draws):
    """面板a：八项效应的点估计与区间，行内叠一条重抽样密度脊线。"""
    frame = pd.concat([paths, summary], ignore_index=True)
    styles = point_styles()

    fig, ax = new_figure()
    for (_, row), y in zip(frame.iterrows(), Y_POSITIONS):
        color, marker, hollow, line_width, marker_size = styles[row["style"]]

        grid, density = density_curve(draws[row["bootstrap_key"]], -85.0, 10.0)
        baseline = y + RIDGE_OFFSET
        ax.fill_between(grid, baseline, baseline + density,
                        facecolor=color, alpha=RIDGE_ALPHA, linewidth=0, zorder=2)
        ax.plot(grid, baseline + density, color=color,
                linewidth=0.70, alpha=0.95, zorder=3)

        draw_point(ax, y, row, color, marker, hollow, line_width, marker_size)

    style_panel_a_axis(ax, frame)
    fig.subplots_adjust(left=0.21, right=0.975, bottom=0.15, top=0.97)
    return fig


# ============================================================================
# 绘图区 面板b 路径分解散点图
# ============================================================================

def draw_product_curves(ax, xlim, ylim):
    """绘制等乘积双曲线族，正负两组，并画出两条零参考线。"""
    beta = np.linspace(xlim[0], xlim[1], 600)
    for level in PRODUCT_LEVELS:
        for sign in (1.0, -1.0):
            with np.errstate(divide="ignore", invalid="ignore"):
                gamma = sign * level / beta
            inside = ((gamma >= ylim[0]) & (gamma <= ylim[1])
                      & np.isfinite(gamma) & (np.abs(beta) >= BETA_CLIP))
            if not np.any(inside):
                continue
            ax.plot(beta[inside], gamma[inside], color=C_PRODUCT, linewidth=0.55,
                    linestyle=(0, (3.0, 2.4)), zorder=1, alpha=0.9)

    ax.axhline(0, color=C_ZERO, linewidth=0.70, linestyle=(0, (2.2, 2.2)), zorder=1)
    ax.axvline(0, color=C_ZERO, linewidth=0.70, linestyle=(0, (2.2, 2.2)), zorder=1)


def plot_panel_b(paths, draws):
    """面板b：以两段路径系数为坐标的分解散点图。

    十字区间：横臂为第一段路径的区间，纵臂为第二段路径的区间。不用填充椭圆，
    两条路径的区间都宽且多数组跨零，椭圆会互相覆盖成色块。
    """
    beta_lo = float(min(paths["beta_low"]))
    beta_hi = float(max(paths["beta_high"]))
    gamma_lo = float(min(paths["gamma_low"]))
    gamma_hi = float(max(paths["gamma_high"]))
    xlim = (beta_lo - 0.08 * (beta_hi - beta_lo), beta_hi + 0.10 * (beta_hi - beta_lo))
    ylim = (gamma_lo - 0.08 * (gamma_hi - gamma_lo), gamma_hi + 0.10 * (gamma_hi - gamma_lo))

    fig, ax = new_figure()
    draw_product_curves(ax, xlim, ylim)

    for _, row in paths.iterrows():
        color, _ = style_of(row["group"])
        ax.plot([row["beta_low"], row["beta_high"]], [row["gamma"], row["gamma"]],
                color=color, linewidth=0.85, alpha=0.90, zorder=3)
        ax.plot([row["beta"], row["beta"]], [row["gamma_low"], row["gamma_high"]],
                color=color, linewidth=0.85, alpha=0.90, zorder=3)

    # 气泡面积按路径乘积的绝对值缩放，以最大者定标。注意乘积此处已是基点，
    # 定标量须同单位，否则气泡面积会大上百倍
    nie_max = float(np.abs(paths["estimate"]).max())
    for _, row in paths.iterrows():
        color, marker = style_of(row["group"])
        size = 18.0 + 110.0 * abs(row["estimate"]) / nie_max
        ax.scatter([row["beta"]], [row["gamma"]], s=size, marker=marker,
                   facecolors=color, edgecolors="white", linewidths=0.7, zorder=6)

    for _, row in paths.iterrows():
        dx, dy = LBL_OFFSETS[row["key"]]
        ax.annotate(row["short"], (row["beta"], row["gamma"]),
                    xytext=(dx, dy), textcoords="offset points",
                    fontsize=FS_FORMULA_ANNO, fontfamily=FONT_EN, color=C_AXIS,
                    ha="left" if dx > 0 else "right", va="center", zorder=7)

    handles = [
        Line2D([], [], color=C_PREF_B, marker="o", linestyle="none",
               markersize=4.2, markeredgecolor="white", markeredgewidth=0.6,
               label="偏好渠道"),
        Line2D([], [], color=C_FUND_B, marker="s", linestyle="none",
               markersize=4.2, markeredgecolor="white", markeredgewidth=0.6,
               label="基本面渠道"),
    ]
    legend = ax.legend(handles=handles, fontsize=FS_ANNO, frameon=False,
                       loc="upper left", borderaxespad=0.2, handletextpad=0.5,
                       labelspacing=0.35, handlelength=1.0)
    legend.set_zorder(20)

    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xlabel(r"$\overline{\widehat{\beta}}_k$", fontsize=FS_FORMULA_AXIS,
                  fontfamily=FONT_EN)
    ax.set_ylabel(r"$\overline{\widehat{\gamma}}_k$", fontsize=FS_FORMULA_AXIS,
                  fontfamily=FONT_EN)
    ax.tick_params(labelsize=FS_TICK, colors=C_AXIS, length=2.4, width=0.6)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontfamily(FONT_EN)
    style_axis(ax)

    ax.text(xlim[1] * 0.99, PRODUCT_LEVELS[-1] / (xlim[1] * 0.99),
            r"$\mathrm{NIE}_k$ 等值线", fontsize=FS_FORMULA_ANNO,
            fontfamily=FONT_CN,
            color=C_PRODUCT, ha="right", va="bottom", zorder=2)

    fig.subplots_adjust(left=0.145, right=0.975, bottom=0.175, top=0.975)
    return fig


# ============================================================================
# 主程序区
# ============================================================================

def save(fig, path):
    fig.savefig(path, format="svg", facecolor="white")
    plt.close(fig)
    print("[OK] " + path.name)


def main():
    paths, summary, draws = load_all()

    save(plot_panel_a(paths, summary, draws), OUT_A)
    save(plot_panel_b(paths, draws), OUT_B)

    print(f"[口径] N={EXPECTED_N}，绿色债券={EXPECTED_N_GREEN}，"
          f"发行人={EXPECTED_N_ISSUERS}，有效重抽样={EXPECTED_BOOTSTRAP}")
    print(f"[图幅] {FIG_WIDTH * 2.54:.2f} x {FIG_HEIGHT * 2.54:.2f} 厘米，三比二")
    print("[单位] 效应与路径系数均为基点，CSV 的百分点乘一百")
    print("[版式] 面板a 森林图加山脊密度；面板b 两段路径的分解散点图")


if __name__ == "__main__":
    main()
