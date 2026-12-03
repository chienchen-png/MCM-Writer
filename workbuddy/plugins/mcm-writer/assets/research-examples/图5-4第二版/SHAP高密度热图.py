# -*- coding: utf-8 -*-
"""绘制图5-4第二版：因果森林 SHAP 高密度热图。

图中三部分使用同一批 600 只抽样债券和同一列顺序：上方为个体效应预测，
中部为逐债券、逐特征的 SHAP 贡献，右侧为各特征的平均绝对 SHAP 值。
样本列依据 SHAP 贡献向量进行层次聚类，以呈现异质性归因结构。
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
from scipy.cluster.hierarchy import leaves_list, linkage


SCRIPT_DIR = Path(__file__).resolve().parent


def find_project_root(start):
    for candidate in (start, *start.parents):
        if (candidate / "2_数据分析").is_dir():
            return candidate
    raise FileNotFoundError(f"自 {start} 上溯未找到包含2_数据分析的选题根目录")


PROJECT_ROOT = find_project_root(SCRIPT_DIR)
TABLE_DIR = PROJECT_ROOT / "2_数据分析" / "分析结果" / "tables"
TOOLS_DIR = PROJECT_ROOT / "2_数据分析" / "tools"
sys.path.insert(0, str(TOOLS_DIR))

OUT_FILE = SCRIPT_DIR / "a_SHAP高密度热图.svg"
CACHE_FILE = SCRIPT_DIR / "SHAP高密度热图数据.npz"
IMPORTANCE_FILE = TABLE_DIR / "表16_因果森林SHAP重要性.csv"

RANDOM_STATE = 42
SHAP_SAMPLE = 600
SHAP_BACKGROUND = 40

HET_FEATS = [
    "C1_LnAmount", "C2_Maturity", "C3_BondRating", "C5_Callable",
    "C8_ListedMarket", "R3_HighCarbon", "R4_Early", "C9_IssueYear",
    "C3_BondRating_Missing",
]

MM = 1.0 / 25.4
FIG_W_MM = 132.0
FIG_H_MM = 88.0

FONT_CN = "SimSun"
FONT_EN = "Times New Roman"
FS_AXIS = 8.0
FS_TICK = 7.0
FS_ROW = 8.0
FS_ANNO = 6.5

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

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.linewidth"] = 0.7


def read_feature_order():
    """读取既有重要性表，仅用于确定与正文一致的特征行顺序。"""
    frame = pd.read_csv(IMPORTANCE_FILE)
    frame = frame.sort_values("importance", ascending=False).reset_index(drop=True)
    features = frame["feature"].tolist()
    if set(features) != set(HET_FEATS):
        raise ValueError("重要性表与因果森林特征集合不一致")
    return features


def compute_data(features):
    """重建正文口径的因果森林，并计算逐债券 SHAP 矩阵。"""
    import shap
    from econml.dml import CausalForestDML
    from sklearn.model_selection import KFold

    from load_data import load_base
    from dml_tools import get_base_learner

    data = load_base()
    treatment = data["D1"].astype(float)
    outcome_raw = data["Y1_Spread"].astype(float)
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
    background_idx = rng.choice(
        len(heterogeneity), size=SHAP_BACKGROUND, replace=False
    )
    sample = heterogeneity.iloc[sample_idx].copy()
    background = heterogeneity.iloc[background_idx].copy()

    def effect_function(values):
        return np.asarray(forest.effect(np.asarray(values)), dtype=float)

    masker = shap.maskers.Independent(
        background.to_numpy(), max_samples=SHAP_BACKGROUND
    )
    explainer = shap.Explainer(
        effect_function,
        masker,
        algorithm="permutation",
        feature_names=HET_FEATS,
    )
    explanation = explainer(
        sample.to_numpy(),
        max_evals=2 * len(HET_FEATS) + 1,
        batch_size=64,
    )
    shap_values = np.squeeze(np.asarray(explanation.values, dtype=float))
    if shap_values.shape != (sample_n, len(HET_FEATS)):
        raise ValueError(f"SHAP 矩阵维度异常：{shap_values.shape}")

    order = [HET_FEATS.index(feature) for feature in features]
    # 原始利差以百分点计，图中统一换算为基点。
    shap_values = shap_values[:, order] * 100.0
    effects = effect_function(sample.to_numpy()) * 100.0
    feature_values = sample.to_numpy()[:, order]
    return shap_values, effects, feature_values


def load_data():
    features = read_feature_order()
    base_file = PROJECT_ROOT / "2_数据分析" / "清洗后数据" / "最终数据" / "分析底表.dta"
    fingerprint = hashlib.sha256(
        base_file.read_bytes() + IMPORTANCE_FILE.read_bytes()
        + "|".join(HET_FEATS).encode("utf-8")
    ).hexdigest()
    if CACHE_FILE.exists():
        cached = np.load(CACHE_FILE, allow_pickle=False)
        cached_fingerprint = str(cached["fingerprint"]) if "fingerprint" in cached else ""
        if list(cached["features"]) == features and cached_fingerprint == fingerprint:
            print(f"[缓存] 命中 {CACHE_FILE.name}")
            return cached["shap"], cached["effects"], features
        print("[缓存] 数据或特征口径已变，重新计算")

    print("[计算] 重建因果森林并计算 600 只债券的 Permutation SHAP")
    shap_values, effects, feature_values = compute_data(features)
    np.savez_compressed(
        CACHE_FILE,
        shap=shap_values,
        effects=effects,
        values=feature_values,
        features=np.array(features, dtype="U32"),
        fingerprint=np.array(fingerprint),
    )
    print(f"[缓存] 已写入 {CACHE_FILE.name}")
    return shap_values, effects, features


def cluster_samples(shap_values):
    """按逐债券 SHAP 结构排序，保留真实观测而不插值。"""
    tree = linkage(shap_values, method="ward", optimal_ordering=True)
    return leaves_list(tree)


def style_numeric_ticks(labels):
    for label in labels:
        label.set_fontfamily(FONT_EN)


def draw(shap_values, effects, features):
    order = cluster_samples(shap_values)
    matrix = shap_values[order].T
    ordered_effects = effects[order]
    mean_abs = np.abs(shap_values).mean(axis=0)

    color_limit = max(float(np.quantile(np.abs(shap_values), 0.992)), 1.0)
    norm = Normalize(vmin=-color_limit, vmax=color_limit)

    fig = plt.figure(
        figsize=(FIG_W_MM * MM, FIG_H_MM * MM),
        facecolor="white",
    )
    grid = fig.add_gridspec(
        nrows=2,
        ncols=2,
        width_ratios=(1.0, 0.18),
        height_ratios=(0.24, 0.76),
        left=0.105,
        right=0.970,
        bottom=0.145,
        top=0.965,
        wspace=0.075,
        hspace=0.08,
    )
    ax_effect = fig.add_subplot(grid[0, 0])
    ax_heat = fig.add_subplot(grid[1, 0])
    ax_bar = fig.add_subplot(grid[1, 1], sharey=ax_heat)

    x = np.arange(len(ordered_effects))
    effect_mean = float(np.mean(ordered_effects))
    ax_effect.fill_between(
        x,
        ordered_effects,
        effect_mean,
        where=ordered_effects >= effect_mean,
        color=C_WINE,
        alpha=0.13,
        linewidth=0.0,
        interpolate=True,
    )
    ax_effect.fill_between(
        x,
        ordered_effects,
        effect_mean,
        where=ordered_effects < effect_mean,
        color=C_BLUE,
        alpha=0.15,
        linewidth=0.0,
        interpolate=True,
    )
    ax_effect.plot(x, ordered_effects, color=C_GRAPHITE, linewidth=0.58)
    ax_effect.axhline(
        effect_mean,
        color=C_ZERO,
        linewidth=0.7,
        linestyle=(0, (2.2, 2.2)),
    )
    ax_effect.set_xlim(-0.5, len(x) - 0.5)
    lo, hi = np.quantile(ordered_effects, [0.005, 0.995])
    pad = max((hi - lo) * 0.12, 1.0)
    ax_effect.set_ylim(lo - pad, hi + pad)
    ax_effect.set_ylabel(
        "个体效应（基点）",
        fontsize=FS_AXIS,
        fontfamily=FONT_CN,
        color=C_GRAPHITE,
        labelpad=3.0,
    )
    ax_effect.tick_params(
        axis="y", labelsize=FS_TICK, length=2.5, width=0.6,
        colors=C_GRAPHITE, pad=2.0,
    )
    ax_effect.tick_params(axis="x", bottom=False, labelbottom=False)
    style_numeric_ticks(ax_effect.get_yticklabels())
    ax_effect.spines["top"].set_visible(False)
    ax_effect.spines["right"].set_visible(False)
    ax_effect.spines["bottom"].set_visible(False)
    ax_effect.spines["left"].set_color(C_GRAPHITE)
    ax_effect.spines["left"].set_linewidth(0.7)
    ax_effect.annotate(
        "均值",
        xy=(0.995, effect_mean),
        xycoords=ax_effect.get_yaxis_transform(),
        xytext=(0.0, -3.0),
        textcoords="offset points",
        ha="right",
        va="top",
        fontsize=FS_TICK,
        fontfamily=FONT_CN,
        color=C_GRAPHITE,
    )

    ax_heat.imshow(
        matrix,
        cmap=CMAP,
        norm=norm,
        aspect="auto",
        interpolation="nearest",
        origin="upper",
        rasterized=False,
    )
    row_codes = [feature.split("_", 1)[0] for feature in features]
    ax_heat.set_yticks(np.arange(len(features)))
    ax_heat.set_yticklabels(
        row_codes,
        fontsize=FS_ROW,
        fontfamily=FONT_EN,
        color=C_GRAPHITE,
    )
    tick_positions = np.linspace(0, len(x) - 1, 5)
    ax_heat.set_xticks(tick_positions)
    ax_heat.set_xticklabels(
        [f"{int(round(value + 1))}" for value in tick_positions],
        fontsize=FS_TICK,
        fontfamily=FONT_EN,
        color=C_GRAPHITE,
    )
    ax_heat.set_xlabel(
        "债券样本（按 SHAP 贡献结构排序）",
        fontsize=FS_AXIS,
        fontfamily=FONT_CN,
        color=C_GRAPHITE,
        labelpad=3.0,
    )
    ax_heat.tick_params(axis="y", length=0.0, pad=4.0)
    ax_heat.tick_params(axis="x", length=2.5, width=0.6, pad=2.0)
    for side in ("top", "right"):
        ax_heat.spines[side].set_visible(False)
    ax_heat.spines["left"].set_color(C_GRAPHITE)
    ax_heat.spines["bottom"].set_color(C_GRAPHITE)
    ax_heat.spines["left"].set_linewidth(0.7)
    ax_heat.spines["bottom"].set_linewidth(0.7)

    bar_colors = CMAP(np.linspace(0.62, 1.0, len(features)))[::-1]
    ax_bar.barh(
        np.arange(len(features)),
        mean_abs,
        height=0.58,
        color=bar_colors,
        edgecolor="none",
    )
    ax_bar.set_ylim(len(features) - 0.5, -0.5)
    ax_bar.set_xlabel(
        "平均绝对 SHAP 值",
        fontsize=FS_AXIS,
        fontfamily=FONT_CN,
        color=C_GRAPHITE,
        labelpad=3.0,
    )
    ax_bar.tick_params(
        axis="x", labelsize=FS_TICK, length=2.5, width=0.6,
        colors=C_GRAPHITE, pad=2.0,
    )
    ax_bar.tick_params(axis="y", left=False, labelleft=False)
    style_numeric_ticks(ax_bar.get_xticklabels())
    for side in ("top", "right", "left"):
        ax_bar.spines[side].set_visible(False)
    ax_bar.spines["bottom"].set_color(C_GRAPHITE)
    ax_bar.spines["bottom"].set_linewidth(0.7)
    ax_bar.set_xlim(0.0, float(mean_abs.max()) * 1.08)

    # 色标竖向嵌入重要性条形图右下方。该处对应 R3、C5 两行，条形接近零，
    # 能容纳缩小后的色标而不遮挡主要数据，同时省去原先单独占宽的第三列。
    ax_cbar = ax_bar.inset_axes([0.80, 0.035, 0.085, 0.31])
    colorbar = fig.colorbar(
        ScalarMappable(norm=norm, cmap=CMAP),
        cax=ax_cbar,
        orientation="vertical",
    )
    colorbar.set_ticks([-color_limit, 0.0, color_limit])
    colorbar.ax.tick_params(
        labelsize=5.5, length=1.5, width=0.45,
        colors=C_GRAPHITE, pad=1.0,
    )
    colorbar.ax.yaxis.set_ticks_position("left")
    colorbar.ax.yaxis.set_label_position("left")
    style_numeric_ticks(colorbar.ax.get_yticklabels())
    colorbar.set_label(
        "SHAP 值（基点）",
        fontsize=5.8,
        fontfamily=FONT_CN,
        color=C_GRAPHITE,
        labelpad=2.0,
    )
    colorbar.outline.set_linewidth(0.55)

    # 右上角不放标题或图例，使顶部轨迹与主体矩阵保持同一视觉宽度。
    # SVG 中的文字与线条保持矢量；dpi 控制 imshow 热图的内嵌栅格分辨率。
    # 600 列在默认 100 dpi 下不足一像素一列，600 dpi 可保留逐样本色块细节。
    fig.savefig(OUT_FILE, format="svg", facecolor="white", dpi=600)
    plt.close(fig)
    return order, mean_abs, color_limit


def main():
    shap_values, effects, features = load_data()
    order, mean_abs, color_limit = draw(shap_values, effects, features)
    print(f"[OK] {OUT_FILE.name}")
    print(f"[矩阵] {shap_values.shape[1]} 个特征 x {shap_values.shape[0]} 只债券")
    print(f"[排序] Ward 层次聚类，首末样本序号 {order[0] + 1}/{order[-1] + 1}")
    print(f"[色阶] 对称范围 ±{color_limit:.2f} 基点")
    for code, value in zip([f.split('_', 1)[0] for f in features], mean_abs):
        print(f"       {code:<3} 平均绝对 SHAP {value:>7.2f} 基点")


if __name__ == "__main__":
    main()
