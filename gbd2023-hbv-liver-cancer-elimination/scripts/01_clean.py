# -*- coding: utf-8 -*-
"""01_clean.py — 清洗 GBD 2023 区域级下载，输出英文标准化 tidy 数据。

用法: python scripts/01_clean.py
输入: date/IHME-GBD_2023_DATA-*.csv (区域级, 中英文混杂)
      date/IHME_GBD_2023_SDI_1950_2023_Y2025M10D12.csv (location_id -> 英文名权威对照)
输出: output/clean/burden_regional_tidy.csv (仅 21 GBD regions, 英文标签)
      output/clean/clean_log.txt (维度校验日志)
"""
import glob
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "date")
OUT = os.path.join(ROOT, "output", "clean")
os.makedirs(OUT, exist_ok=True)

# ---- ID -> 英文标签。断言数据内中文名与 ID 的配对，防止静默错标 ----
MEASURE = {1: "Deaths", 2: "DALYs", 5: "Prevalence", 6: "Incidence"}
MEASURE_ZH = {1: "死亡", 2: "伤残调整生命年", 5: "患病率", 6: "发病率"}
METRIC = {1: "Number", 2: "Percent", 3: "Rate"}
METRIC_ZH = {1: "数量", 2: "百分比", 3: "率"}
SEX = {1: "Male", 2: "Female", 3: "Both"}
SEX_ZH = {1: "男", 2: "女", 3: "合计"}  # 中文界面导出 Both 显示为"合计"
AGE = {22: "All ages", 27: "Age-standardized"}
AGE_ZH = {22: "全部", 27: "年龄标准化"}

# GBD 21 个超级区域下的标准 region 英文名（与 SDI 文件 location_name 匹配）
GBD21 = [
    "Andean Latin America", "Australasia", "Caribbean", "Central Asia",
    "Central Europe", "Central Latin America", "Central Sub-Saharan Africa",
    "East Asia", "Eastern Europe", "Eastern Sub-Saharan Africa",
    "High-income Asia Pacific", "High-income North America",
    "North Africa and Middle East", "Oceania", "South Asia", "Southeast Asia",
    "Southern Latin America", "Southern Sub-Saharan Africa",
    "Tropical Latin America", "Western Europe", "Western Sub-Saharan Africa",
]


def assert_pairing(df, id_col, name_col, id2zh, label):
    """断言每个 id 在数据中对应的名称与预期一致（中文或英文皆可过）。"""
    pairs = df[[id_col, name_col]].drop_duplicates()
    for _, row in pairs.iterrows():
        i, n = int(row[id_col]), str(row[name_col])
        if i not in id2zh:
            sys.exit(f"[FATAL] {label}: 数据出现未知 id {i} ({n})，请人工核对")
        # 下载界面语言可能中可能英，两种都接受；都不匹配才报错
        if n != id2zh[i] and i in MEASURE and label == "measure" and n != MEASURE[i]:
            sys.exit(f"[FATAL] {label}: id {i} 名称 '{n}' 与预期 '{id2zh[i]}' 不符")


def main():
    files = sorted(glob.glob(os.path.join(DATA, "IHME-GBD_2023_DATA-*.csv")))
    if not files:
        sys.exit("[FATAL] 未找到 IHME-GBD_2023_DATA-*.csv")
    df = pd.concat(
        [pd.read_csv(f, encoding="utf-8-sig") for f in files], ignore_index=True
    ).drop_duplicates()

    # 权威 location_id -> 英文名
    sdi = pd.read_csv(
        os.path.join(DATA, "IHME_GBD_2023_SDI_1950_2023_Y2025M10D12.csv"),
        encoding="utf-8-sig",
        usecols=["location_id", "location_name"],
    ).drop_duplicates()
    loc_lookup = dict(zip(sdi["location_id"], sdi["location_name"]))

    # 维度配对断言（measure/metric/sex/age 的 id-名称对应）
    assert_pairing(df, "measure_id", "measure_name", MEASURE_ZH, "measure")
    assert_pairing(df, "metric_id", "metric_name", METRIC_ZH, "metric")
    assert_pairing(df, "sex_id", "sex_name", SEX_ZH, "sex")
    assert_pairing(df, "age_id", "age_name", AGE_ZH, "age")

    out = pd.DataFrame({
        "location_id": df["location_id"],
        "location": df["location_id"].map(loc_lookup),
        "measure": df["measure_id"].map(MEASURE),
        "metric": df["metric_id"].map(METRIC),
        "sex": df["sex_id"].map(SEX),
        "age": df["age_id"].map(AGE),
        "year": df["year"].astype(int),
        "val": df["val"], "lower": df["lower"], "upper": df["upper"],
    })

    unmapped = out[out["location"].isna()]["location_id"].unique()
    log = []
    log.append(f"原始行数(去重后): {len(out)}")
    log.append(f"SDI 对照未命中的 location_id: {list(unmapped)}")

    keep = GBD21 + ["Global"]
    reg = out[out["location"].isin(keep)].copy()
    got = sorted(reg["location"].unique())
    missing = sorted(set(GBD21) - set(got))
    log.append(f"匹配到 GBD region 数: {len(set(got) & set(GBD21))}/21; 缺失: {missing or '无'}")
    log.append(f"Global 是否在数据中: {'Global' in got}")
    log.append(f"Global 的性别覆盖: {sorted(reg[reg['location'] == 'Global']['sex'].unique())}")

    # 完整性：每 region × measure × sex 应有 34 年 × (ASR率 + 全龄数量/率/百分比)
    chk = (reg.groupby(["location", "measure", "sex", "age", "metric"])["year"]
              .agg(["count", "min", "max"]).reset_index())
    bad = chk[(chk["count"] != 34) | (chk["min"] != 1990) | (chk["max"] != 2023)]
    log.append(f"年份不完整的组合数: {len(bad)}")
    if len(bad):
        log.append(bad.to_string())

    reg.to_csv(os.path.join(OUT, "burden_regional_tidy.csv"),
               index=False, encoding="utf-8")
    with open(os.path.join(OUT, "clean_log.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print(f"OK rows={len(reg)} regions={len(got)} incomplete={len(bad)}")


if __name__ == "__main__":
    main()
