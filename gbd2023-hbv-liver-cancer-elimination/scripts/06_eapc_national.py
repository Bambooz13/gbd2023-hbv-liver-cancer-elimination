# -*- coding: utf-8 -*-
"""06_eapc_national.py — 204 国 EAPC 与 1990/2023 ASR 对照。

模型与 02_eapc.py 完全一致: ln(ASR) = a + b*year; EAPC = 100*(exp(b)-1)。
输入: output/clean/burden_national_tidy.csv
输出: output/tables/eapc_national.csv
      output/tables/asr_1990_2023_national.csv
"""
import os

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIDY = os.path.join(ROOT, "output", "clean", "burden_national_tidy.csv")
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
    assert (asr["val"] > 0).all(), "存在非正 ASR, log 变换前须人工核对"

    res = (asr.groupby(["measure", "location", "sex"])
              .apply(eapc, include_groups=False).reset_index())
    assert len(res) == 204 * 3 * 3, f"EAPC 行数异常: {len(res)}"
    res.to_csv(os.path.join(OUT, "eapc_national.csv"),
               index=False, encoding="utf-8")

    ends = asr[asr["year"].isin([1990, 2023])].pivot_table(
        index=["measure", "location", "sex"], columns="year",
        values=["val", "lower", "upper"])
    ends.columns = [f"{a}_{b}" for a, b in ends.columns]
    ends = ends.reset_index()
    ends["pct_change_1990_2023"] = 100 * (ends["val_2023"] / ends["val_1990"] - 1)
    ends.to_csv(os.path.join(OUT, "asr_1990_2023_national.csv"),
                index=False, encoding="utf-8")
    print(f"OK eapc_rows={len(res)}")


if __name__ == "__main__":
    main()
