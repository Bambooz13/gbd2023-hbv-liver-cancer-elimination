# -*- coding: utf-8 -*-
"""12_results_numbers_sdi.py — Results SDI 段可追溯数字清单。

输入: output/clean/burden_regional_v2_tidy.csv, output/tables/eapc_regional_v2.csv
输出: output/tables/results_numbers_sdi.md
"""
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = pd.read_csv(os.path.join(ROOT, "output", "clean", "burden_regional_v2_tidy.csv"))
E = pd.read_csv(os.path.join(ROOT, "output", "tables", "eapc_regional_v2.csv"))
OUT = os.path.join(ROOT, "output", "tables", "results_numbers_sdi.md")

SDI5 = ["High SDI", "High-middle SDI", "Middle SDI", "Low-middle SDI", "Low SDI"]


def fnum(x):
    if abs(x) >= 1e6:
        return f"{x/1e6:.2f} million"
    return f"{round(x):,}"


L = ["# Results SDI 段数字清单（核自 burden_regional_v2_tidy / eapc_regional_v2）", ""]

for m in ["Deaths", "Incidence", "DALYs"]:
    g23 = T[(T.location == "Global") & (T.measure == m) & (T.metric == "Number")
            & (T.sex == "Both") & (T.age == "All ages") & (T.year == 2023)].iloc[0]
    L.append(f"## {m} (Both)")
    for q in SDI5:
        a90 = T[(T.location == q) & (T.measure == m) & (T.metric == "Rate")
                & (T.sex == "Both") & (T.age == "Age-standardized")
                & (T.year == 1990)].iloc[0]
        a23 = T[(T.location == q) & (T.measure == m) & (T.metric == "Rate")
                & (T.sex == "Both") & (T.age == "Age-standardized")
                & (T.year == 2023)].iloc[0]
        n23 = T[(T.location == q) & (T.measure == m) & (T.metric == "Number")
                & (T.sex == "Both") & (T.age == "All ages")
                & (T.year == 2023)].iloc[0]
        e = E[(E.location == q) & (E.measure == m) & (E.sex == "Both")].iloc[0]
        L.append(
            f"- {q}: ASR 1990 {a90.val:.2f} ({a90.lower:.2f}–{a90.upper:.2f}) → "
            f"2023 {a23.val:.2f} ({a23.lower:.2f}–{a23.upper:.2f}) "
            f"[{100*(a23.val/a90.val-1):+.1f}%]; "
            f"2023 number {fnum(n23.val)} ({fnum(n23.lower)}–{fnum(n23.upper)}) "
            f"[占全球 {100*n23.val/g23.val:.1f}%]; "
            f"EAPC {e.EAPC:.2f} ({e.EAPC_lo:.2f} to {e.EAPC_hi:.2f})")
    L.append("")

# High vs Low 比值（2023 ASMR, 原始精度）
hi = T[(T.location == "High SDI") & (T.measure == "Deaths") & (T.metric == "Rate")
       & (T.sex == "Both") & (T.age == "Age-standardized") & (T.year == 2023)].iloc[0].val
lo = T[(T.location == "Low SDI") & (T.measure == "Deaths") & (T.metric == "Rate")
       & (T.sex == "Both") & (T.age == "Age-standardized") & (T.year == 2023)].iloc[0].val
mid = T[(T.location == "Middle SDI") & (T.measure == "Deaths") & (T.metric == "Rate")
        & (T.sex == "Both") & (T.age == "Age-standardized") & (T.year == 2023)].iloc[0].val
L.append(f"- 2023 ASMR Low/High 比值: {lo/hi:.2f}; Middle/High: {mid/hi:.2f}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("OK ->", OUT)
