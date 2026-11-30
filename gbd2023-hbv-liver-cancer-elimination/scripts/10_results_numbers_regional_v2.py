# -*- coding: utf-8 -*-
"""10_results_numbers_regional_v2.py — 区域段 Both 口径升级版数字清单。

输入: output/clean/burden_regional_v2_tidy.csv, output/tables/eapc_regional_v2.csv
输出: output/tables/results_numbers_regional_v2.md
"""
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = pd.read_csv(os.path.join(ROOT, "output", "clean", "burden_regional_v2_tidy.csv"))
E = pd.read_csv(os.path.join(ROOT, "output", "tables", "eapc_regional_v2.csv"))
OUT = os.path.join(ROOT, "output", "tables", "results_numbers_regional_v2.md")

REG = sorted(set(T.location) - {"Global", "High SDI", "High-middle SDI",
                                "Middle SDI", "Low-middle SDI", "Low SDI"})


def fnum(x):
    if abs(x) >= 1e6:
        return f"{x/1e6:.2f} million"
    return f"{round(x):,}"


def frate(x):
    return f"{x:.2f}"


def fmt(r):
    return f"{frate(r.val)} (95% UI {frate(r.lower)}–{frate(r.upper)})"


L = ["# Results 区域段数字清单 v2（Both 口径; 核自 burden_regional_v2_tidy / eapc_regional_v2）", ""]

# ---- 2023 ASR 排名 (Both) ----
for m in ["Deaths", "Incidence", "DALYs"]:
    asr = T[(T.measure == m) & (T.metric == "Rate") & (T.sex == "Both")
            & (T.age == "Age-standardized") & (T.year == 2023)
            & (T.location.isin(REG))].sort_values("val", ascending=False)
    L.append(f"## {m} 2023 ASR (Both) 21 区排名")
    for _, r in asr.iterrows():
        L.append(f"- {r.location}: {fmt(r)}")
    L.append("")

# ---- 死亡/发病绝对数 (Both, 含UI) 与占全球比 ----
for m in ["Deaths", "Incidence"]:
    g23 = T[(T.location == "Global") & (T.measure == m) & (T.metric == "Number")
            & (T.sex == "Both") & (T.age == "All ages") & (T.year == 2023)].iloc[0]
    g90 = T[(T.location == "Global") & (T.measure == m) & (T.metric == "Number")
            & (T.sex == "Both") & (T.age == "All ages") & (T.year == 1990)].iloc[0]
    n = T[(T.measure == m) & (T.metric == "Number") & (T.sex == "Both")
          & (T.age == "All ages") & (T.location.isin(REG))]
    L.append(f"## {m} 绝对数 (Both, 含UI) 2023 前5区 (全球 {fnum(g23.val)})")
    for _, r in n[n.year == 2023].sort_values("val", ascending=False).head(5).iterrows():
        L.append(f"- {r.location}: {fnum(r.val)} ({fnum(r.lower)}–{fnum(r.upper)}) "
                 f"[{100*r.val/g23.val:.1f}%]")
    L.append(f"### 1990 前5区 (全球 {fnum(g90.val)})")
    for _, r in n[n.year == 1990].sort_values("val", ascending=False).head(5).iterrows():
        L.append(f"- {r.location}: {fnum(r.val)} ({fnum(r.lower)}–{fnum(r.upper)}) "
                 f"[{100*r.val/g90.val:.1f}%]")
    # 东亚+东南亚+南亚份额变动
    for y, g in [(1990, g90), (2023, g23)]:
        sea = n[(n.year == y) & n.location.isin(["Southeast Asia", "South Asia"])]["val"].sum()
        ea = n[(n.year == y) & (n.location == "East Asia")]["val"].sum()
        L.append(f"- {y}: East Asia 份额 {100*ea/g.val:.1f}%; SEA+SA 合计 {100*sea/g.val:.1f}%")
    L.append("")

# ---- EAPC (Both) ----
for m in ["Deaths", "Incidence"]:
    e = E[(E.measure == m) & (E.sex == "Both") & (E.location.isin(REG))]
    sig_up = e[e.EAPC_lo > 0].sort_values("EAPC", ascending=False)
    sig_dn = e[e.EAPC_hi < 0].sort_values("EAPC")
    L.append(f"## EAPC {m} (Both): 显著下降 {len(sig_dn)}/21, 显著上升 {len(sig_up)}/21")
    L.append("### 全部 21 区 (升序)")
    for _, r in e.sort_values("EAPC").iterrows():
        tag = "↓" if r.EAPC_hi < 0 else ("↑" if r.EAPC_lo > 0 else "ns")
        L.append(f"- {r.location}: {r.EAPC:.2f} ({r.EAPC_lo:.2f} to {r.EAPC_hi:.2f}) {tag}")
    L.append("")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("OK ->", OUT)
