# -*- coding: utf-8 -*-
"""25_derive_std_weights.py — 从数据反解 GBD 标准人口权重 (18 个 10+ 年龄组)。

原理: 官方 ASR_t = Σ_a w_a · r_{a,t} (w 为 GBD 世界标准人口权重, 含 <10 岁组
但该组率≈0 故不显式出现; w 对 10+ 组的取值待解, 总和 <1)。
用 Global + 21 region + 5 SDI 共 27 实体 × 34 年 = 918 个方程,
对 18 个未知数做非负最小二乘, 并验证拟合残差与跨实体稳定性。

输出: output/clean/gbd_std_weights_10plus.csv
"""
import os

import numpy as np
import pandas as pd
from scipy.optimize import nnls

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "clean")

AGES = [f"{a}-{a+4} years" for a in range(10, 95, 5)] + ["95+ years"]

# 聚合级年龄别率
agg = pd.read_csv(os.path.join(ROOT, "date",
                               "IHME-GBD_2023_DATA-eb342066-1补充下载.csv"),
                  encoding="utf-8-sig")
rate = agg[agg.metric_name == "Rate"].pivot_table(
    index=["location_name", "year"], columns="age_name", values="val")

# 官方 ASR (Deaths, Both)
v2 = pd.read_csv(os.path.join(OUT, "burden_regional_v2_tidy.csv"))
asr = v2[(v2.measure == "Deaths") & (v2.metric == "Rate")
         & (v2.sex == "Both") & (v2.age == "Age-standardized")]
asr = asr.set_index(["location", "year"])["val"]

X, y = [], []
for (loc, yr), row in rate.iterrows():
    if (loc, yr) in asr.index:
        X.append(row[AGES].to_numpy())
        y.append(asr.loc[(loc, yr)])
X, y = np.array(X), np.array(y)
print(f"方程数: {len(y)} (预期 27×34=918)")

w, rnorm = nnls(X, y)
pred = X @ w
rel = np.abs(pred - y) / y
print(f"权重和(10+): {w.sum():.6f}")
print(f"拟合相对误差: 中位 {np.median(rel):.2e}, 最大 {rel.max():.2e}")

# 稳定性: 仅用 Global 34 年再解一次, 比较
gmask = [i for i, (loc, yr) in enumerate(
    rate.index[[((l, yy) in asr.index) for l, yy in rate.index]])
    ]  # 占位; 直接重建
Xg, yg = [], []
for (loc, yr), row in rate.iterrows():
    if loc == "Global" and (loc, yr) in asr.index:
        Xg.append(row[AGES].to_numpy())
        yg.append(asr.loc[(loc, yr)])
wg, _ = nnls(np.array(Xg), np.array(yg))
drift = np.abs(w - wg).max()
print(f"全样本 vs 仅Global 权重最大差: {drift:.2e}")

out = pd.DataFrame({"age": AGES, "weight": w, "weight_global_only": wg})
out.to_csv(os.path.join(OUT, "gbd_std_weights_10plus.csv"), index=False,
           encoding="utf-8-sig")
print(out.round(6).to_string(index=False))
