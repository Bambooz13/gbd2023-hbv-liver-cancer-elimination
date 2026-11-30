# -*- coding: utf-8 -*-
"""35_holdout_compare.py — S10: hold-out 预测 vs 官方观测 ASMR 对比。

窗口拆分: 2017-2019 (纯外推, 无外生冲击) / 2020-2023 (含 COVID 冲击)。
指标: 各窗口 MAPE (|pred_med - obs|/obs 中位数) 与 95% CrI 覆盖率。
输出: output/tables/bapc_holdout_metrics.csv + results_numbers_holdout.md
"""
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "tables")

hold = pd.read_csv(os.path.join(OUT, "bapc_holdout.csv"))

nat = pd.read_csv(os.path.join(ROOT, "output", "clean",
                               "burden_national_tidy.csv"))
reg = pd.read_csv(os.path.join(ROOT, "output", "clean",
                               "burden_regional_v2_tidy.csv"))
obs = pd.concat([
    d[(d.measure == "Deaths") & (d.metric == "Rate") & (d.sex == "Both")
      & (d.age == "Age-standardized") & d.year.between(2017, 2023)][
        ["location", "year", "val"]]
    for d in (nat, reg)]).rename(columns={"val": "obs"})

m = hold.merge(obs, on=["location", "year"], validate="1:1")
assert len(m) == len(hold), (len(m), len(hold))
m["ape"] = (m.asmr_med - m.obs).abs() / m.obs * 100
m["covered"] = (m.obs >= m.asmr_lo) & (m.obs <= m.asmr_hi)
m["window"] = np.where(m.year <= 2019, "2017-2019", "2020-2023")

m.to_csv(os.path.join(OUT, "bapc_holdout_metrics.csv"), index=False)

lines = ["# BAPC hold-out 数字清单 (scripts/34+35, S10)",
         "",
         "拟合 1990-2016 预测 2017-2023; Global + 2023 死亡前 10 国; 模型设置与主分析一致",
         ""]
for w, g in m.groupby("window"):
    lines.append(f"## 窗口 {w}")
    lines.append(f"- MAPE 中位 {g.ape.median():.1f}% / 最大 {g.ape.max():.1f}%"
                 f" | 95% CrI 覆盖率 {100*g.covered.mean():.0f}%"
                 f" ({g.covered.sum()}/{len(g)})")
    gg = m[m.location == "Global"]
    lines.append("")
lines.append("## Global 逐年")
for _, r in m[m.location == "Global"].iterrows():
    lines.append(f"- {int(r.year)}: pred {r.asmr_med:.2f}"
                 f" ({r.asmr_lo:.2f}-{r.asmr_hi:.2f}) vs obs {r.obs:.2f}"
                 f" | APE {r.ape:.1f}% | {'覆盖' if r.covered else '未覆盖'}")
lines.append("")
lines.append("## 各实体分窗口 MAPE")
piv = m.pivot_table(index="location", columns="window", values="ape",
                    aggfunc="median").round(1)
cov = m.pivot_table(index="location", columns="window", values="covered",
                    aggfunc="mean").round(2)
for loc in piv.index:
    lines.append(f"- {loc}: 17-19 MAPE {piv.loc[loc,'2017-2019']}%"
                 f" (cov {cov.loc[loc,'2017-2019']:.0%}) | 20-23"
                 f" MAPE {piv.loc[loc,'2020-2023']}%"
                 f" (cov {cov.loc[loc,'2020-2023']:.0%})")

with open(os.path.join(OUT, "results_numbers_holdout.md"), "w",
          encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
