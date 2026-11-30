# -*- coding: utf-8 -*-
"""05_clean_national.py — 清洗 204 国补充下载 A/B，输出国家级 tidy 数据。

输入: date/*补充下载A*.csv (204国 All ages+ASR, 三性别, Deaths/DALYs/Incidence)
      date/*补充下载B*.csv (204国 18个5岁组, Both, Deaths)
输出: output/clean/burden_national_tidy.csv
      output/clean/deaths_national_age_tidy.csv
      output/clean/clean_national_log.txt
校验: cause 必须唯一为 Liver cancer due to hepatitis B;
      A 完整行数 204*34*27=187272; B 完整行数 204*34*18*2=249696;
      每组合 1990-2023 连续 34 年无缺口。
"""
import glob
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "date")
OUT = os.path.join(ROOT, "output", "clean")
os.makedirs(OUT, exist_ok=True)

MEASURE = {1: "Deaths", 2: "DALYs", 6: "Incidence"}
METRIC = {1: "Number", 3: "Rate"}
SEX = {1: "Male", 2: "Female", 3: "Both"}
CAUSE = "Liver cancer due to hepatitis B"

log = []


def load(pattern, label):
    files = sorted(glob.glob(os.path.join(DATA, pattern)))
    if not files:
        sys.exit(f"[FATAL] 未找到 {pattern}")
    log.append(f"{label} 文件: " + " | ".join(os.path.basename(f) for f in files))
    df = pd.concat(
        [pd.read_csv(f, encoding="utf-8-sig") for f in files], ignore_index=True
    ).drop_duplicates()
    causes = df["cause_name"].unique()
    if list(causes) != [CAUSE]:
        sys.exit(f"[FATAL] {label} cause 异常: {causes}")
    return df


def check_years(df, keys, label):
    chk = df.groupby(keys)["year"].agg(["count", "min", "max"]).reset_index()
    bad = chk[(chk["count"] != 34) | (chk["min"] != 1990) | (chk["max"] != 2023)]
    log.append(f"{label} 年份不完整组合数: {len(bad)}")
    if len(bad):
        log.append(bad.head(20).to_string())


def main():
    # ---- A: 全龄/年龄标化, 三性别, 三 measure ----
    a = load("*补充下载A*.csv", "A")
    tidy = pd.DataFrame({
        "location_id": a["location_id"],
        "location": a["location_name"],
        "measure": a["measure_id"].map(MEASURE),
        "metric": a["metric_id"].map(METRIC),
        "sex": a["sex_id"].map(SEX),
        "age": a["age_name"],
        "year": a["year"].astype(int),
        "val": a["val"], "lower": a["lower"], "upper": a["upper"],
    })
    for col in ["measure", "metric", "sex"]:
        if tidy[col].isna().any():
            sys.exit(f"[FATAL] A: {col} 出现未映射 id")
    n_loc = tidy["location"].nunique()
    log.append(f"A 行数: {len(tidy)} (预期 187272, {'OK' if len(tidy)==187272 else 'MISMATCH'})")
    log.append(f"A 国家数: {n_loc} (预期 204)")
    check_years(tidy, ["location", "measure", "metric", "sex", "age"], "A")
    # Age-standardized 只应有 Rate
    as_num = tidy[(tidy.age == "Age-standardized") & (tidy.metric == "Number")]
    log.append(f"A Age-standardized×Number 行数(应为0): {len(as_num)}")
    tidy.to_csv(os.path.join(OUT, "burden_national_tidy.csv"),
                index=False, encoding="utf-8")

    # ---- B: 5 岁组死亡, Both ----
    b = load("*补充下载B*.csv", "B")
    agedf = pd.DataFrame({
        "location_id": b["location_id"],
        "location": b["location_name"],
        "measure": b["measure_id"].map(MEASURE),
        "metric": b["metric_id"].map(METRIC),
        "sex": b["sex_id"].map(SEX),
        "age": b["age_name"],
        "year": b["year"].astype(int),
        "val": b["val"], "lower": b["lower"], "upper": b["upper"],
    })
    log.append(f"B 行数: {len(agedf)} (预期 249696, {'OK' if len(agedf)==249696 else 'MISMATCH'})")
    log.append(f"B 国家数: {agedf['location'].nunique()} (预期 204)")
    log.append(f"B 年龄组数: {agedf['age'].nunique()} (预期 18)")
    check_years(agedf, ["location", "age", "metric"], "B")
    agedf.to_csv(os.path.join(OUT, "deaths_national_age_tidy.csv"),
                 index=False, encoding="utf-8")

    # ---- A/B 国家集合一致性 ----
    only_a = sorted(set(tidy.location) - set(agedf.location))
    only_b = sorted(set(agedf.location) - set(tidy.location))
    log.append(f"仅在A中的国家: {only_a or '无'}; 仅在B中的国家: {only_b or '无'}")

    with open(os.path.join(OUT, "clean_national_log.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print(f"OK A_rows={len(tidy)} B_rows={len(agedf)} locs={n_loc}")
    print("\n".join(log))


if __name__ == "__main__":
    main()
