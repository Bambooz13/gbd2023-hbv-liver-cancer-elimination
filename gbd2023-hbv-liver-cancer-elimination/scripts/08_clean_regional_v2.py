# -*- coding: utf-8 -*-
"""08_clean_regional_v2.py — 清洗区域级 v2（Both 口径）：21 region + Global + 5 SDI。

输入: date/IHME-GBD_2023_DATA-017a62d6-1补充下载 C.csv (Global+13 region, 三性别)
      date/IHME-GBD_2023_DATA-cf4eebc6-1补充下载c1.csv (8 region, 三性别)
      date/IHME-GBD_2023_DATA-5a2688d2-1补充下载C.csv (5 SDI quintile, 仅 Both; 其余组织分组丢弃)
输出: output/clean/burden_regional_v2_tidy.csv
      output/clean/clean_regional_v2_log.txt
交叉验证:
  1) Global Both 与旧 Global 文件(5b88e4a9, 中文界面)逐年逐 measure 对比;
  2) region 级 Male/Female ASR 与旧 burden_regional_tidy.csv 对比。
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "date")
OUT = os.path.join(ROOT, "output", "clean")

MEASURE = {1: "Deaths", 2: "DALYs", 6: "Incidence"}
METRIC = {1: "Number", 3: "Rate"}
SEX = {1: "Male", 2: "Female", 3: "Both"}
CAUSE = "Liver cancer due to hepatitis B"

GBD21 = [
    "Andean Latin America", "Australasia", "Caribbean", "Central Asia",
    "Central Europe", "Central Latin America", "Central Sub-Saharan Africa",
    "East Asia", "Eastern Europe", "Eastern Sub-Saharan Africa",
    "High-income Asia Pacific", "High-income North America",
    "North Africa and Middle East", "Oceania", "South Asia", "Southeast Asia",
    "Southern Latin America", "Southern Sub-Saharan Africa",
    "Tropical Latin America", "Western Europe", "Western Sub-Saharan Africa",
]
# region 层正确的 location_id（防 super-region 同名混入: South Asia 159≠158, NAME 138≠137）
REGION_ID = {
    "Andean Latin America": 120, "Australasia": 70, "Caribbean": 104,
    "Central Asia": 32, "Central Europe": 42, "Central Latin America": 124,
    "Central Sub-Saharan Africa": 167, "East Asia": 5, "Eastern Europe": 56,
    "Eastern Sub-Saharan Africa": 174, "High-income Asia Pacific": 65,
    "High-income North America": 100, "North Africa and Middle East": 138,
    "Oceania": 21, "South Asia": 159, "Southeast Asia": 9,
    "Southern Latin America": 96, "Southern Sub-Saharan Africa": 192,
    "Tropical Latin America": 134, "Western Europe": 73,
    "Western Sub-Saharan Africa": 199, "Global": 1,
    # SDI quintile id 以 a26430ff 下载实测为准
    "High SDI": 44635, "High-middle SDI": 44634, "Middle SDI": 44639,
    "Low-middle SDI": 44636, "Low SDI": 44637,
}
SDI5 = ["High SDI", "High-middle SDI", "Middle SDI", "Low-middle SDI", "Low SDI"]
KEEP = GBD21 + ["Global"] + SDI5

FILES = [
    "IHME-GBD_2023_DATA-017a62d6-1补充下载 C.csv",
    "IHME-GBD_2023_DATA-cf4eebc6-1补充下载c1.csv",
    "IHME-GBD_2023_DATA-a26430ff-1  5个SDI分析.csv",
]

log = []


def main():
    frames = []
    have_sdi = True
    for fn in FILES:
        p = os.path.join(DATA, fn)
        if not os.path.exists(p):
            if "SDI" in fn:
                have_sdi = False
                log.append(f"[WARN] SDI quintile 文件缺失 ({fn}), 本轮仅入库 Global+21 region")
                continue
            sys.exit(f"[FATAL] 缺文件 {fn}")
        df = pd.read_csv(p, encoding="utf-8-sig")
        if list(df["cause_name"].unique()) != [CAUSE]:
            sys.exit(f"[FATAL] {fn} cause 异常")
        frames.append(df)
        log.append(f"读入 {fn}: {len(df)} 行")
    raw = pd.concat(frames, ignore_index=True).drop_duplicates()

    keep = raw[raw["location_name"].isin(KEEP)].copy()
    dropped = sorted(set(raw["location_name"]) - set(KEEP))
    log.append(f"丢弃的非目标分组: {dropped}")

    # location_id 层级校验（SDI quintile id 先从数据反查后断言唯一）
    for name, grp in keep.groupby("location_name"):
        ids = grp["location_id"].unique()
        if len(ids) != 1:
            sys.exit(f"[FATAL] {name} 出现多个 location_id: {ids}")
        if name in REGION_ID and ids[0] != REGION_ID[name]:
            sys.exit(f"[FATAL] {name} id {ids[0]} ≠ 预期 {REGION_ID[name]} (层级错误)")

    tidy = pd.DataFrame({
        "location_id": keep["location_id"],
        "location": keep["location_name"],
        "measure": keep["measure_id"].map(MEASURE),
        "metric": keep["metric_id"].map(METRIC),
        "sex": keep["sex_id"].map(SEX),
        "age": keep["age_name"],
        "year": keep["year"].astype(int),
        "val": keep["val"], "lower": keep["lower"], "upper": keep["upper"],
    })

    # 完整性: Global+21 region+5 SDI 均为三性别 27 组合/年
    exp = (22 * 34 * 27) + (5 * 34 * 27 if have_sdi else 0)
    log.append(f"行数: {len(tidy)} (预期 {exp}, {'OK' if len(tidy)==exp else 'MISMATCH'})")
    chk = tidy.groupby(["location", "measure", "metric", "sex", "age"])["year"].agg(
        ["count", "min", "max"]).reset_index()
    bad = chk[(chk["count"] != 34) | (chk["min"] != 1990) | (chk["max"] != 2023)]
    log.append(f"年份不完整组合数: {len(bad)}")
    sdi_sex = sorted(tidy[tidy.location.isin(SDI5)]["sex"].unique())
    log.append(f"SDI quintile 性别覆盖: {sdi_sex} (预期仅 Both)")

    # ---- 交叉验证 1: Global Both vs 旧 Global(中文) ----
    old = pd.read_csv(os.path.join(OUT, "burden_regional_tidy.csv"))
    og = old[(old.location == "Global")]
    ng = tidy[tidy.location == "Global"]
    m = og.merge(ng, on=["measure", "metric", "sex", "age", "year"],
                 suffixes=("_old", "_new"))
    m = m[m.metric.isin(["Number", "Rate"])]
    reldiff = (m["val_new"] - m["val_old"]).abs() / m["val_old"].abs().clip(lower=1e-12)
    log.append(f"交叉验证 Global 新旧配对 {len(m)} 行, 最大相对差 {reldiff.max():.2e}")
    if reldiff.max() > 1e-9:
        log.append("[WARN] Global 新旧不一致, 须人工核查!")

    # ---- 交叉验证 2: region Male/Female vs 旧区域文件 ----
    orr = old[old.location.isin(GBD21)]
    nrr = tidy[tidy.location.isin(GBD21) & tidy.sex.isin(["Male", "Female"])]
    m2 = orr.merge(nrr, on=["location", "measure", "metric", "sex", "age", "year"],
                   suffixes=("_old", "_new"))
    rd2 = (m2["val_new"] - m2["val_old"]).abs() / m2["val_old"].abs().clip(lower=1e-12)
    log.append(f"交叉验证 region 男/女 新旧配对 {len(m2)} 行, 最大相对差 {rd2.max():.2e}")
    if rd2.max() > 1e-9:
        log.append("[WARN] region 新旧不一致, 须人工核查!")

    tidy.to_csv(os.path.join(OUT, "burden_regional_v2_tidy.csv"),
                index=False, encoding="utf-8")
    with open(os.path.join(OUT, "clean_regional_v2_log.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print("\n".join(log))
    print(f"OK rows={len(tidy)}")


if __name__ == "__main__":
    main()
