# -*- coding: utf-8 -*-
"""04_results_numbers.py — 为 Results 全球段/区域段生成可追溯数字清单。

所有数字直接出自 output/clean/burden_regional_tidy.csv 与 EAPC 表,
格式化为论文可直接粘贴的字符串。输出:
  output/tables/results_numbers_global_regional.md
"""
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = pd.read_csv(os.path.join(ROOT, "output", "clean", "burden_regional_tidy.csv"))
E = pd.read_csv(os.path.join(ROOT, "output", "tables", "eapc_regional.csv"))
OUT = os.path.join(ROOT, "output", "tables", "results_numbers_global_regional.md")

MEAS = ["Deaths", "Incidence", "DALYs"]


def fnum(x):
    """绝对数: >1M 用 million 两位小数; 否则千分位取整。"""
    if abs(x) >= 1e6:
        return f"{x/1e6:.2f} million"
    return f"{round(x):,}"


def frate(x):
    return f"{x:.2f}"


def row(loc, measure, metric, sex, age, year):
    r = T[(T.location == loc) & (T.measure == measure) & (T.metric == metric)
          & (T.sex == sex) & (T.age == age) & (T.year == year)]
    assert len(r) == 1, (loc, measure, metric, sex, age, year, len(r))
    return r.iloc[0]


def num_ui(loc, measure, sex, year):
    r = row(loc, measure, "Number", sex, "All ages", year)
    return f"{fnum(r.val)} (95% UI {fnum(r.lower)}–{fnum(r.upper)})"


def asr_ui(loc, measure, sex, year):
    r = row(loc, measure, "Rate", sex, "Age-standardized", year)
    return f"{frate(r.val)} (95% UI {frate(r.lower)}–{frate(r.upper)})"


def eapc_ci(loc, measure, sex):
    r = E[(E.location == loc) & (E.measure == measure) & (E.sex == sex)]
    assert len(r) == 1
    r = r.iloc[0]
    return f"{r.EAPC:.2f} (95% CI {r.EAPC_lo:.2f} to {r.EAPC_hi:.2f})"


L = ["# Results 数字清单（全部核自清洗数据, 生成于本脚本）", ""]

L.append("## 全球（Both sexes）")
for m in MEAS:
    n90 = row("Global", m, "Number", "Both", "All ages", 1990).val
    n23 = row("Global", m, "Number", "Both", "All ages", 2023).val
    pct = 100 * (n23 / n90 - 1)
    a90 = row("Global", m, "Rate", "Both", "Age-standardized", 1990).val
    a23 = row("Global", m, "Rate", "Both", "Age-standardized", 2023).val
    apct = 100 * (a23 / a90 - 1)
    L += [f"### {m}",
          f"- 1990 number: {num_ui('Global', m, 'Both', 1990)}",
          f"- 2023 number: {num_ui('Global', m, 'Both', 2023)}  (较1990 {pct:+.1f}%)",
          f"- 1990 ASR: {asr_ui('Global', m, 'Both', 1990)}",
          f"- 2023 ASR: {asr_ui('Global', m, 'Both', 2023)}  (较1990 {apct:+.1f}%)",
          f"- EAPC: {eapc_ci('Global', m, 'Both')}", ""]

L.append("## 全球分性别（2023, Deaths）")
for s in ["Male", "Female"]:
    L += [f"- {s} deaths 2023: {num_ui('Global', 'Deaths', s, 2023)}",
          f"- {s} ASMR 2023: {asr_ui('Global', 'Deaths', s, 2023)}",
          f"- {s} ASMR EAPC: {eapc_ci('Global', 'Deaths', s)}"]
mv = row("Global", "Deaths", "Rate", "Male", "Age-standardized", 2023).val
fv = row("Global", "Deaths", "Rate", "Female", "Age-standardized", 2023).val
L += [f"- 2023 male:female ASMR ratio: {mv/fv:.1f}", ""]

GBD21 = sorted(set(T.location) - {"Global"})
L.append("## 区域（分性别; 区域级无 Both）")
for m in ["Deaths", "Incidence"]:
    for s in ["Male", "Female"]:
        asr = T[(T.measure == m) & (T.metric == "Rate") & (T.sex == s)
                & (T.age == "Age-standardized") & (T.year == 2023)
                & (T.location != "Global")].sort_values("val", ascending=False)
        top = asr.head(3)
        bot = asr.tail(2)
        L.append(f"### {m} / {s} 2023 ASR 最高3区:")
        for _, r in top.iterrows():
            L.append(f"- {r.location}: {frate(r.val)} ({frate(r.lower)}–{frate(r.upper)})")
        L.append(f"最低2区:")
        for _, r in bot.iterrows():
            L.append(f"- {r.location}: {frate(r.val)} ({frate(r.lower)}–{frate(r.upper)})")
        ee = E[(E.measure == m) & (E.sex == s) & (E.location != "Global")]
        dec = ee.sort_values("EAPC").head(3)
        inc = ee[(ee.EAPC_lo > 0)].sort_values("EAPC", ascending=False)
        L.append("EAPC 降幅最大3区:")
        for _, r in dec.iterrows():
            L.append(f"- {r.location}: {r.EAPC:.2f} ({r.EAPC_lo:.2f} to {r.EAPC_hi:.2f})")
        L.append("EAPC 显著上升区(CI下限>0, 降序):")
        for _, r in inc.iterrows():
            L.append(f"- {r.location}: {r.EAPC:.2f} ({r.EAPC_lo:.2f} to {r.EAPC_hi:.2f})")
        L.append("")

L.append("## 区域死亡绝对数(男+女合计, 无UI; 占全球Both比)")
g23 = row("Global", "Deaths", "Number", "Both", "All ages", 2023).val
g90 = row("Global", "Deaths", "Number", "Both", "All ages", 1990).val
reg = (T[(T.measure == "Deaths") & (T.metric == "Number") & (T.age == "All ages")
         & (T.location != "Global") & (T.sex.isin(["Male", "Female"]))]
       .groupby(["location", "year"])["val"].sum().reset_index())
for y, g in [(1990, g90), (2023, g23)]:
    top5 = reg[reg.year == y].sort_values("val", ascending=False).head(5)
    L.append(f"### {y} 前5区:")
    for _, r in top5.iterrows():
        L.append(f"- {r.location}: {fnum(r.val)} ({100*r.val/g:.1f}%)")
    L.append("")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("OK ->", OUT)
