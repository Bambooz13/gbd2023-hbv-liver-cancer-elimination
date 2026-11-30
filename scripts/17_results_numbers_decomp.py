# -*- coding: utf-8 -*-
"""17_results_numbers_decomp.py — Results 分解段可追溯数字清单。

输入: output/tables/decomposition_1990_2023.csv
输出: output/tables/results_numbers_decomposition.md
"""
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = pd.read_csv(os.path.join(ROOT, "output", "tables",
                             "decomposition_1990_2023.csv"))
OUT = os.path.join(ROOT, "output", "tables",
                   "results_numbers_decomposition.md")

SDI5 = ["High SDI", "High-middle SDI", "Middle SDI", "Low-middle SDI",
        "Low SDI"]
agg = d[d.source == "official aggregate"]

L = ["# Results 分解段数字清单（核自 decomposition_1990_2023.csv）",
     "口径: 各分量为 1990→2023 死亡数变化中归因于该因素的部分, 以 1990 死亡数的百分比表示; 三分量之和=净变化(恒等)",
     ""]


def row(name):
    r = agg[agg.location == name].iloc[0]
    return (f"- {name}: 净 {r.total_change_pct_of_1990:+.1f}% "
            f"(绝对 {r.total_change:+,.0f}: {r.deaths_1990:,.0f}→{r.deaths_2023:,.0f}); "
            f"人口增长 {r.pop_growth_pct_of_1990:+.1f}%; "
            f"老龄化 {r.ageing_pct_of_1990:+.1f}%; "
            f"流行病学 {r.epi_change_pct_of_1990:+.1f}%")


L.append("## Global")
L.append(row("Global"))
L.append("")

L.append("## 21 region (按净变化降序)")
reg = agg[~agg.location.isin(SDI5 + ["Global"])].sort_values(
    "total_change_pct_of_1990", ascending=False)
for name in reg.location:
    L.append(row(name))
L.append("")

L.append("## SDI quintiles")
for name in SDI5:
    L.append(row(name))
L.append("")

L.append("## 流行病学变化为正(恶化)的区域")
bad = reg[reg.epi_change_pct_of_1990 > 0]
L.append(", ".join(f"{r.location} ({r.epi_change_pct_of_1990:+.1f}%)"
                   for _, r in bad.iterrows()))
L.append("")

L.append("## 关键国家 (national 源)")
nat = d[d.source == "national"]
for name in ["China", "India", "Nigeria", "United Kingdom",
             "United States of America", "Japan"]:
    r = nat[nat.location == name].iloc[0]
    L.append(f"- {name}: 净 {r.total_change_pct_of_1990:+.1f}%; "
             f"人口 {r.pop_growth_pct_of_1990:+.1f}%; "
             f"老龄化 {r.ageing_pct_of_1990:+.1f}%; "
             f"流行病学 {r.epi_change_pct_of_1990:+.1f}%")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("OK ->", OUT)
