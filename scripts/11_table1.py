# -*- coding: utf-8 -*-
"""11_table1.py — Table 1: 全球/区域[/SDI] 1990 vs 2023 负担 + EAPC（Both sexes）。

每个 measure 一张 CSV: number 1990 (UI), number 2023 (UI), ASR 1990 (UI),
ASR 2023 (UI), EAPC (CI)。SDI quintile 行有数据则自动纳入。
输入: output/clean/burden_regional_v2_tidy.csv, output/tables/eapc_regional_v2.csv
输出: output/tables/table1_{deaths,incidence,dalys}.csv
"""
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = pd.read_csv(os.path.join(ROOT, "output", "clean", "burden_regional_v2_tidy.csv"))
E = pd.read_csv(os.path.join(ROOT, "output", "tables", "eapc_regional_v2.csv"))
OUT = os.path.join(ROOT, "output", "tables")

SDI5 = ["High SDI", "High-middle SDI", "Middle SDI", "Low-middle SDI", "Low SDI"]
REG = sorted(set(T.location) - {"Global"} - set(SDI5))
ORDER = ["Global"] + [s for s in SDI5 if s in set(T.location)] + REG


def fnum(x):
    return f"{round(x):,}"


def cell_num(loc, m, y):
    r = T[(T.location == loc) & (T.measure == m) & (T.metric == "Number")
          & (T.sex == "Both") & (T.age == "All ages") & (T.year == y)]
    assert len(r) == 1, (loc, m, y)
    r = r.iloc[0]
    return f"{fnum(r.val)} ({fnum(r.lower)}–{fnum(r.upper)})"


def cell_asr(loc, m, y):
    r = T[(T.location == loc) & (T.measure == m) & (T.metric == "Rate")
          & (T.sex == "Both") & (T.age == "Age-standardized") & (T.year == y)]
    assert len(r) == 1, (loc, m, y)
    r = r.iloc[0]
    return f"{r.val:.2f} ({r.lower:.2f}–{r.upper:.2f})"


def cell_eapc(loc, m):
    r = E[(E.location == loc) & (E.measure == m) & (E.sex == "Both")]
    assert len(r) == 1, (loc, m)
    r = r.iloc[0]
    return f"{r.EAPC:.2f} ({r.EAPC_lo:.2f} to {r.EAPC_hi:.2f})"


for m, fname in [("Deaths", "table1_deaths.csv"),
                 ("Incidence", "table1_incidence.csv"),
                 ("DALYs", "table1_dalys.csv")]:
    rows = []
    for loc in ORDER:
        rows.append({
            "Location": loc,
            f"{m} 1990, No. (95% UI)": cell_num(loc, m, 1990),
            f"{m} 2023, No. (95% UI)": cell_num(loc, m, 2023),
            "ASR 1990 (95% UI)": cell_asr(loc, m, 1990),
            "ASR 2023 (95% UI)": cell_asr(loc, m, 2023),
            "EAPC (95% CI)": cell_eapc(loc, m),
        })
    pd.DataFrame(rows).to_csv(os.path.join(OUT, fname), index=False,
                              encoding="utf-8-sig")
    print("OK ->", fname, f"({len(rows)} rows)")
