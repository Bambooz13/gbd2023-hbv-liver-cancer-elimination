# -*- coding: utf-8 -*-
"""29_results_numbers_projection.py — Results 预测/对标段可追溯数字清单。

输入: ontrack_main.csv, ontrack_pre19.csv, bapc_main_*.csv
输出: output/tables/results_numbers_projection.md
"""
import glob
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "output", "tables")
m = pd.read_csv(os.path.join(T, "ontrack_main.csv"))
p = pd.read_csv(os.path.join(T, "ontrack_pre19.csv"))
bm = pd.concat([pd.read_csv(f)
                for f in glob.glob(os.path.join(T, "bapc_main_*.csv"))])

reg = pd.read_csv(os.path.join(ROOT, "output", "clean",
                               "burden_regional_v2_tidy.csv"))
AGG = set(reg.location.unique())

L = ["# Results 预测/对标段数字清单（核自 ontrack_main / ontrack_pre19 / bapc_main）",
     "主分析=BAPC 全序列(1990-2023); 敏感性=预 COVID 窗(1990-2019 拟合);",
     "目标 = 官方 2015 ASMR × 0.35 (WHO GHSS 65% 死亡下降, 原文已核)", ""]


def gline(df, tag):
    g = df[df.location == "Global"].iloc[0]
    L.append(f"- Global {tag}: 2030 ASMR {g.asmr_med:.2f} "
             f"(95% CrI {g.asmr_lo:.2f}–{g.asmr_hi:.2f}) vs 目标 "
             f"{g.target2030:.2f}; 相对 2015 {-g.pct_red_2030:+.1f}% "
             f"(正=高于2015); 状态 {g.status}; method {g.method}")


L.append("## Global")
gline(m, "主分析")
gd = bm[(bm.location == "Global") & (bm.year == 2030)].iloc[0]
L.append(f"- Global 主分析 2030 deaths: {gd.deaths_med:,.0f} "
         f"(95% CrI {gd.deaths_lo:,.0f}–{gd.deaths_hi:,.0f})")
g23 = bm[(bm.location == "Global") & (bm.year == 2023)].iloc[0]
L.append(f"- （对照）主分析拟合 2023 deaths: {g23.deaths_med:,.0f}")
gline(p, "敏感性")
L.append("")

for df, tag in [(m, "主分析"), (p, "敏感性")]:
    cty = df[~df.location.isin(AGG)]
    vc = cty.status.value_counts()
    L.append(f"## 204 国 ({tag}): on-track {vc.get('on-track', 0)}, "
             f"possibly {vc.get('possibly on-track', 0)}, "
             f"off-track {vc.get('off-track', 0)}; "
             f"回退 log-linear {len(cty[cty.method == 'log-linear'])} 国")
    for _, r in cty[cty.status == "on-track"].iterrows():
        L.append(f"- on-track: {r.location} 2030 {r.asmr_med:.2f} "
                 f"({r.asmr_lo:.2f}–{r.asmr_hi:.2f}) vs {r.target2030:.2f} "
                 f"[降 {r.pct_red_2030:.0f}%; {r.method}]")
    L.append("")

L.append("## 区域/SDI (敏感性里非 off-track 的)")
for _, r in p[p.location.isin(AGG)].iterrows():
    if r.status != "off-track":
        L.append(f"- {r.location}: {r.status} (降 {r.pct_red_2030:.0f}%) "
                 f"2030 {r.asmr_med:.2f} ({r.asmr_lo:.2f}–{r.asmr_hi:.2f}) "
                 f"vs {r.target2030:.2f}")
L.append("## 区域/SDI (主分析全部 off-track? )")
mm = m[m.location.isin(AGG) & (m.location != "Global")]
L.append(f"- 主分析 26 聚合实体中 off-track: "
         f"{(mm.status == 'off-track').sum()}/{len(mm)}")
L.append("")

L.append("## 敏感性中的大负担国 (possibly, 按 2023 死亡排)")
big = ["China", "India", "Nigeria", "Republic of Korea", "Mongolia",
       "Japan", "Burkina Faso"]
for n in big:
    r = p[p.location == n].iloc[0]
    L.append(f"- {n}: {r.status}; 2030 {r.asmr_med:.2f} "
             f"({r.asmr_lo:.2f}–{r.asmr_hi:.2f}) vs 目标 {r.target2030:.2f} "
             f"[降 {r.pct_red_2030:.0f}%]")
    r2 = m[m.location == n].iloc[0]
    L.append(f"    主分析: {r2.status}; 2030 {r2.asmr_med:.2f} "
             f"({r2.asmr_lo:.2f}–{r2.asmr_hi:.2f}) [降 {r2.pct_red_2030:.0f}%]")

with open(os.path.join(T, "results_numbers_projection.md"), "w",
          encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n".join(L))
