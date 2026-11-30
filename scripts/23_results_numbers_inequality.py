# -*- coding: utf-8 -*-
"""23_results_numbers_inequality.py — Results 不平等段可追溯数字清单。

输入: output/tables/inequality_sii_ci.csv, inequality_country_detail.csv
输出: output/tables/results_numbers_inequality.md
"""
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = pd.read_csv(os.path.join(ROOT, "output", "tables",
                             "inequality_sii_ci.csv"))
d = pd.read_csv(os.path.join(ROOT, "output", "tables",
                             "inequality_country_detail.csv"))
OUT = os.path.join(ROOT, "output", "tables", "results_numbers_inequality.md")

L = ["# Results 不平等段数字清单（核自 inequality_sii_ci / country_detail）",
     "SII: 人口加权 WLS 斜率(HC1 稳健 CI), 单位 per 100,000, SDI 升序 rank 0→1",
     "C(集中指数): 人口加权集中曲线法; 负值=负担集中于低 SDI 端", ""]

L.append("## SII (95% CI) 与集中指数 C")
for _, r in s.iterrows():
    sig = "显著" if r.SII_lo * r.SII_hi > 0 else "不显著(跨0)"
    L.append(f"- {r.measure} {r.year}: SII {r.SII:.2f} ({r.SII_lo:.2f} to "
             f"{r.SII_hi:.2f}) [{sig}]; C {r.concentration_index:.3f}")
L.append("")

L.append("## 低 SDI 端死亡份额 (Deaths, 按 SDI 升序累计)")
for y in [1990, 2023]:
    g = d[(d.measure == "Deaths") & (d.year == y)].sort_values("sdi")
    w = g["pop"].to_numpy()
    cumpop = np.cumsum(w) / w.sum()
    burden = (g["asr"] * g["pop"]).to_numpy()
    cumb = np.cumsum(burden) / burden.sum()
    for q in [0.2, 0.5]:
        share = float(np.interp(q, cumpop, cumb))
        L.append(f"- {y}: 最低 SDI {q:.0%} 人口承担死亡 {share:.1%}")
L.append("")

L.append("## 曲线中段(中国效应)参考点")
for y in [1990, 2023]:
    g = d[(d.measure == "Deaths") & (d.year == y)].sort_values("sdi")
    cn = g[g.location == "China"].iloc[0]
    L.append(f"- {y}: China SDI {cn.sdi:.3f}, rank {cn['rank']:.3f}, "
             f"ASMR {cn.asr:.2f}, pop {cn['pop']/1e9:.2f}B")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print(open(OUT, encoding="utf-8").read())
