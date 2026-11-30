# -*- coding: utf-8 -*-
"""07_results_numbers_national.py — Results 国家段可追溯数字清单。

所有数字直接出自 output/clean/burden_national_tidy.csv 与 eapc_national.csv。
输出: output/tables/results_numbers_national.md
"""
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = pd.read_csv(os.path.join(ROOT, "output", "clean", "burden_national_tidy.csv"))
E = pd.read_csv(os.path.join(ROOT, "output", "tables", "eapc_national.csv"))
R = pd.read_csv(os.path.join(ROOT, "output", "clean", "burden_regional_tidy.csv"))
OUT = os.path.join(ROOT, "output", "tables", "results_numbers_national.md")


def global_number(measure, year):
    r = R[(R.location == "Global") & (R.measure == measure)
          & (R.metric == "Number") & (R.sex == "Both")
          & (R.age == "All ages") & (R.year == year)]
    assert len(r) == 1
    return r.iloc[0]["val"]


L = ["# Results 国家段数字清单（核自 burden_national_tidy / eapc_national）",
     "占比分母 = 全球官方 Both 估计值（与区域段口径一致），非 204 国简单加总", ""]


def fnum(x):
    if abs(x) >= 1e6:
        return f"{x/1e6:.2f} million"
    return f"{round(x):,}"


def frate(x):
    return f"{x:.2f}"


def fmt_asr(r):
    return f"{frate(r.val)} (95% UI {frate(r.lower)}–{frate(r.upper)})"


# ---- 2023 ASR 极值国家 (Both) ----
for m in ["Deaths", "Incidence", "DALYs"]:
    asr23 = T[(T.measure == m) & (T.metric == "Rate") & (T.sex == "Both")
              & (T.age == "Age-standardized") & (T.year == 2023)].sort_values(
                  "val", ascending=False)
    L.append(f"## {m} 2023 ASR (Both) 最高10国")
    for _, r in asr23.head(10).iterrows():
        L.append(f"- {r.location}: {fmt_asr(r)}")
    L.append(f"### 最低5国")
    for _, r in asr23.tail(5).iloc[::-1].iterrows():
        L.append(f"- {r.location}: {fmt_asr(r)}")
    L.append("")

# ---- 2023 死亡绝对数前10国 + 占全球比 ----
d23 = T[(T.measure == "Deaths") & (T.metric == "Number") & (T.sex == "Both")
        & (T.age == "All ages") & (T.year == 2023)].sort_values(
            "val", ascending=False)
g_d = global_number("Deaths", 2023)
L.append(f"## 2023 死亡绝对数 (Both) 前10国（分母=全球官方 {fnum(g_d)}; "
         f"204国加总 {fnum(d23['val'].sum())}, 差 {d23['val'].sum()-g_d:+.0f}）")
for _, r in d23.head(10).iterrows():
    L.append(f"- {r.location}: {fnum(r.val)} (95% UI {fnum(r.lower)}–{fnum(r.upper)}) "
             f"[{100*r.val/g_d:.1f}%]")
L.append("")

i23 = T[(T.measure == "Incidence") & (T.metric == "Number") & (T.sex == "Both")
        & (T.age == "All ages") & (T.year == 2023)].sort_values(
            "val", ascending=False)
g_i = global_number("Incidence", 2023)
L.append(f"## 2023 发病绝对数 (Both) 前5国（分母=全球官方 {fnum(g_i)}; "
         f"204国加总 {fnum(i23['val'].sum())}, 差 {i23['val'].sum()-g_i:+.0f}）")
for _, r in i23.head(5).iterrows():
    L.append(f"- {r.location}: {fnum(r.val)} (95% UI {fnum(r.lower)}–{fnum(r.upper)}) "
             f"[{100*r.val/g_i:.1f}%]")
L.append("")

# ---- EAPC (ASMR, Both): 显著方向计数与极值 ----
for m in ["Deaths", "Incidence"]:
    e = E[(E.measure == m) & (E.sex == "Both")]
    sig_dn = e[e.EAPC_hi < 0]
    sig_up = e[e.EAPC_lo > 0]
    ns = e[(e.EAPC_lo <= 0) & (e.EAPC_hi >= 0)]
    L.append(f"## EAPC {m} ASR (Both): 显著下降 {len(sig_dn)} 国 / "
             f"显著上升 {len(sig_up)} 国 / 不显著 {len(ns)} 国 (共 {len(e)})")
    L.append("### 降幅最大10国")
    for _, r in sig_dn.sort_values("EAPC").head(10).iterrows():
        L.append(f"- {r.location}: {r.EAPC:.2f} ({r.EAPC_lo:.2f} to {r.EAPC_hi:.2f})")
    L.append("### 升幅最大10国")
    for _, r in sig_up.sort_values("EAPC", ascending=False).head(10).iterrows():
        L.append(f"- {r.location}: {r.EAPC:.2f} ({r.EAPC_lo:.2f} to {r.EAPC_hi:.2f})")
    L.append("")

# ---- 1990→2023 ASMR 相对变化极值 (Both) ----
asr = T[(T.metric == "Rate") & (T.age == "Age-standardized") & (T.sex == "Both")
        & (T.measure == "Deaths") & (T.year.isin([1990, 2023]))]
pv = asr.pivot_table(index="location", columns="year", values="val")
pv["pct"] = 100 * (pv[2023] / pv[1990] - 1)
pv = pv.sort_values("pct")
L.append("## ASMR 1990→2023 相对变化 (Both) 降幅最大5国")
for loc, r in pv.head(5).iterrows():
    L.append(f"- {loc}: {frate(r[1990])} → {frate(r[2023])} ({r['pct']:+.1f}%)")
L.append("### 升幅最大5国")
for loc, r in pv.tail(5).iloc[::-1].iterrows():
    L.append(f"- {loc}: {frate(r[1990])} → {frate(r[2023])} ({r['pct']:+.1f}%)")
L.append("")
n_dn = int((pv["pct"] < 0).sum())
n_up = int((pv["pct"] > 0).sum())
L.append(f"- ASMR 点估计下降国家数: {n_dn}/204; 上升: {n_up}/204")
L.append("")

# ---- 中国专段（East Asia 主导者, 讨论要用）----
L.append("## China 专段")
for m in ["Deaths", "Incidence"]:
    for y in [1990, 2023]:
        n = T[(T.location == "China") & (T.measure == m) & (T.metric == "Number")
              & (T.sex == "Both") & (T.age == "All ages") & (T.year == y)].iloc[0]
        a = T[(T.location == "China") & (T.measure == m) & (T.metric == "Rate")
              & (T.sex == "Both") & (T.age == "Age-standardized")
              & (T.year == y)].iloc[0]
        L.append(f"- {m} {y}: number {fnum(n.val)} ({fnum(n.lower)}–{fnum(n.upper)}); "
                 f"ASR {fmt_asr(a)}")
    ec = E[(E.location == "China") & (E.measure == m) & (E.sex == "Both")].iloc[0]
    L.append(f"- {m} EAPC: {ec.EAPC:.2f} ({ec.EAPC_lo:.2f} to {ec.EAPC_hi:.2f})")
L.append("")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("OK ->", OUT)
