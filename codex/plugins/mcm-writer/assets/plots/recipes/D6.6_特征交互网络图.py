# -*- coding: utf-8 -*-
"""
D6.12 特征交互网络图

以环形布局展示特征之间的交互结构。节点大小编码特征重要性，
边宽编码交互强度。用于快速识别关键特征与其强交互组合。

运行方式：直接执行本脚本，无需任何外部数据文件。
输出：同目录 output/ 下的 SVG 文件与 PNG 预览文件。
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# ============================================================================
# 参数区
# ============================================================================

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
OUT_NAME = "D6.6_特征交互网络图.svg"
PREVIEW_NAME = "D6.6_特征交互网络图.png"

SEED = 42
N_FEATURES = 9
EDGE_THRESHOLD = 0.35     # 交互强度低于该值的边不绘制，保持图面清晰

FEATURE_NAMES = ["变量%02d" % (i + 1) for i in range(N_FEATURES)]

FIG_WIDTH = 5.60
FIG_HEIGHT = 5.35

# ============================================================================
# 样式常量区
# ============================================================================

FONT_CN = "Microsoft YaHei"
FONT_EN = "Arial"

FS_AXIS = 8.0
FS_TICK = 7.0
FS_ANNO = 7.0

C_NODE = "#2c7fb8"
C_NODE_ALT = "#d95f02"
C_EDGE_BASE = "#9e9e9e"
C_EDGE_HI = "#b2182b"

SIZE_MIN = 80.0
SIZE_MAX = 900.0
LW_MIN = 0.6
LW_MAX = 4.0
RADIUS = 1.0
LW_AXIS = 0.8

plt.rcParams["font.sans-serif"] = [FONT_CN, FONT_EN]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"


# ============================================================================
# 绘图函数区
# ============================================================================

def make_data(seed=SEED, n_features=N_FEATURES):
    """生成模拟的特征重要性与交互强度矩阵。

    重要性按节点序号递减，交互强度落在零至一之间，
    并按指数衰减使相邻节点之间的交互更强。
    """
    rng = np.random.default_rng(seed)

    importance = np.linspace(1.0, 0.18, n_features)
    importance = importance * rng.normal(1.0, 0.06, n_features)
    importance = np.clip(importance, 0.05, None)

    strength = np.zeros((n_features, n_features))
    for i in range(n_features):
        for j in range(i + 1, n_features):
            gap = abs(i - j)
            decay = np.exp(-0.45 * min(gap, n_features - gap))
            value = float(np.clip(rng.uniform(0.20, 1.0) * (0.30 + decay), 0.0, 1.0))
            strength[i, j] = value
            strength[j, i] = value

    return importance, strength


def ring_positions(n, radius=RADIUS):
    """按环形均匀排布节点坐标，起点置于正上方。"""
    angles = np.pi / 2.0 + np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    return np.column_stack([radius * np.cos(angles), radius * np.sin(angles)]), angles


def plot_interaction_network(importance, strength, names):
    """绘制特征交互网络图。"""
    n = len(names)
    pos, angles = ring_positions(n)

    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT), facecolor="white")

    imp_min, imp_max = float(importance.min()), float(importance.max())
    str_min, str_max = float(strength[strength > 0].min()), float(strength.max())

    def size_of(v):
        if imp_max - imp_min < 1e-12:
            return 0.5 * (SIZE_MIN + SIZE_MAX)
        t = (v - imp_min) / (imp_max - imp_min)
        return SIZE_MIN + t * (SIZE_MAX - SIZE_MIN)

    def width_of(v):
        if str_max - str_min < 1e-12:
            return LW_MIN
        t = (v - str_min) / (str_max - str_min)
        return LW_MIN + t * (LW_MAX - LW_MIN)

    # --- 先画边（置于节点下层） ---
    for i in range(n):
        for j in range(i + 1, n):
            w = strength[i, j]
            if w < EDGE_THRESHOLD:
                continue
            t = (w - str_min) / (str_max - str_min + 1e-12)
            color = C_EDGE_BASE if t < 0.55 else C_EDGE_HI
            ax.plot([pos[i, 0], pos[j, 0]], [pos[i, 1], pos[j, 1]],
                    color=color, linewidth=width_of(w),
                    alpha=0.30 + 0.45 * t, solid_capstyle="round", zorder=1)

    # --- 再画节点 ---
    sizes = np.array([size_of(v) for v in importance])
    colors = [C_NODE if i % 2 == 0 else C_NODE_ALT for i in range(n)]
    ax.scatter(pos[:, 0], pos[:, 1], s=sizes, c=colors,
               edgecolors="white", linewidths=1.0, zorder=3)

    # --- 节点标签，沿半径方向外推 ---
    for i in range(n):
        dx, dy = np.cos(angles[i]), np.sin(angles[i])
        r = RADIUS + 0.30
        ha = "center"
        if dx > 0.35:
            ha = "left"
        elif dx < -0.35:
            ha = "right"
        va = "center"
        if dy > 0.55:
            va = "bottom"
        elif dy < -0.55:
            va = "top"
        ax.text(dx * r, dy * r, names[i], ha=ha, va=va,
                fontsize=FS_TICK, zorder=4)

    lim = RADIUS + 0.72
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim - 0.92, lim + 0.12)
    ax.set_aspect("equal")
    ax.axis("off")

    # --- 双层图例：节点大小、线宽（用缩放后的代表符号，避免图例符号过大） ---
    size_handles = [
        Line2D([], [], marker="o", linestyle="none", color=C_NODE,
               markersize=ms, label=lab)
        for ms, lab in [(5.5, "低"), (11.0, "高")]
    ]
    width_handles = [
        Line2D([], [], color="#9e9e9e", linewidth=1.0, label="弱"),
        Line2D([], [], color="#9e9e9e", linewidth=3.4, label="强"),
    ]

    leg_size = ax.legend(handles=size_handles, title="节点大小：重要性",
                         loc="lower left", bbox_to_anchor=(0.00, -0.02),
                         fontsize=FS_ANNO, title_fontsize=FS_ANNO,
                         frameon=False, labelspacing=0.55, handletextpad=0.9,
                         borderpad=0.0, columnspacing=1.2)
    leg_size._legend_box.align = "left"
    ax.add_artist(leg_size)

    leg_width = ax.legend(handles=width_handles, title="线宽：交互强度",
                          loc="lower right", bbox_to_anchor=(1.00, -0.02),
                          fontsize=FS_ANNO, title_fontsize=FS_ANNO,
                          frameon=False, labelspacing=0.55, handletextpad=0.9,
                          borderpad=0.0, columnspacing=1.2)
    leg_width._legend_box.align = "left"
    ax.add_artist(leg_width)

    return fig


# ============================================================================
# 主程序区
# ============================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    importance, strength = make_data()
    fig = plot_interaction_network(importance, strength, FEATURE_NAMES)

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
