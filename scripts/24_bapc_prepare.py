# -*- coding: utf-8 -*-
"""24_bapc_prepare.py — 为 BAPC 预测准备输入 (R 侧读取)。

实体: Global + 21 region + 5 SDI (聚合级官方数据 eb342066)
      + 204 国 (deaths_national_age_tidy)。
每实体输出 18 年龄组 × 34 历史年 (1990-2023) 死亡数与人口,
并用对数线性外推 (2011-2023 窗口) 生成 2024-2030 各年龄组人口。
外推诊断: 对 2017-2023 做留出验证 (用 2004-2016 拟合), 记录 MAPE。

输出: output/clean/bapc_input_deaths.csv (location, age, year, deaths)
      output/clean/bapc_input_pop.csv    (location, age, year, pop; 1990-2030)
      output/clean/bapc_pop_holdout_mape.csv
"""
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "clean")

AGES = [f"{a}-{a+4} years" for a in range(10, 95, 5)] + ["95+ years"]


def load_aggregate():
    df = pd.read_csv(
        os.path.join(ROOT, "date",
                     "IHME-GBD_2023_DATA-eb342066-1补充下载.csv"),
        encoding="utf-8-sig")
    piv = df.pivot_table(index=["location_name", "age_name", "year"],
                         columns="metric_name", values="val").reset_index()
    piv.columns.name = None
    piv = piv.rename(columns={"location_name": "location",
                              "age_name": "age"})
    piv["pop"] = piv["Number"] / piv["Rate"] * 1e5
    return piv[["location", "age", "year", "Number", "pop"]]


def load_national():
    df = pd.read_csv(os.path.join(OUT, "deaths_national_age_tidy.csv"))
    piv = df.pivot_table(index=["location", "age", "year"],
                         columns="metric", values="val").reset_index()
    piv.columns.name = None
    piv["pop"] = piv["Number"] / piv["Rate"] * 1e5
    return piv[["location", "age", "year", "Number", "pop"]]


def loglin_extrap(years, pops, fit_from, fit_to, pred_years):
    """对数线性外推人口。"""
    m = (years >= fit_from) & (years <= fit_to)
    x, y = years[m], np.log(pops[m])
    b, a = np.polyfit(x, y, 1)
    return np.exp(a + b * np.array(pred_years))


def main():
    agg = load_aggregate()
    nat = load_national()
    alld = pd.concat([agg, nat], ignore_index=True)

    deaths_rows, pop_rows, mape_rows = [], [], []
    for (loc, age), g in alld.groupby(["location", "age"]):
        g = g.sort_values("year")
        yrs = g["year"].to_numpy()
        pops = g["pop"].to_numpy()
        assert len(g) == 34 and yrs[0] == 1990 and yrs[-1] == 2023, (loc, age)

        for _, r in g.iterrows():
            deaths_rows.append((loc, age, int(r.year), r.Number))
            pop_rows.append((loc, age, int(r.year), r["pop"]))

        # 2024-2030 人口外推 (2011-2023 窗口)
        fut = loglin_extrap(yrs, pops, 2011, 2023, range(2024, 2031))
        for y, p in zip(range(2024, 2031), fut):
            pop_rows.append((loc, age, y, p))

        # 留出验证: 2004-2016 拟合 → 预测 2017-2023
        pred = loglin_extrap(yrs, pops, 2004, 2016, range(2017, 2024))
        actual = pops[(yrs >= 2017) & (yrs <= 2023)]
        mape = float(np.mean(np.abs(pred - actual) / actual)) * 100
        mape_rows.append((loc, age, mape))

    pd.DataFrame(deaths_rows,
                 columns=["location", "age", "year", "deaths"]).to_csv(
        os.path.join(OUT, "bapc_input_deaths.csv"), index=False,
        encoding="utf-8-sig")
    pd.DataFrame(pop_rows,
                 columns=["location", "age", "year", "pop"]).to_csv(
        os.path.join(OUT, "bapc_input_pop.csv"), index=False,
        encoding="utf-8-sig")
    mp = pd.DataFrame(mape_rows, columns=["location", "age", "mape_pct"])
    mp.to_csv(os.path.join(OUT, "bapc_pop_holdout_mape.csv"), index=False,
              encoding="utf-8-sig")

    n_loc = alld["location"].nunique()
    print(f"OK locations={n_loc} (预期 231)")
    print(f"人口留出验证 MAPE: 中位 {mp.mape_pct.median():.2f}%, "
          f"P90 {mp.mape_pct.quantile(0.9):.2f}%, 最大 {mp.mape_pct.max():.2f}%")
    worst = mp.sort_values("mape_pct", ascending=False).head(5)
    print(worst.to_string(index=False))


if __name__ == "__main__":
    main()
