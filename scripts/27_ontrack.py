# -*- coding: utf-8 -*-
"""27_ontrack.py — WHO 2030 消除目标对标 (核心创新)。

目标: GHSS 2022-2030 乙肝死亡较 2015 下降 65% → 2030 目标 ASMR = 官方 2015 ASMR × 0.35。
判定 (用 BAPC 预测的 2030 ASMR 后验分布):
  on-track:        中位数 ≤ 目标
  possibly:        中位数 > 目标 但 2.5% 分位 ≤ 目标
  off-track:       2.5% 分位 > 目标
附: 2030 相对 2015 的预测降幅 pct_red_2030。

稳定性门槛 (小国 BAPC 退化保护):
  BAPC 判定仅用于 总死亡(1990-2023) ≥ 100 且 CrI 有限 且
  预测2030/官方2023 ∈ [1/4, 4] (7 年 ±22%/年已远超历史极值) 的实体;
  其余回退为官方 ASMR 2009-2023 对数线性回归外推 (95% PI 同三级判定),
  method 列标注 BAPC / log-linear。
用法: python 27_ontrack.py <bapc_csv_pattern前缀> <输出后缀>
  默认主分析: bapc_main → ontrack_main.csv
输出: output/tables/ontrack_<suffix>.csv + 控制台摘要
"""
import glob
import os
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "output", "tables")
prefix = sys.argv[1] if len(sys.argv) > 1 else "bapc_main"
suffix = sys.argv[2] if len(sys.argv) > 2 else "main"
fb_end = int(sys.argv[3]) if len(sys.argv) > 3 else 2023  # 回退回归窗末年

files = sorted(glob.glob(os.path.join(T, f"{prefix}_*.csv")))
assert files, f"未找到 {prefix}_*.csv"
b = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
n_loc = b.location.nunique()
print(f"BAPC 结果: {len(files)} 片, {n_loc} 实体")
assert n_loc == 231, f"实体数 {n_loc} ≠ 231"

# 官方 2015 ASMR
nat = pd.read_csv(os.path.join(ROOT, "output", "clean",
                               "burden_national_tidy.csv"))
reg = pd.read_csv(os.path.join(ROOT, "output", "clean",
                               "burden_regional_v2_tidy.csv"))
off15 = pd.concat([
    nat[(nat.measure == "Deaths") & (nat.metric == "Rate")
        & (nat.sex == "Both") & (nat.age == "Age-standardized")
        & (nat.year == 2015)][["location", "val"]],
    reg[(reg.measure == "Deaths") & (reg.metric == "Rate")
        & (reg.sex == "Both") & (reg.age == "Age-standardized")
        & (reg.year == 2015)][["location", "val"]],
]).rename(columns={"val": "asmr2015_official"})

# ---- 稳定性门槛与回退 ----
din = pd.read_csv(os.path.join(ROOT, "output", "clean",
                               "bapc_input_deaths.csv"))
tot = din.groupby("location")["deaths"].sum().rename("total_deaths")
asr_all = pd.concat([
    nat[(nat.measure == "Deaths") & (nat.metric == "Rate")
        & (nat.sex == "Both") & (nat.age == "Age-standardized")][
        ["location", "year", "val"]],
    reg[(reg.measure == "Deaths") & (reg.metric == "Rate")
        & (reg.sex == "Both") & (reg.age == "Age-standardized")][
        ["location", "year", "val"]]])
off23 = asr_all[asr_all.year == 2023].set_index("location")["val"]

p30 = b[b.year == 2030]
df = p30.merge(off15, on="location").merge(tot, on="location")
assert len(df) == 231
df["target2030"] = df.asmr2015_official * 0.35
df["ratio23"] = df.asmr_med / df.location.map(off23)
# 校准: BAPC 拟合 2015 vs 官方 2015, 相对差 >25% 视为模型失效
f15 = b[b.year == 2015].set_index("location")["asmr_med"]
df["calib15"] = (df.location.map(f15) - df.asmr2015_official).abs() / \
    df.asmr2015_official
df["unstable"] = ((df.total_deaths < 100)
                  | ~np.isfinite(df.asmr_hi) | ~np.isfinite(df.asmr_lo)
                  | (df.ratio23 > 4) | (df.ratio23 < 0.25)
                  | (df.calib15 > 0.25))
print(f"BAPC 不稳定回退实体数: {df.unstable.sum()}")

# 校准检查 (仅 BAPC 保留实体): 拟合 2015 vs 官方 2015
fit15 = b[b.year == 2015][["location", "asmr_med"]].rename(
    columns={"asmr_med": "asmr2015_bapc"})
chk = off15.merge(fit15, on="location").merge(
    df[["location", "unstable"]], on="location")
chk = chk[~chk.unstable]
chk["rel"] = (chk.asmr2015_bapc - chk.asmr2015_official).abs() / \
    chk.asmr2015_official
print(f"2015 拟合校准(BAPC 保留 {len(chk)} 实体): "
      f"中位相对差 {chk.rel.median():.2%}, 最大 {chk.rel.max():.2%} "
      f"({chk.loc[chk.rel.idxmax(), 'location']})")

# 回退: 官方 ASMR (fb_end-14 … fb_end) 对数线性 → 2030 点预测 + 95% PI
for i, r in df[df.unstable].iterrows():
    g = asr_all[(asr_all.location == r.location)
                & (asr_all.year >= fb_end - 14)
                & (asr_all.year <= fb_end)].sort_values("year")
    assert len(g) == 15 and (g.val > 0).all(), r.location
    X = sm.add_constant(g.year.to_numpy(dtype=float))
    fit = sm.OLS(np.log(g.val.to_numpy()), X).fit()
    pr = fit.get_prediction([1.0, 2030.0]).summary_frame(alpha=0.05)
    df.loc[i, "asmr_med"] = float(np.exp(pr["mean"].iloc[0]))
    df.loc[i, "asmr_lo"] = float(np.exp(pr["obs_ci_lower"].iloc[0]))
    df.loc[i, "asmr_hi"] = float(np.exp(pr["obs_ci_upper"].iloc[0]))
    df.loc[i, ["deaths_med", "deaths_lo", "deaths_hi"]] = np.nan
df["method"] = np.where(df.unstable, "log-linear", "BAPC")
df["pct_red_2030"] = 100 * (1 - df.asmr_med / df.asmr2015_official)


def classify(r):
    if r.asmr_med <= r.target2030:
        return "on-track"
    if r.asmr_lo <= r.target2030:
        return "possibly on-track"
    return "off-track"


df["status"] = df.apply(classify, axis=1)
df = df.sort_values("pct_red_2030", ascending=False)
df.to_csv(os.path.join(T, f"ontrack_{suffix}.csv"), index=False,
          encoding="utf-8-sig")

AGG = set(reg.location.unique())
cty = df[~df.location.isin(AGG)]
print(f"\n== 204 国判定 ({suffix}) ==")
print(cty.status.value_counts().to_string())
print("\non-track 国家:")
for _, r in cty[cty.status == "on-track"].iterrows():
    print(f"  {r.location}: 2030 {r.asmr_med:.2f} "
          f"({r.asmr_lo:.2f}-{r.asmr_hi:.2f}) vs 目标 {r.target2030:.2f} "
          f"[降 {r.pct_red_2030:.0f}%]")
print("\npossibly on-track 国家:")
for _, r in cty[cty.status == "possibly on-track"].iterrows():
    print(f"  {r.location}: 2030 {r.asmr_med:.2f} "
          f"({r.asmr_lo:.2f}-{r.asmr_hi:.2f}) vs 目标 {r.target2030:.2f}")
g = df[df.location == "Global"].iloc[0]
print(f"\nGlobal: 2030 {g.asmr_med:.2f} ({g.asmr_lo:.2f}-{g.asmr_hi:.2f}) "
      f"vs 目标 {g.target2030:.2f}; 2015→2030 变化 {-g.pct_red_2030:+.1f}% "
      f"(负=上升); 状态 {g.status}")
print("\n== 区域/SDI ==")
for _, r in df[df.location.isin(AGG) & (df.location != "Global")].iterrows():
    print(f"  {r.location}: {r.status} (降 {r.pct_red_2030:.0f}%)")
