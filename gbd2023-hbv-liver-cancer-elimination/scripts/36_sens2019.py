# -*- coding: utf-8 -*-
"""36_sens2019.py — S11: 1990-2019 敏感性分析 (排除 COVID 端点效应)。

A) EAPC 1990-2019 (Deaths/Both, Global + 21 region): ln(ASR)=a+b*year
B) Das Gupta 三因素分解 1990->2019 (Global + 21 region + 5 SDI, 聚合级 eb342066)

交叉验证: 本脚本的 Das Gupta 实现先用 1990->2023 端点重算一遍, 与
decomposition_1990_2023.csv (15 号脚本) 对比, 最大相对差须 < 1e-9, 否则退出。

输出: output/tables/sens2019_eapc.csv
      output/tables/sens2019_decomposition.csv
      output/tables/results_numbers_sens2019.md  (稿件数字清单)
"""
import os

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "tables")
AGES = [f"{a}-{a+4} years" for a in range(10, 95, 5)] + ["95+ years"]

NINE = ["Australasia", "Southern Latin America", "High-income North America",
        "Andean Latin America", "South Asia", "Western Europe",
        "Eastern Europe", "Southern Sub-Saharan Africa",
        "Tropical Latin America"]

# ---------- A) EAPC 1990-2019 ----------
tidy = pd.read_csv(os.path.join(ROOT, "output", "clean",
                                "burden_regional_v2_tidy.csv"))
asr = tidy[(tidy.measure == "Deaths") & (tidy.metric == "Rate")
           & (tidy.age == "Age-standardized") & (tidy.sex == "Both")
           & (tidy.year <= 2019)]

rows = []
for loc, g in asr.groupby("location"):
    g = g.sort_values("year")
    y = np.log(g["val"].to_numpy())
    X = sm.add_constant(g["year"].to_numpy().astype(float))
    fit = sm.OLS(y, X).fit()
    b = fit.params[1]
    lo, hi = fit.conf_int(alpha=0.05)[1]
    rows.append({"location": loc,
                 "EAPC": 100 * (np.exp(b) - 1),
                 "EAPC_lo": 100 * (np.exp(lo) - 1),
                 "EAPC_hi": 100 * (np.exp(hi) - 1),
                 "n_years": len(g)})
e19 = pd.DataFrame(rows)
e19["sig"] = np.where(e19.EAPC_hi < 0, "down",
                      np.where(e19.EAPC_lo > 0, "up", "ns"))
e19.to_csv(os.path.join(OUT, "sens2019_eapc.csv"), index=False)

# 全序列口径对照 (已有表)
efull = pd.read_csv(os.path.join(OUT, "eapc_regional_v2.csv"))
efull = efull[(efull.measure == "Deaths") & (efull.sex == "Both")]
efull["sig"] = np.where(efull.EAPC_hi < 0, "down",
                        np.where(efull.EAPC_lo > 0, "up", "ns"))

# ---------- B) Das Gupta (聚合级) ----------
agg = pd.read_csv(os.path.join(ROOT, "date",
                               "IHME-GBD_2023_DATA-eb342066-1补充下载.csv"),
                  encoding="utf-8-sig")
agg = agg[agg.age_name.isin(AGES)]
num = agg[agg.metric_name == "Number"].pivot_table(
    index=["location_name", "year"], columns="age_name", values="val")
rate = agg[agg.metric_name == "Rate"].pivot_table(
    index=["location_name", "year"], columns="age_name", values="val")
pop = num / rate * 1e5


def dasgupta(loc, y0, y1):
    """返回 (deaths0, deaths1, pop_eff, age_eff, rate_eff) 绝对量。"""
    n0 = pop.loc[(loc, y0), AGES].to_numpy()
    n1 = pop.loc[(loc, y1), AGES].to_numpy()
    r0 = rate.loc[(loc, y0), AGES].to_numpy() / 1e5
    r1 = rate.loc[(loc, y1), AGES].to_numpy() / 1e5
    P0, P1 = n0.sum(), n1.sum()
    c0, c1 = n0 / P0, n1 / P1
    D0, D1 = (n0 * r0).sum(), (n1 * r1).sum()

    def D(P, c, r):
        return P * (c * r).sum()

    # Das Gupta 三因素标准化 (同类组合 1/3, 混合 1/6)
    pop_eff = ((D(P1, c0, r0) - D(P0, c0, r0)) / 3
               + (D(P1, c1, r1) - D(P0, c1, r1)) / 3
               + (D(P1, c0, r1) - D(P0, c0, r1)) / 6
               + (D(P1, c1, r0) - D(P0, c1, r0)) / 6)
    age_eff = ((D(P0, c1, r0) - D(P0, c0, r0)) / 3
               + (D(P1, c1, r1) - D(P1, c0, r1)) / 3
               + (D(P0, c1, r1) - D(P0, c0, r1)) / 6
               + (D(P1, c1, r0) - D(P1, c0, r0)) / 6)
    rate_eff = ((D(P0, c0, r1) - D(P0, c0, r0)) / 3
                + (D(P1, c1, r1) - D(P1, c1, r0)) / 3
                + (D(P0, c1, r1) - D(P0, c1, r0)) / 6
                + (D(P1, c0, r1) - D(P1, c0, r0)) / 6)
    assert abs((pop_eff + age_eff + rate_eff) - (D1 - D0)) < 1e-6 * max(D1, 1)
    return D0, D1, pop_eff, age_eff, rate_eff


locs = sorted(set(num.index.get_level_values(0)))

# ---- 交叉验证: 1990->2023 vs 15 号脚本输出 ----
ref = pd.read_csv(os.path.join(OUT, "decomposition_1990_2023.csv"))
ref_agg = ref[ref.source != "national"] if "source" in ref.columns else ref
maxrel = 0.0
for loc in locs:
    rr = ref_agg[ref_agg.location == loc]
    if rr.empty:
        continue
    D0, D1, pe, ae, re_ = dasgupta(loc, 1990, 2023)
    for col, mine in (("pop_growth", pe), ("ageing", ae),
                      ("epi_change", re_)):
        official = float(rr.iloc[0][col])
        rel = abs(mine - official) / max(abs(official), 1e-9)
        maxrel = max(maxrel, rel)
if maxrel > 1e-9:
    raise SystemExit(f"cross-validation FAILED: max rel diff {maxrel:.3e}")
print(f"cross-validation vs 15号脚本: max rel diff {maxrel:.3e} OK")

# ---- 正式 1990->2019 ----
rows = []
for loc in locs:
    D0, D1, pe, ae, re_ = dasgupta(loc, 1990, 2019)
    rows.append({"location": loc, "deaths_1990": D0, "deaths_2019": D1,
                 "pop_growth_pct": 100 * pe / D0,
                 "ageing_pct": 100 * ae / D0,
                 "epi_change_pct": 100 * re_ / D0,
                 "total_change_pct": 100 * (D1 - D0) / D0})
d19 = pd.DataFrame(rows)
d19.to_csv(os.path.join(OUT, "sens2019_decomposition.csv"), index=False)

# ---------- 数字清单 ----------
g = d19[d19.location == "Global"].iloc[0]
pos19 = d19[(d19.epi_change_pct > 0)
            & (~d19.location.str.contains("SDI|Global"))]
lines = [
    "# 1990-2019 敏感性数字清单 (scripts/36_sens2019.py, S11)",
    "",
    "## Das Gupta 1990->2019 (Global)",
    f"- Global: total {g.total_change_pct:+.1f}% = pop {g.pop_growth_pct:+.1f}%"
    f" + ageing {g.ageing_pct:+.1f}% + epi {g.epi_change_pct:+.1f}%",
    "",
    "## 流行病学分量为正的区域 (1990->2019 口径)",
]
for _, r in pos19.sort_values("epi_change_pct",
                              ascending=False).iterrows():
    tag = " [九区之一]" if r.location in NINE else " [新进]"
    lines.append(f"- {r.location}: epi {r.epi_change_pct:+.1f}%"
                 f" (net {r.total_change_pct:+.1f}%){tag}")
dropped = [x for x in NINE
           if x not in set(pos19.location)]
lines += ["", f"## 2023 口径九区中在 2019 口径下转负的: {dropped or '无'}", ""]

lines += ["## EAPC 1990-2019 vs 1990-2023 (Deaths/Both, 显著性分类)", ""]
cmp = e19.merge(efull[["location", "EAPC", "sig"]], on="location",
                suffixes=("_19", "_full"))
chg = cmp[cmp.sig_19 != cmp.sig_full]
lines.append(f"- 分类变化的区域数: {len(chg)} / {len(cmp)}")
for _, r in chg.iterrows():
    lines.append(f"  - {r.location}: full={r.sig_full}"
                 f" ({r.EAPC_full:+.2f}) -> 2019={r.sig_19} ({r.EAPC_19:+.2f})")
up19 = sorted(e19[e19.sig == 'up'].location)
lines.append(f"- 2019 口径显著上升区域 ({len(up19)}): {', '.join(up19)}")

with open(os.path.join(OUT, "results_numbers_sens2019.md"), "w",
          encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")
print("WROTE sens2019_eapc / sens2019_decomposition / results_numbers_sens2019")
print("\n".join(lines))
