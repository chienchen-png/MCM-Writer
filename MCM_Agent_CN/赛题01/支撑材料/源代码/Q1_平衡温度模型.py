import os
import csv
import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from 绘图工具_mcmplot import fig_style, SCHEME_A, SCHEME_C
fig_style()

K0 = 33.192        
c = 4718.0        
M = 1500.0        
Tin, Ta, T0 = 50.0, 10.0, 30.0   
alpha = K0 / c    


def T_inf_q(q):
    return (Tin * q + Ta * alpha) / (q + alpha)


def tau_q(q):
    return M * c / (q * c + K0)


def T_tq(t, q):
    Ti = T_inf_q(q)
    return Ti + (T0 - Ti) * np.exp(-np.asarray(t) / tau_q(q))


def main():
    q_list = [0.1, 0.2, 0.5, 1.0, 2.0, 3.0]
    out = os.getcwd()

    print("表4-3  q(kg/s) | T∞(℃) | τ(s)")
    rows = []
    for q in q_list:
        Ti, tau = T_inf_q(q), tau_q(q)
        rows.append([q, Ti, tau])
        print(f"      {q:>5.1f}  | {Ti:6.2f} | {tau:8.1f}")

    Ti05 = T_inf_q(0.5)
    print(f"[校验] q=0.5 -> T∞ = {Ti05:.4f} ℃（论文表4-3：49.44）")
    with open(os.path.join(out, "Q1_table_Tinf_tau.csv"), "w",
              encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["q(kg/s)", "T_inf(C)", "tau(s)"])
        w.writerows([[f"{r[0]:.2f}", f"{r[1]:.4f}", f"{r[2]:.2f}"] for r in rows])


    tt = np.linspace(0, 6000, 121)
    with open(os.path.join(out, "Q1_temperature_time_data.csv"), "w",
              encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t(s)"] + [f"q{q:g}" for q in q_list])
        for t in tt:
            w.writerow([f"{t:.0f}"] + [f"{T_tq(t, q):.4f}" for q in q_list])
    qq = np.arange(0.0, 3.0001, 0.05)
    with open(os.path.join(out, "Q1_Tinf_vs_q_data.csv"), "w",
              encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["q(kg/s)", "T_inf(C)"])
        for q in qq:
            w.writerow([f"{q:.2f}", f"{T_inf_q(q):.4f}"])

    col_q = [plt.cm.viridis(v) for v in (0.08, 0.30, 0.52, 0.70, 0.85, 1.0)]
    fig, ax = plt.subplots(figsize=(7.4, 4.8))
    t2 = np.linspace(0, 6000, 500)
    for q, col, lw in zip(q_list, col_q, [1.6, 1.6, 3.2, 1.6, 1.6, 1.6]):
        ax.plot(t2, T_tq(t2, q), color=col, lw=lw, label=f"q={q:g} kg/s")
    ax.axhline(45.0, color="#808080", lw=1.2, ls="--")
    ax.text(40, 45.4, "45℃", color="#808080", fontsize=9)
    ax.set_xlabel("时间/s"); ax.set_ylabel("温度/℃")
    ax.set_xlim(0, 6000); ax.set_ylim(20, 55)
    ax.legend(ncol=2, loc="lower right", fontsize=8.5)
    ax.grid(True, ls=":", lw=0.5, alpha=0.4)
    plt.tight_layout(pad=1.0)
    plt.savefig(os.path.join(out, "图4-1_不同注水速率升温曲线.png"), dpi=300)
    plt.close()

    BLUE, ORANGE = SCHEME_A["blue"], SCHEME_A["orange"]
    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    ax.plot(qq, [T_inf_q(q) for q in qq], color=BLUE, lw=1.8)
    ax.plot(0.5, T_inf_q(0.5), "o", ms=6, color=ORANGE, zorder=5)
    ax.annotate("(0.5, 49.44)", xy=(0.5, T_inf_q(0.5)), xytext=(0.85, 47.6),
                fontsize=9, color=ORANGE,
                arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.0))
    ax.axhline(50.0, color="#808080", lw=1.2, ls="--")
    ax.text(2.97, 50.25, "50℃", color="#808080", ha="right", fontsize=9)
    ax.set_xlabel("注水速率/(kg/s)"); ax.set_ylabel("平衡温度/℃")
    ax.set_xlim(0, 3); ax.set_ylim(8, 52)
    ax.grid(True, ls=":", lw=0.5, alpha=0.4)
    plt.tight_layout(pad=1.0)
    plt.savefig(os.path.join(out, "图4-2_平衡温度与注水速率关系.png"), dpi=300)
    plt.close()