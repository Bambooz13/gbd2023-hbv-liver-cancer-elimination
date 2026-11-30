# -*- coding: utf-8 -*-
"""21_inequality.py — 跨国健康不平等: SII + 集中指数 (1990 vs 2023)。

按 GBD 健康不平等标准做法:
  - 204 国按当年 SDI 升序排列, 以人口累计份额中点为相对位置 rank∈(0,1);
  - SII: 指标(ASMR/ASIR/ASDR, Both) 对 rank 的人口加权 OLS 斜率
    = SDI 谱两端的绝对差 (per 100,000); CI 用加权 OLS 的稳健(HC1) SE;
  - 集中指数 CI_c: 人口加权集中曲线下面积法
    CI_c = 1 - 2∫L(p)dp (梯形法); 负值 = 负担集中于低 SDI 端。
人口 = All ages Number/Rate × 1e5 (A 文件反推, 全人群含 <10 岁)。

输出: output/tables/inequality_sii_ci.csv
      output/tables/inequality_country_detail.csv (画图用)
"""
import os

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "tables")

nat = pd.read_csv(os.path.join(ROOT, "output", "clean",
                               "burden_national_tidy.csv"))
sdi = pd.read_csv(os.path.join(ROOT, "date",
                               "IHME_GBD_2023_SDI_1950_2023_Y2025M10D12.csv"),
                  encoding="utf-8-sig")
sdi = sdi[sdi.year_id.isin([1990, 2023])][
    ["location_id", "year_id", "mean_value"]].rename(
        columns={"year_id": "year", "mean_value": "sdi"})


def build(measure, year):
    """返回 DataFrame: location, pop, rate(ASR), sdi — 204 行。"""
    n = nat[(nat.measure == measure) & (nat.metric == "Number")
            & (nat.sex == "Both") & (nat.age == "All ages")
            & (nat.year == year)][["location_id", "location", "val"]]
    r = nat[(nat.measure == measure) & (nat.metric == "Rate")
            & (nat.sex == "Both") & (nat.age == "All ages")
            & (nat.year == year)][["location_id", "val"]]
    a = nat[(nat.measure == measure) & (nat.metric == "Rate")
            & (nat.sex == "Both") & (nat.age == "Age-standardized")
            & (nat.year == year)][["location_id", "val"]]
    df = n.merge(r, on="location_id", suffixes=("_num", "_crude")).merge(
        a.rename(columns={"val": "asr"}), on="location_id").merge(
        sdi[sdi.year == year][["location_id", "sdi"]], on="location_id")
    df["pop"] = df["val_num"] / df["val_crude"] * 1e5
    assert len(df) == 204, (measure, year, len(df))
    return df


def sii_ci(df):
    """返回 (SII, SII_lo, SII_hi, CI_c)。按 SDI 升序, 人口加权。"""
    d = df.sort_values("sdi").reset_index(drop=True)
    w = d["pop"].to_numpy()
    share = w / w.sum()
    cum = np.cumsum(share)
    rank = cum - share / 2          # 人口累计中点
    y = d["asr"].to_numpy()

    X = sm.add_constant(rank)
    fit = sm.WLS(y, X, weights=w).fit(cov_type="HC1")
    sii = fit.params[1]
    lo, hi = fit.conf_int()[1]

    # 集中指数: 集中曲线 L(p) = 累计负担份额 vs 累计人口份额
    burden = y * w                   # 国家级总负担(率×人口, 比例即可)
    bshare = np.cumsum(burden) / burden.sum()
    p = np.concatenate([[0], cum])
    L = np.concatenate([[0], bshare])
    auc = np.trapezoid(L, p)
    ci_c = 1 - 2 * auc
    return sii, lo, hi, ci_c


rows, detail = [], []
for m in ["Deaths", "Incidence", "DALYs"]:
    for y in [1990, 2023]:
        df = build(m, y)
        s, lo, hi, c = sii_ci(df)
        rows.append({"measure": m, "year": y, "SII": s, "SII_lo": lo,
                     "SII_hi": hi, "concentration_index": c})
        d = df.sort_values("sdi").reset_index(drop=True)
        share = d["pop"] / d["pop"].sum()
        d["rank"] = np.cumsum(share) - share / 2
        d["measure"], d["year"] = m, y
        detail.append(d[["measure", "year", "location", "sdi", "pop",
                         "asr", "rank"]])

res = pd.DataFrame(rows)
res.to_csv(os.path.join(OUT, "inequality_sii_ci.csv"), index=False,
           encoding="utf-8-sig")
pd.concat(detail).to_csv(os.path.join(OUT, "inequality_country_detail.csv"),
                         index=False, encoding="utf-8-sig")
print(res.round(3).to_string(index=False))
print("OK")
