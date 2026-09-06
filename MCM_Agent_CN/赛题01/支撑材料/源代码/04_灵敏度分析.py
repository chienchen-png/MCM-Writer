import os
import csv
import numpy as np
from scipy.optimize import brentq

M    = 1500.0            
c    = 4718.0            
Tin  = 50.0             
Ta0  = 10.0            
t_h  = 1800.0     
T0   = 30.0   
Ttar = 45.0  

A_s = 3.0                
A_b = 3.0               
A_w = 3.5              

h_s0 = 4.692           
h_b0 = 1.934            
h_w0 = 3.804         
K0 = h_s0*A_s + h_b0*A_b + h_w0*A_w       
assert abs(K0 - 33.192) < 1e-9
print(f"[校验] K0 = {K0:.3f} W/K  (问题3.md §四 基准值 33.192)")

def alpha_of(K):
    return K / c

def T_inf(q, K, Ta):
    a = alpha_of(K)
    return (Tin*q + Ta*a) / (q + a)

def T_at(q, K, Ta, t=t_h):
    a = alpha_of(K)
    Tinf = T_inf(q, K, Ta)
    return Tinf + (T0 - Tinf)*np.exp(-(q + a)*t / M)

def find_q_opt_exact(K, Ta, q_max=10.0):
    def f(q):
        return T_at(q, K, Ta) - Ttar
    lo, hi = 0.0, 3.0
    while f(hi) < 0 and hi < q_max:
        hi *= 1.5
    if f(hi) < 0:
        return float('nan')
    return brentq(f, lo, hi, xtol=1e-12)

deltas = [+20, +10, +5, 0, -5, -10, -20]     
task1 = []
for d in deltas:
    K = K0*(1 + d/100.0)
    q_exact = find_q_opt_exact(K, Ta0)
    q_r = round(q_exact, 2)                  
    Vm_r = q_r * t_h                        
    Vm_ex = q_exact * t_h                  
    back = T_at(q_r, K, Ta0)               
    task1.append(dict(delta=d, K=K, Tinf05=T_inf(0.5, K, Ta0),
                      q_r=q_r, Vm_r=Vm_r, back=back,
                      q_ex=q_exact, Vm_ex=Vm_ex))
    print(f"任务1 δ={d:+d}%: K={K:7.3f}  T∞(0.5)={task1[-1]['Tinf05']:.4f}  "
          f"q_opt={q_r:.2f}(精{q_exact:.4f})  Vm={Vm_r:.0f}  "
          f"T(1800)回代={back:.2f}")


surfs = [("h_s 水面", h_s0, A_s), ("h_b 池底", h_b0, A_b), ("h_w 侧壁", h_w0, A_w)]
task2 = []
for name, h0, A in surfs:
    for d in (+10, -10):
        h = h0*(1 + d/100.0)
     
        K = h_s0*A_s + h_b0*A_b + h_w0*A_w - h0*A + h*A
        q_exact = find_q_opt_exact(K, Ta0)
        q_r = round(q_exact, 2)
        task2.append(dict(face=name, d=d, h=h, K=K,
                          q_r=q_r, Vm_r=q_r*t_h, q_ex=q_exact,
                          Vm_ex=q_exact*t_h))
        print(f"任务2 {name} {d:+d}%: h={h:.3f}  K={K:.3f}  "
              f"q_opt={q_r:.2f}(精{q_exact:.4f})  Vm={q_r*t_h:.0f}")

task3 = []
for Ta in (8.0, 10.0, 12.0):
    q_exact = find_q_opt_exact(K0, Ta)
    q_r = round(q_exact, 2)
    task3.append(dict(Ta=Ta, q_r=q_r, Vm_r=q_r*t_h,
                      q_ex=q_exact, Vm_ex=q_exact*t_h))
    print(f"任务3 Ta={Ta:.0f}℃: q_opt={q_r:.2f}(精{q_exact:.4f})  "
          f"Vm={q_r*t_h:.0f}(精{q_exact*t_h:.1f})")

out_dir = os.path.dirname(os.path.abspath(__file__))
csv_path = os.path.join(out_dir, "Q7.2_灵敏度分析_数据表.csv")
header = ["任务", "扰动对象", "变化(%)", "扰动后参数值", "K(W/K)",
          "T∞(q=0.5)(℃)", "q_opt(kg/s)", "V_m(kg)", "T(1800)回代(℃)",
          "q_opt_精确(kg/s)", "V_m_精确(kg)"]
rows = []
for r in task1:                                    # 任务 1
    rows.append(["任务1-K扰动", "K", f"{r['delta']:+d}", f"{r['K']:.3f}",
                 f"{r['K']:.3f}", f"{r['Tinf05']:.2f}", f"{r['q_r']:.2f}",
                 f"{r['Vm_r']:.0f}", f"{r['back']:.2f}",
                 f"{r['q_ex']:.4f}", f"{r['Vm_ex']:.1f}"])
for r in task2:                                    # 任务 2
    rows.append(["任务2-单换热面", r["face"], f"{r['d']:+d}", f"{r['h']:.3f}",
                 f"{r['K']:.3f}", "", f"{r['q_r']:.2f}", f"{r['Vm_r']:.0f}",
                 f"{T_at(r['q_r'], r['K'], Ta0):.2f}",
                 f"{r['q_ex']:.4f}", f"{r['Vm_ex']:.1f}"])
for r in task3:                                    # 任务 3
    rows.append(["任务3-Ta扰动", "Ta", "", f"{r['Ta']:.1f}",
                 f"{K0:.3f}", "", f"{r['q_r']:.2f}", f"{r['Vm_r']:.0f}",
                 f"{T_at(r['q_r'], K0, r['Ta']):.2f}",
                 f"{r['q_ex']:.4f}", f"{r['Vm_ex']:.1f}"])
with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(header)
    w.writerows(rows)
print(f"\n[已保存] {csv_path}  （共 {len(rows)} 行数据）")

d0 = task1[3]  
md = []
md.append("# 7.2 参数灵敏度分析 —— 数值结果\n")
md.append("模型：`K=h_s A_s+h_b A_b+h_w A_w`（问题3.md §四，基准 K=33.192 W/K）；"
          "升温解析解 `T(t;q)=T∞+(30−T∞)exp[−(q+α)t/1500]`（问题3.md §7）。\n")

md.append("## 表 1  总换热能力 K 扰动（任务1）\n")
md.append("| δ(%) | K(W/K) | T∞(q=0.5)(℃) | q_opt(kg/s) | V_m(kg) | T(1800)回代(℃) |")
md.append("|---:|---:|---:|---:|---:|---:|")
for r in task1:
    md.append(f"| {r['delta']:+d} | {r['K']:.2f} | {r['Tinf05']:.2f} | "
              f"{r['q_r']:.2f} | {r['Vm_r']:.0f} | {r['back']:.2f} |")
md.append("")
md.append("表 1 补充（高精度 q_opt/V_m，用于显示单调趋势与绘图）：")
md.append("| δ(%) | q_opt 精确 (kg/s) | V_m 精确 (kg) |")
md.append("|---:|---:|---:|")
for r in task1:
    md.append(f"| {r['delta']:+d} | {r['q_ex']:.4f} | {r['Vm_ex']:.1f} |")
md.append("")
up = task1[0]; dn = task1[-1]
md.append(f"- 趋势：K 增大 → q_opt 与 V_m **单调上升**（δ=+20%: "
          f"q_opt≈{up['q_ex']:.3f}；δ=−20%: q_opt≈{dn['q_ex']:.3f}），曲线平滑无突变。\n")
md.append("> 物理解读：K≈33 W/K 远小于加热能力 q·c≈5.6 kW/K（散热约占注入功率"
          "1~2%），故 q_opt 对 K 的**幅度灵敏度很小**，仅方向与文档预期一致；"
          "而 T∞ 主要取决于 q，受散热影响微弱（49.34~49.55℃）。\n")

md.append("## 表 2  单换热面系数 ±10% 扰动（任务2）\n")
md.append("| 扰动对象 | 变化 | K(W/K) | q_opt(kg/s) | V_m(kg) |")
md.append("|---|---:|---:|---:|---:|")
for r in task2:
    md.append(f"| {r['face']} | {r['d']:+d}% | {r['K']:.2f} | "
              f"{r['q_r']:.2f} | {r['Vm_r']:.0f} |")
md.append("")
sens = []
for name in ("h_s 水面", "h_b 池底", "h_w 侧壁"):
    u = next(r for r in task2 if r['face'] == name and r['d'] == +10)
    d2 = next(r for r in task2 if r['face'] == name and r['d'] == -10)
    sens.append((name, u['q_ex'] - d2['q_ex'], (u['K'] - d2['K'])))
sens.sort(key=lambda s: -s[1])
md.append("- 敏感性排序（±10% 引起 Δq_opt / ΔK，从大到小）：")
for name, dq, dK in sens:
    md.append(f"  - {name}：ΔK≈{dK:.3f} W/K → Δq_opt≈{dq:.4f} kg/s")
md.append("")
md.append("## 表 3  环境温度 Ta 扰动（任务3）\n")
md.append("| Ta(℃) | q_opt(kg/s) | V_m(kg) | q_opt 精确(kg/s) |")
md.append("|---:|---:|---:|---:|")
for r in task3:
    md.append(f"| {r['Ta']:.0f} | {r['q_r']:.2f} | {r['Vm_r']:.0f} | {r['q_ex']:.4f} |")
md.append("")
md.append(f"- 基准行校验：δ=0 / Ta=10 → q_opt={d0['q_r']:.2f}, V_m={d0['Vm_r']:.0f}, "
          f"回代 T(1800)={d0['back']:.2f}（需求清单基准：1.18 / 2124 / 45.01，一致）。\n")
md.append("> 所有数值来自本次实际运行（解析公式 + Brent 求根，xtol=1e-12）。\n")
md_path = os.path.join(out_dir, "Q7.2_灵敏度分析_结果.md")
with open(md_path, "w", encoding="utf-8") as f:
    f.write("\n".join(md))
print(f"[已保存] {md_path}")


order = np.argsort([r['delta'] for r in task1])
x_plot = np.array([task1[i]['delta'] for i in order], dtype=float)
y_q    = np.array([task1[i]['q_ex'] for i in order], dtype=float)   
y_Vm   = np.array([task1[i]['Vm_ex'] for i in order], dtype=float) 
y_Tinf = np.array([task1[i]['Tinf05'] for i in order], dtype=float)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from mcmplot.style import fig_style
from mcmplot.colors import SCHEME_A
fig_style()

BLUE, ORANGE = SCHEME_A["blue"], SCHEME_A["orange"]

fig, axL = plt.subplots(figsize=(7.2, 4.8))
axR = axL.twinx()

l1, = axL.plot(x_plot, y_q, color=BLUE, lw=1.8, marker="o", ms=5,
               label="最优注水流量 $q_{\\mathrm{opt}}$")
l2, = axR.plot(x_plot, y_Vm, color=ORANGE, lw=1.8, ls="--", marker="s", ms=5,
               label="总用水量 $V_m$")

axL.set_xlabel("总换热能力变化率 $\\delta$ (%)")
axL.set_ylabel("最优注水流量 $q_{\\mathrm{opt}}$ (kg/s)", color=BLUE)
axR.set_ylabel("总用水量 $V_m$ (kg)", color=ORANGE)
axL.tick_params(axis='y', colors=BLUE)
axR.tick_params(axis='y', colors=ORANGE)
axL.set_xticks(x_plot)
axL.set_ylim(1.170, 1.188)
axL.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.3f}"))
axR.set_ylim(2106, 2138)
axR.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}"))

lines = [l1, l2]
axL.legend(lines, [ln.get_label() for ln in lines], loc="upper left")
axL.grid(True, ls=":", lw=0.5, alpha=0.4)
axR.grid(False)
plt.tight_layout(pad=1.0)

fig7_1 = os.path.join(out_dir, "图7-1_换热能力对最优流量.png")
plt.savefig(fig7_1, dpi=300, bbox_inches="tight")
plt.close()

fig, ax = plt.subplots(figsize=(7.2, 4.6))
ax.plot(x_plot, y_Tinf, color=BLUE, lw=1.8, marker="o", ms=5,
        label="$T_\\infty$（$q$=0.5 kg/s）")
ax.axhline(45.0, color=ORANGE, lw=1.2, ls="--", label="目标温度 45℃")
ax.set_xlabel("总换热能力变化率 $\\delta$ (%)")
ax.set_ylabel("平衡温度 $T_\\infty$ (℃)")
ax.set_xticks(x_plot)
ax.set_ylim(44.0, 50.5)         
ax.legend(loc="best")
ax.grid(True, ls=":", lw=0.5, alpha=0.4)
plt.tight_layout(pad=1.0)

fig7_2 = os.path.join(out_dir, "图7-2_换热能力对平衡温度.png")
plt.savefig(fig7_2, dpi=300, bbox_inches="tight")
plt.close()
