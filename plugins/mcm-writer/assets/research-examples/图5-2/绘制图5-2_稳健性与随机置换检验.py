# -*- coding: utf-8 -*-
"""图5-2 绿色债券利差效应的稳健性与随机置换检验。

三面板结构、图幅、行序、面板划分均不变：

    (a) 四种基学习器下的平均效应、95% 区间与抽样分布
    (b) 交叉拟合折数与债券品种范围变化下的平均效应、区间与抽样分布
    (c) 500 次随机置换估计的经验点阵分布与真实标签估计

面板 (a)、(b) 的最终尺寸均为 7.20 x 4.80 cm；面板 (c) 为 14.64 x 4.80 cm。
后者的宽度恰等于两个前者加列间距 2.40 厘米的装配间隙，故下排通栏能与上排
严丝合缝；它同时等于正文版心宽（A4 宽 21.00 减左右页边距各 3.18），插入时
不必缩放。三个面板等高，两排比例一致。

三处改动
--------
一、山脊的数据来源。原版由点估计与解析标准误反推正态曲线：

        density = exp(−(x − θ̂)² / (2 · ŜE²))

    这条曲线不含额外数据，读者从误差棒区间能读到的与从钟形能读到的一样。
    现改由真实的发行人聚类重抽样序列求核密度，口径照 dml_tools 的
    run_mediation_rerun：抽样单位为发行人（Orgid）有放回，种子
    SeedSequence([42, replicate])、replicate 从 1 到 499，估计器为 LinearDML，
    与表11、表13 的生成脚本一致。真实分布可以偏离正态，偏态或多峰都看得见。
    改后与图5-1 的面板a 同构，全文的森林图共用一套画法。

二、字号。原版五档字号全为 8 磅，现按执行清单 4.2 节的三档：轴标题 8 磅、
    刻度 7 磅、行标签 8 磅、图内标注 6.5 磅，与图5-1 一致。

三、配色。颜色定义改为直接引用图5-3 调色板的常量，零线灰由 #8F8F8F
    校正为调色板的 #919191，其余中性色一并按调色板归类。

误差棒的口径未改，仍为「估计值 ± 1.96 × 解析标准误」，与表11、表13 一致。
故同一行上误差棒给解析区间、脊线给真实抽样分布；两者假设不一致时，本身即是
正态近似不准的证据，图注须说明二者来源不同。全部结果直接读取正式文件。
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde
from matplotlib.colors import LinearSegmentedColormap


# ============================================================================
# 路径与图幅
# ============================================================================

SCRIPT_DIR = Path(__file__).resolve().parent


def find_project_root(start):
    for candidate in (start, *start.parents):
        if (candidate / "2_数据分析").is_dir():
            return candidate
    raise FileNotFoundError(f"自 {start} 上溯未找到包含2_数据分析的选题根目录")


PROJECT_ROOT = find_project_root(SCRIPT_DIR)
TABLE_DIR = PROJECT_ROOT / "2_数据分析" / "分析结果" / "tables"

METHOD_TABLE = TABLE_DIR / "表11_方法稳健性.csv"
SAMPLE_TABLE = TABLE_DIR / "表13_样本稳健性.csv"
PLACEBO_TABLE = TABLE_DIR / "表12_安慰剂检验.csv"
NULL_ARRAY = TABLE_DIR / "null_thetas.npy"
# 发行人聚类重抽样记录，由 05d_稳健性bootstrap.py 生成。七个设定的真实抽样
# 分布都由它而来，路径写死以免找不到时静默降级回正态近似
BOOTSTRAP_JSONL = (PROJECT_ROOT / "2_数据分析" / "代码" / "稳健性分析代码"
                   / "05_稳健性" / "稳健性bootstrap.jsonl")

OUT_A = SCRIPT_DIR / "图5-2_a_基学习器稳健性.svg"
OUT_B = SCRIPT_DIR / "图5-2_b_估计设定与样本稳健性.svg"
OUT_C = SCRIPT_DIR / "图5-2_c_随机置换检验.svg"

CM = 1.0 / 2.54
FIG_AB = (7.20 * CM, 4.80 * CM)
FIG_C = (14.64 * CM, 4.80 * CM)

# 横轴范围。原版为 −55 至 10，容不下真实重抽样分布的左尾：Lasso 的 2.5% 分位
# 已接近 −50，个别重抽样到 −60 以下，故下界扩到 −65
X_MIN, X_MAX = -65.0, 10.0
X_TICKS = [-60, -50, -40, -30, -20, -10, 0, 10]

# 面板(c) 的横轴另行聚焦。它与(a)(b) 不同源：(a)(b) 要容纳 −65 至 10 的真实
# 重抽样分布，而(c) 的两组内容只落在两处——真实标签 −35.98，以及置换分布
# −5.62 至 6.05。沿用 −65 起会使右侧八成图面空着，故下界收到 −40，恰好
# 容下真实标签并留出标注余地
C_X_MIN, C_X_MAX = -40.0, 10.0
C_X_TICKS = [-40, -30, -20, -10, 0, 10]
CI_LEVEL = 1.96

EXPECTED_REPLICATES = 499
MIN_RIDGE_SAMPLE = 30       # 有效重抽样少于此数则不画脊线


# ============================================================================
# 字体与颜色。字号按执行清单 4.2 节的三档；配色承袭图5-3 的调色板
# ============================================================================

FONT_CN = "SimSun"
FONT_EN = "Times New Roman"
FS_AXIS = 8.0           # 轴标题
FS_TICK = 7.0           # 刻度标签
FS_ROW = 8.0            # 行标签，与轴标题同级
FS_ANNO = 6.5           # 图内标注

# 图5-3 的调色板与色阶，逐字搬来。色阶自深蓝经米白至酒红，冷端与暖端对立；
# 图5-3 的箱体与散点、图5-4 的分组与贡献条都由这条色阶着色，全文的图形观感由
# 它统一。本图不另取色，所有前景色都在此色阶上取样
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

# 三种行角色在色阶上的位置。色阶的两个端点承载对立的语义，暖端与中点之间再分
# 出一档给真值参照：
#
#   基准设定   1.00  #74152D  深酒红。它是全部比较的锚点，故取承重最大的一端
#   真值参照   0.75  #C56F5D  珊瑚。它与置换检验的真实标签是同一个估计，
#                             故单独一色以接上第三幅面板
#   替代设定   0.00  #234E68  深蓝。承载其余各行，与锚点分居色阶两端
#
# 三个位置都取饱和度较高的取样点，不用色阶的中段：脊线填充的不透明度只有四成，
# 中段与米白相邻，经这一衰减便泛白，看不出色相
ROLE_LEVELS = {"baseline": 1.00, "true": 0.75, "other": 0.00}
C_ROLE = {role: CMAP(level) for role, level in ROLE_LEVELS.items()}

# 中性色与置换面板的用色
C_DIRECT = C_GRAPHITE
C_NULL = C_BLUE
C_NULL_LIGHT = "#D9DEE0"
C_NULL_EDGE = "#5F737C"
C_AXIS = C_GRAPHITE
C_TEXT = C_GRAPHITE

# 脊线参数。脊高与基线偏移沿用图5-1 的面板a；填充不透明度提到 0.55，使色阶
# 端点在填充上仍保持饱和，呈参考图那种浓度
RIDGE_H = 0.46
RIDGE_OFFSET = 0.05
RIDGE_ALPHA = 0.55
RIDGE_POINTS = 320

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"


# ============================================================================
# 数据读取与核验
# ============================================================================

def read_csv(path):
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


def add_interval(frame):
    result = frame.copy()
    for column in ("theta", "se"):
        result[column] = pd.to_numeric(result[column], errors="raise") * 100.0
    result["low"] = result["theta"] - CI_LEVEL * result["se"]
    result["high"] = result["theta"] + CI_LEVEL * result["se"]
    return result


def read_bootstrap():
    """读真实的发行人聚类重抽样记录，换算为基点。

    记录不全时不静默降级，直接报错：若允许降级回正态近似，图会照旧出，但脊线
    又成了空数据，改版即失去意义
    """
    import json

    if not BOOTSTRAP_JSONL.exists():
        raise FileNotFoundError(
            f"找不到重抽样记录：{BOOTSTRAP_JSONL}\n"
            f"请先运行 05d_稳健性bootstrap.py 生成"
        )
    records = []
    with BOOTSTRAP_JSONL.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    valid = [r for r in records if "error" not in r]
    if len(valid) < EXPECTED_REPLICATES:
        raise ValueError(
            f"有效重抽样为{len(valid)}次，不足{EXPECTED_REPLICATES}次。"
            f"重抽样可能尚未跑完，或存在失败记录"
        )

    draws = {}
    for key in valid[0]["values"].keys():
        values = np.asarray([r["values"][key] for r in valid], dtype=float)
        values = values[np.isfinite(values)]
        if values.size < MIN_RIDGE_SAMPLE:
            raise ValueError(f"{key}的有效重抽样只有{values.size}个，无法求核密度")
        draws[key] = values * 100.0
    return draws


def load_effect_panels():
    methods = read_csv(METHOD_TABLE)
    samples = read_csv(SAMPLE_TABLE)
    require_columns(methods, ["learner", "k", "theta", "se", "n", "category"], METHOD_TABLE.name)
    require_columns(samples, ["label", "theta", "se", "n"], SAMPLE_TABLE.name)

    learner_order = ["lasso", "rf", "xgboost", "lightgbm"]
    learner_labels = {
        "lasso": "Lasso",
        "rf": "随机森林",
        "xgboost": "XGBoost",
        "lightgbm": "LightGBM",
    }
    panel_a = methods.loc[methods["category"] == "A_基学习器"].copy()
    panel_a = panel_a.drop_duplicates("learner").set_index("learner").reindex(learner_order)
    if panel_a.isna().all(axis=1).any():
        raise ValueError("方法稳健性表缺少四种基学习器中的至少一种")
    panel_a = panel_a.reset_index()
    panel_a["display"] = panel_a["learner"].map(learner_labels)
    panel_a["role"] = ["true", "other", "baseline", "other"]
    # 脊线的数据来源：学习器名即重抽样记录的键
    panel_a["boot_key"] = panel_a["learner"]
    panel_a = add_interval(panel_a)

    fold_order = [2, 5, 10]
    folds = methods.loc[
        (methods["learner"] == "xgboost") & methods["k"].isin(fold_order)
    ].copy()
    folds = folds.drop_duplicates("k").set_index("k").reindex(fold_order).reset_index()
    if folds.isna().all(axis=1).any():
        raise ValueError("方法稳健性表缺少 K=2、K=5 或 K=10 的结果")
    folds["display"] = [r"$K=2$", r"$K=5$", r"$K=10$"]
    folds["role"] = ["other", "baseline", "other"]
    # K=5 与面板a 的 XGBoost 是同一个设定，共用同一条重抽样序列
    folds["boot_key"] = [f"k{k}" if k != 5 else "xgboost" for k in folds["k"]]

    restricted = samples.loc[samples["label"].astype(str).str.startswith("S2 ")].copy()
    if len(restricted) != 1:
        raise ValueError("样本稳健性表应且只应包含一行 S2 结果")
    restricted["display"] = "公司债与中票"
    restricted["role"] = "other"
    restricted["boot_key"] = "S2"

    common = ["display", "theta", "se", "n", "role", "boot_key"]
    panel_b = pd.concat([folds[common], restricted[common]], ignore_index=True)
    panel_b = add_interval(panel_b)

    if not np.all((panel_a["theta"] < 0) & (panel_a["high"] < 0)):
        raise ValueError("面板(a)存在方向或区间与正式结果不符的记录")
    if not np.all((panel_b["theta"] < 0) & (panel_b["high"] < 0)):
        raise ValueError("面板(b)存在方向或区间与正式结果不符的记录")
    return panel_a, panel_b


def load_placebo():
    summary = read_csv(PLACEBO_TABLE)
    require_columns(
        summary,
        ["n_placebo", "theta_true", "null_mean", "null_sd", "null_p1", "null_p99", "p_two_sided"],
        PLACEBO_TABLE.name,
    )
    if len(summary) != 1:
        raise ValueError("安慰剂检验汇总表应且只应包含一行")
    if not NULL_ARRAY.exists():
        raise FileNotFoundError(f"找不到置换数组：{NULL_ARRAY}")

    draws = np.asarray(np.load(NULL_ARRAY), dtype=float)
    draws = draws[np.isfinite(draws)]
    row = summary.iloc[0]
    expected_n = int(row["n_placebo"])
    if len(draws) != expected_n or expected_n != 500:
        raise ValueError(f"置换数组应有500个有效值，实际为{len(draws)}")

    checks = {
        "null_mean": float(np.mean(draws)),
        "null_sd": float(np.std(draws, ddof=0)),
        "null_p1": float(np.quantile(draws, 0.01)),
        "null_p99": float(np.quantile(draws, 0.99)),
    }
    for column, actual in checks.items():
        if not np.isclose(float(row[column]), actual, atol=1e-12):
            raise ValueError(f"{column}与null_thetas.npy不一致")

    return {
        "draws": draws * 100.0,
        "theta_true": float(row["theta_true"]) * 100.0,
        "mean": float(row["null_mean"]) * 100.0,
        "p1": float(row["null_p1"]) * 100.0,
        "p99": float(row["null_p99"]) * 100.0,
        "p": float(row["p_two_sided"]),
    }


# ============================================================================
# 公共绘图组件
# ============================================================================

def style_spines(ax, left=False):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_color(C_AXIS)
    ax.spines["bottom"].set_linewidth(0.75)
    if left:
        ax.spines["left"].set_color(C_AXIS)
        ax.spines["left"].set_linewidth(0.75)


def add_shared_background(ax, p1, p99):
    ax.axvspan(p1, p99, color=C_NULL_LIGHT, alpha=0.18, linewidth=0, zorder=0)
    ax.axvline(p1, color=C_NULL_EDGE, linewidth=0.55,
               linestyle=(0, (2.0, 2.6)), alpha=0.55, zorder=1)
    ax.axvline(p99, color=C_NULL_EDGE, linewidth=0.55,
               linestyle=(0, (2.0, 2.6)), alpha=0.55, zorder=1)
    ax.axvline(0, color=C_ZERO, linewidth=0.75, linestyle=(0, (2.2, 2.2)), zorder=1)
    ax.set_xlim(C_X_MIN, C_X_MAX)
    ax.set_xticks(C_X_TICKS)


def configure_effect_axis(ax):
    ax.axvline(0, color=C_ZERO, linewidth=0.70,
               linestyle=(0, (2.2, 2.2)), zorder=1)
    ax.set_xlim(X_MIN, X_MAX)
    ax.set_xticks(X_TICKS)
    ax.set_ylim(0.48, 4.18)
    ax.set_yticks([])
    ax.tick_params(axis="x", direction="out", length=2.8, width=0.65,
                   labelsize=FS_TICK, colors=C_AXIS, pad=2.0)
    for label in ax.get_xticklabels():
        label.set_fontfamily(FONT_EN)
    ax.set_xlabel("效应（基点）", fontsize=FS_AXIS, fontfamily=FONT_CN, labelpad=3.0)
    style_spines(ax, left=False)


def ridge_window(values):
    """脊线的横向范围：按重抽样序列的分位取，两端留少量余量并夹在轴内。

    用分位而非极值，避免个别抽到极端发行人组合的重抽样把脊线拉得很长
    """
    lo, hi = np.quantile(values, [0.002, 0.998])
    span = hi - lo
    pad = span * 0.06 if span > 0 else 1.0
    return max(X_MIN, lo - pad), min(X_MAX, hi + pad)


def density_ridge(values, x_lo, x_hi):
    """由真实的发行人聚类重抽样序列求核密度脊线。

    与旧版 normal_ridge 的区别在入参：旧版吃点估计与标准误、算 exp(−(x−θ̂)²/2ŜE²)，
    本函数吃真实的 499 次重抽样序列。核密度能显出偏态与多峰，而正态曲线只能是
    对称的钟形——那正是改版要拿回来的信息。

    归一化到峰值而非面积，使各行脊高一致，读到的是分布的位置与宽度，不是它的
    概率密度绝对值
    """
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if values.size < MIN_RIDGE_SAMPLE:
        return None, None
    grid = np.linspace(x_lo, x_hi, RIDGE_POINTS)
    density = gaussian_kde(values, bw_method="scott")(grid)
    peak = float(density.max())
    if peak <= 0.0:
        return None, None
    return grid, density / peak * RIDGE_H


def draw_effect_panel(frame, output, left_margin, bootstrap):
    """点加区间加真实抽样分布脊线。

    颜色不再按面板区分，而是按行的角色取值：基准、真值参照、替代设定各取色阶上
    的一个位置。两个面板因而共用同一套颜色语义——酒红都是锚点，蓝色都是对照，
    颜色不必再兼「区分面板」一职，面板的区分交由行标签与图注承担
    """
    fig, ax = plt.subplots(figsize=FIG_AB, facecolor="white")
    y_values = np.array([3.58, 2.68, 1.78, 0.88])

    for (_, row), y in zip(frame.iterrows(), y_values):
        tone = C_ROLE[row["role"]]

        # 脊线：真实重抽样分布
        draws = bootstrap[row["boot_key"]]
        x_lo, x_hi = ridge_window(draws)
        grid, density = density_ridge(draws, x_lo, x_hi)
        if grid is not None:
            baseline = y + RIDGE_OFFSET
            ax.fill_between(grid, baseline, baseline + density,
                            facecolor=tone, alpha=RIDGE_ALPHA, linewidth=0,
                            zorder=2)
            ax.plot(grid, baseline + density, color=tone,
                    linewidth=0.70, alpha=0.95, zorder=3)

        # 点与区间。基准与真值参照用实心标记，替代设定用空心圆：颜色已承载
        # 角色，形状再补一层区分，灰度印刷时也不至于认错
        if row["role"] == "true":
            marker, face, size = "D", tone, 5.0
        elif row["role"] == "baseline":
            marker, face, size = "s", tone, 5.0
        else:
            marker, face, size = "o", "white", 4.2
        ax.errorbar(
            row["theta"], y,
            xerr=np.array([[row["theta"] - row["low"]],
                           [row["high"] - row["theta"]]]),
            fmt=marker, markersize=size,
            markerfacecolor=face, markeredgecolor=tone,
            markeredgewidth=1.0, ecolor=tone,
            elinewidth=1.05, capsize=2.0, capthick=0.85, zorder=5,
        )

        row_family = FONT_EN if str(row["display"]).isascii() else FONT_CN
        ax.text(-0.035, y, row["display"], transform=ax.get_yaxis_transform(),
                ha="right", va="center", fontsize=FS_ROW,
                fontfamily=row_family, color=C_TEXT, clip_on=False)

    configure_effect_axis(ax)
    fig.subplots_adjust(left=left_margin, right=0.982, bottom=0.23, top=0.97)
    fig.savefig(output, format="svg", facecolor="white")
    plt.close(fig)


# ============================================================================
# 随机置换点阵
# ============================================================================

def draw_placebo_panel(placebo):
    values = placebo["draws"]
    fig, ax = plt.subplots(figsize=FIG_C, facecolor="white")
    add_shared_background(ax, placebo["p1"], placebo["p99"])

    density_grid = np.linspace(values.min() - 0.9, values.max() + 0.9, 500)
    density = gaussian_kde(values, bw_method="scott")(density_grid)
    density = density / density.max() * 0.86
    visible = density >= density.max() * 0.006
    density_grid, density = density_grid[visible], density[visible]
    ax.fill_between(density_grid, 0.0, density, color=C_NULL,
                    alpha=0.48, linewidth=0, zorder=2)
    ax.plot(density_grid, density, color=C_NULL, linewidth=0.90, zorder=3)

    # 原始置换值作为半眼下方的细点带，固定随机种子仅控制纵向排布。
    rng = np.random.default_rng(5202)
    rain_y = rng.uniform(-0.25, -0.08, size=len(values))
    ax.scatter(values, rain_y, s=5.0, marker="o", facecolor=C_NULL,
               edgecolor="none", alpha=0.38, zorder=3)

    interval_y = -0.32
    ax.plot([placebo["p1"], placebo["p99"]], [interval_y, interval_y],
            color=C_NULL_EDGE, linewidth=2.0, solid_capstyle="round", zorder=4)
    ax.vlines([placebo["p1"], placebo["p99"]], interval_y - 0.045, interval_y + 0.045,
              color=C_NULL_EDGE, linewidth=0.80, zorder=4)
    ax.text((placebo["p1"] + placebo["p99"]) / 2.0, interval_y - 0.07,
            r"$P1$--$P99$", ha="center", va="top",
            fontsize=FS_ANNO, fontfamily=FONT_CN, color=C_TEXT)

    distance_y = -0.58
    distance = abs(placebo["theta_true"] - placebo["mean"])
    ax.hlines(distance_y, placebo["theta_true"], placebo["mean"],
              color=C_DIRECT, linewidth=0.75, alpha=0.88, zorder=4)
    ax.vlines([placebo["theta_true"], placebo["mean"]],
              distance_y - 0.045, distance_y + 0.045,
              color=C_DIRECT, linewidth=0.70, alpha=0.88, zorder=4)
    ax.text((placebo["theta_true"] + placebo["mean"]) / 2.0, distance_y + 0.07,
            f"偏离置换均值 {distance:.2f} 基点",
            ha="center", va="bottom", fontsize=FS_ANNO,
            fontfamily=FONT_CN, color=C_TEXT)

    ax.vlines(placebo["theta_true"], -0.075, 0.075,
              color=C_DIRECT, linewidth=1.15, zorder=6)
    ax.annotate(
        f"真实标签  {placebo['theta_true']:.2f}",
        xy=(placebo["theta_true"], 0.075), xytext=(8, 10),
        textcoords="offset points", ha="left", va="bottom",
        fontsize=FS_ANNO, fontfamily=FONT_CN, color=C_TEXT,
        arrowprops=dict(arrowstyle="-", color=C_DIRECT, linewidth=0.60),
        zorder=7,
    )
    ax.text(C_X_MIN + 1.0, 0.90, rf"经验 $p={placebo['p']:.3f}$",
            ha="left", va="center",
            fontsize=FS_ANNO, fontfamily=FONT_CN, color=C_TEXT)

    ax.axhline(0, color=C_GRID, linewidth=0.60, zorder=1)
    ax.set_ylim(-0.80, 1.08)
    ax.set_yticks([])
    ax.tick_params(axis="x", direction="out", length=2.8, width=0.65,
                   labelsize=FS_TICK, colors=C_AXIS, pad=2.0)
    for label in ax.get_xticklabels():
        label.set_fontfamily(FONT_EN)
    ax.set_xlabel("效应（基点）", fontsize=FS_AXIS, fontfamily=FONT_CN, labelpad=3.0)
    style_spines(ax, left=False)

    fig.subplots_adjust(left=0.070, right=0.985, bottom=0.24, top=0.96)
    fig.savefig(OUT_C, format="svg", facecolor="white")
    plt.close(fig)


# ============================================================================
# 主程序
# ============================================================================

def main():
    panel_a, panel_b = load_effect_panels()
    placebo = load_placebo()
    bootstrap = read_bootstrap()

    lasso = float(panel_a.loc[panel_a["role"] == "true", "theta"].iloc[0])
    if not np.isclose(lasso, placebo["theta_true"], atol=1e-10):
        raise ValueError("面板(a)的Lasso估计与置换检验真实标签估计不一致")

    # 脊线来源与解析区间的对照。两者本不同源，标准差相差较远说明正态近似不可靠
    print(f"[重抽样] {len(list(bootstrap.values())[0])} 次，"
          f"键：{'、'.join(bootstrap.keys())}")
    print()
    print(f"{'行':<14}{'解析区间':>20}{'重抽样 2.5%~97.5%':>22}{'标准差比':>10}")
    print("-" * 68)
    for frame in (panel_a, panel_b):
        for _, row in frame.iterrows():
            draws = bootstrap[row["boot_key"]]
            lo, hi = np.quantile(draws, [0.025, 0.975])
            ratio = draws.std(ddof=1) / row["se"] if row["se"] else np.nan
            analytic = f"[{row['low']:.1f}, {row['high']:.1f}]"
            empirical = f"[{lo:.1f}, {hi:.1f}]"
            print(f"{row['display']:<14}{analytic:>20}{empirical:>22}{ratio:>10.3f}")

    # 行标签所需的物理宽度不随面板增宽而变，故左边距按比例定，使宽度全数落在
    # 绘图区上。数值取 70 x 44 毫米版本上的 1.82、1.93 厘米换算而来
    draw_effect_panel(panel_a, OUT_A, left_margin=0.256, bootstrap=bootstrap)
    draw_effect_panel(panel_b, OUT_B, left_margin=0.268, bootstrap=bootstrap)
    draw_placebo_panel(placebo)

    print()
    print(f"[OK] {OUT_A.name}  7.20 x 4.80 cm")
    print(f"[OK] {OUT_B.name}  7.20 x 4.80 cm")
    print(f"[OK] {OUT_C.name}  14.64 x 4.80 cm")
    print(f"[口径] 置换次数={len(placebo['draws'])}，真实标签={placebo['theta_true']:.2f}基点，"
          f"P1--P99=[{placebo['p1']:.2f}, {placebo['p99']:.2f}]，经验p={placebo['p']:.3f}")
    print("[改动] 脊线改由真实重抽样分布求核密度；字号 8/7/8/6.5")
    print(f"[配色] 承袭图5-3 色阶，按行角色取色："
          f"基准 {ROLE_LEVELS['baseline']:.2f} 处 {C_ROLE['baseline']}，"
          f"真值参照 {ROLE_LEVELS['true']:.2f} 处 {C_ROLE['true']}，"
          f"替代设定 {ROLE_LEVELS['other']:.2f} 处 {C_ROLE['other']}")
    print("[未改] 三面板结构、行序、面板划分、误差棒的解析区间口径")


if __name__ == "__main__":
    main()
