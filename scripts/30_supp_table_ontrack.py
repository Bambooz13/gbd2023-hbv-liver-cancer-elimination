# -*- coding: utf-8 -*-
"""30_supp_table_ontrack.py — 补充表: 204 国 2030 预测与 on/off-track 判定。

主分析 + 敏感性并排, 投稿可直接用。
输出: output/tables/supp_table_ontrack_204.csv
"""
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "output", "tables")

m = pd.read_csv(os.path.join(T, "ontrack_main.csv"))
p = pd.read_csv(os.path.join(T, "ontrack_pre19.csv"))
reg = pd.read_csv(os.path.join(ROOT, "output", "clean",
                               "burden_regional_v2_tidy.csv"))
AGG = set(reg.location.unique())


def fmt(df, tag):
    d = df[~df.location.isin(AGG)].copy()
    d[f"ASMR 2030, {tag} (95% CrI/PI)"] = d.apply(
        lambda r: f"{r.asmr_med:.2f} ({r.asmr_lo:.2f}–{r.asmr_hi:.2f})",
        axis=1)
    d[f"Reduction vs 2015, {tag} (%)"] = d.pct_red_2030.round(1)
    d[f"Status, {tag}"] = d.status
    d[f"Method, {tag}"] = d.method
    return d[["location", f"ASMR 2030, {tag} (95% CrI/PI)",
              f"Reduction vs 2015, {tag} (%)", f"Status, {tag}",
              f"Method, {tag}"]]


base = m[~m.location.isin(AGG)][
    ["location", "asmr2015_official", "target2030"]].copy()
base["ASMR 2015 (official)"] = base.asmr2015_official.round(2)
base["Target 2030"] = base.target2030.round(2)
out = (base[["location", "ASMR 2015 (official)", "Target 2030"]]
       .merge(fmt(m, "primary"), on="location")
       .merge(fmt(p, "pre-pandemic"), on="location")
       .rename(columns={"location": "Country"})
       .sort_values("Country"))
assert len(out) == 204
out.to_csv(os.path.join(T, "supp_table_ontrack_204.csv"), index=False,
           encoding="utf-8-sig")
print(f"OK rows={len(out)}")
