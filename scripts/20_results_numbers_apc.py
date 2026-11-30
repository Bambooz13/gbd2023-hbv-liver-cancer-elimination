# -*- coding: utf-8 -*-
"""20_results_numbers_apc.py — Results APC 段可追溯数字清单。

输入: output/tables/apc_netdrift.csv, apc_global_detail.csv
输出: output/tables/results_numbers_apc.md
"""
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
nd = pd.read_csv(os.path.join(ROOT, "output", "tables", "apc_netdrift.csv"))
d = pd.read_csv(os.path.join(ROOT, "output", "tables",
                             "apc_global_detail.csv"))
OUT = os.path.join(ROOT, "output", "tables", "results_numbers_apc.md")

L = ["# Results APC 段数字清单（核自 apc_netdrift / apc_global_detail）",
     "口径: 17 个 5 岁组(10-14…90-94) × 6 个 5 年期(1994-2023); "
     "period/cohort RR 为去趋势 deviations(参考 2009-2013 期 / 1958 队列)", ""]

L.append("## Net drift (%/年, 95% CI)")
for _, r in nd.iterrows():
    L.append(f"- {r.location}: {r.net_drift:.2f} ({r.net_lo:.2f} to "
             f"{r.net_hi:.2f}); 加权local均值 {r.avg_local_drift:.2f}")
L.append("")

ld = d[d.component == "local_drift"].sort_values("x")
L.append("## Global local drift (%/年)")
mn = ld.loc[ld.est.idxmin()]
L.append(f"- 最深: {mn['index']} {mn.est:.2f} ({mn.lo:.2f} to {mn.hi:.2f})")
for _, r in ld.iterrows():
    sig = "+" if r.lo > 0 else ("-" if r.hi < 0 else "ns")
    L.append(f"- {r['index']}: {r.est:.2f} ({r.lo:.2f} to {r.hi:.2f}) {sig}")
L.append("")

ac = d[d.component == "age_curve"].sort_values("x")
pk = ac.loc[ac.est.idxmax()]
L.append(f"## Age curve 峰值: {pk['index']} {pk.est:.2f} "
         f"({pk.lo:.2f}–{pk.hi:.2f}) /100,000 人年")
L.append("")

cr = d[d.component == "cohort_rr"].sort_values("x")
pkc = cr.loc[cr.est.idxmax()]
last = cr.iloc[-1]
mnc = cr.loc[cr[cr.x >= 1930].est.idxmin()]
L.append("## Cohort RR (去趋势, ref 1958)")
L.append(f"- 峰值队列: {pkc['index']} ({pkc.x:.0f}) {pkc.est:.3f} "
         f"({pkc.lo:.3f}–{pkc.hi:.3f})")
L.append(f"- 1930 后最低: {mnc['index']} ({mnc.x:.0f}) {mnc.est:.3f} "
         f"({mnc.lo:.3f}–{mnc.hi:.3f})")
L.append(f"- 最晚队列: {last['index']} ({last.x:.0f}) {last.est:.3f} "
         f"({last.lo:.3f}–{last.hi:.3f})")
for _, r in cr.iterrows():
    L.append(f"  - {r.x:.0f}: {r.est:.3f} ({r.lo:.3f}–{r.hi:.3f})")
L.append("")

pr = d[d.component == "period_rr"].sort_values("x")
L.append("## Period RR (去趋势, ref 2009-2013)")
for _, r in pr.iterrows():
    L.append(f"- {r['index']}: {r.est:.3f} ({r.lo:.3f}–{r.hi:.3f})")
rng = (pr.est.max() - pr.est.min()) * 100
L.append(f"- 全程波动幅度: {rng:.1f} 个百分点")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("OK ->", OUT)
