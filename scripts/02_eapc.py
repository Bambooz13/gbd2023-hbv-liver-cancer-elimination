# -*- coding: utf-8 -*-
"""02_eapc.py — 区域级 EAPC（estimated annual percentage change）。

模型: ln(ASR) = a + b*year + e;  EAPC = 100*(exp(b)-1), 95%CI 由 b 的 CI 变换。
输入: output/clean/burden_regional_tidy.csv
输出: output/tables/eapc_regional.csv
      output/tables/asr_1990_2023_regional.csv (首末年 ASR 对照)
"""
import os

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIDY = os.path.join(ROOT, "output", "clean", "burden_regional_tidy.csv")
OUT = os.path.join(ROOT, "output", "tables")
os.makedirs(OUT, exist_ok=True)


def eapc(g):
    y = np.log(g["val"].to_numpy())
    X = sm.add_constant(g["year"].to_numpy().astype(float))
    fit = sm.OLS(y, X).fit()
    b = fit.params[1]
    lo, hi = fit.conf_int(alpha=0.05)[1]
    return pd.Series({
        "EAPC": 100 * (np.exp(b) - 1),
        "EAPC_lo": 100 * (np.exp(lo) - 1),
        "EAPC_hi": 100 * (np.exp(hi) - 1),
        "n_years": len(g),
    })


def main():
    df = pd.read_csv(TIDY)
    asr = df[(df["age"] == "Age-standardized") & (df["metric"] == "Rate")]

    res = (asr.groupby(["measure", "location", "sex"])
              .apply(eapc, include_groups=False).reset_index())
    res.to_csv(os.path.join(OUT, "eapc_regional.csv"),
               index=False, encoding="utf-8")

    ends = asr[asr["year"].isin([1990, 2023])].pivot_table(
        index=["measure", "location", "sex"], columns="year",
        values=["val", "lower", "upper"])
    ends.columns = [f"{a}_{b}" for a, b in ends.columns]
    ends = ends.reset_index()
    ends["pct_change_1990_2023"] = 100 * (ends["val_2023"] / ends["val_1990"] - 1)
    ends.to_csv(os.path.join(OUT, "asr_1990_2023_regional.csv"),
                index=False, encoding="utf-8")
    print(f"OK eapc_rows={len(res)}")


if __name__ == "__main__":
    main()
