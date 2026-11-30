# -*- coding: utf-8 -*-
"""15_decomposition.py — Das Gupta 三因素分解: 1990→2023 死亡数变化
   = 人口增长 + 人口老龄化 + 年龄别死亡率(流行病学)变化。

模型: D = P * Σ_a c_a * r_a  (P=总人口, c_a=年龄构成, r_a=年龄别死亡率)
Das Gupta (1993) 三因素标准化权重: 其余两因素处于(旧,旧)/(新,新)组合权重 1/3,
混合组合各 1/6; 三效应之和恒等于总变化。

人口由 GBD 自身数据反推: pop_a = Number_a / Rate_a * 1e5 (18 个 5 岁组)。
数据源分两路:
  - Global/21 region/5 SDI: 官方聚合级年龄别下载 (eb342066, 33,048 行) —— 精确;
  - 204 国: 国家级年龄别数据 (deaths_national_age_tidy)。
区域归属映射表仅用于成员和 <= 官方值的方向性校验(属地缺口只减不增)。

输出: output/tables/decomposition_1990_2023.csv
      output/tables/decomposition_check_log.txt
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "tables")

REGION_MEMBERS = {
    "East Asia": ["China", "Democratic People's Republic of Korea",
                  "Taiwan"],  # 国家级下载的 location_name 用短名
    "Southeast Asia": ["Cambodia", "Indonesia",
                       "Lao People's Democratic Republic", "Malaysia",
                       "Maldives", "Mauritius", "Myanmar", "Philippines",
                       "Seychelles", "Sri Lanka", "Thailand", "Timor-Leste",
                       "Viet Nam"],
    "Oceania": ["American Samoa", "Cook Islands", "Fiji", "Guam", "Kiribati",
                "Marshall Islands", "Micronesia (Federated States of)",
                "Nauru", "Niue", "Northern Mariana Islands", "Palau",
                "Papua New Guinea", "Samoa", "Solomon Islands", "Tokelau",
                "Tonga", "Tuvalu", "Vanuatu"],
    "Central Asia": ["Armenia", "Azerbaijan", "Georgia", "Kazakhstan",
                     "Kyrgyzstan", "Mongolia", "Tajikistan", "Turkmenistan",
                     "Uzbekistan"],
    "Central Europe": ["Albania", "Bosnia and Herzegovina", "Bulgaria",
                       "Croatia", "Czechia", "Hungary", "Montenegro",
                       "North Macedonia", "Poland", "Romania", "Serbia",
                       "Slovakia", "Slovenia"],
    "Eastern Europe": ["Belarus", "Estonia", "Latvia", "Lithuania",
                       "Republic of Moldova", "Russian Federation",
                       "Ukraine"],
    "High-income Asia Pacific": ["Brunei Darussalam", "Japan",
                                 "Republic of Korea", "Singapore"],
    "Australasia": ["Australia", "New Zealand"],
    "Western Europe": ["Andorra", "Austria", "Belgium", "Cyprus", "Denmark",
                       "Finland", "France", "Germany", "Greece", "Iceland",
                       "Ireland", "Israel", "Italy", "Luxembourg", "Malta",
                       "Monaco", "Netherlands", "Norway", "Portugal",
                       "San Marino", "Spain", "Sweden", "Switzerland",
                       "United Kingdom"],
    "Southern Latin America": ["Argentina", "Chile", "Uruguay"],
    "High-income North America": ["Canada", "Greenland",
                                  "United States of America"],
    "Caribbean": ["Antigua and Barbuda", "Bahamas", "Barbados", "Belize",
                  "Bermuda", "Cuba", "Dominica", "Dominican Republic",
                  "Grenada", "Guyana", "Haiti", "Jamaica", "Puerto Rico",
                  "Saint Kitts and Nevis", "Saint Lucia",
                  "Saint Vincent and the Grenadines", "Suriname",
                  "Trinidad and Tobago", "United States Virgin Islands"],
    "Andean Latin America": ["Bolivia (Plurinational State of)", "Ecuador",
                             "Peru"],
    "Central Latin America": ["Colombia", "Costa Rica", "El Salvador",
                              "Guatemala", "Honduras", "Mexico", "Nicaragua",
                              "Panama",
                              "Venezuela (Bolivarian Republic of)"],
    "Tropical Latin America": ["Brazil", "Paraguay"],
    "North Africa and Middle East": ["Afghanistan", "Algeria", "Bahrain",
                                     "Egypt", "Iran (Islamic Republic of)",
                                     "Iraq", "Jordan", "Kuwait", "Lebanon",
                                     "Libya", "Morocco", "Oman", "Palestine",
                                     "Qatar", "Saudi Arabia", "Sudan",
                                     "Syrian Arab Republic", "Tunisia",
                                     "Türkiye", "United Arab Emirates",
                                     "Yemen"],
    "South Asia": ["Bangladesh", "Bhutan", "India", "Nepal", "Pakistan"],
    "Central Sub-Saharan Africa": ["Angola", "Central African Republic",
                                   "Congo",
                                   "Democratic Republic of the Congo",
                                   "Equatorial Guinea", "Gabon"],
    "Eastern Sub-Saharan Africa": ["Burundi", "Comoros", "Djibouti",
                                   "Eritrea", "Ethiopia", "Kenya",
                                   "Madagascar", "Malawi", "Mozambique",
                                   "Rwanda", "Somalia", "South Sudan",
                                   "Uganda", "United Republic of Tanzania",
                                   "Zambia"],
    "Southern Sub-Saharan Africa": ["Botswana", "Eswatini", "Lesotho",
                                    "Namibia", "South Africa", "Zimbabwe"],
    "Western Sub-Saharan Africa": ["Benin", "Burkina Faso", "Cabo Verde",
                                   "Cameroon", "Chad", "Côte d'Ivoire",
                                   "Gambia", "Ghana", "Guinea",
                                   "Guinea-Bissau", "Liberia", "Mali",
                                   "Mauritania", "Niger", "Nigeria",
                                   "Sao Tome and Principe", "Senegal",
                                   "Sierra Leone", "Togo"],
}

log = []


def das_gupta_3(P1, c1, r1, P2, c2, r2):
    """返回 (pop_effect, age_effect, rate_effect)。恒等式: 三者和=D2-D1。"""
    def f(P, c, r):
        return P * float(np.sum(c * r))

    eP = ((f(P2, c1, r1) - f(P1, c1, r1) + f(P2, c2, r2) - f(P1, c2, r2)) / 3
          + (f(P2, c1, r2) - f(P1, c1, r2) + f(P2, c2, r1) - f(P1, c2, r1)) / 6)
    eA = ((f(P1, c2, r1) - f(P1, c1, r1) + f(P2, c2, r2) - f(P2, c1, r2)) / 3
          + (f(P1, c2, r2) - f(P1, c1, r2) + f(P2, c2, r1) - f(P2, c1, r1)) / 6)
    eR = ((f(P1, c1, r2) - f(P1, c1, r1) + f(P2, c2, r2) - f(P2, c2, r1)) / 3
          + (f(P1, c2, r2) - f(P1, c2, r1) + f(P2, c1, r2) - f(P2, c1, r1)) / 6)
    return eP, eA, eR


def main():
    b = pd.read_csv(os.path.join(ROOT, "output", "clean",
                                 "deaths_national_age_tidy.csv"))
    b = b[b.year.isin([1990, 2023])]
    piv = b.pivot_table(index=["location", "age", "year"], columns="metric",
                        values="val").reset_index()
    piv["pop"] = piv["Number"] / piv["Rate"] * 1e5

    nat = pd.read_csv(os.path.join(ROOT, "output", "clean",
                                   "burden_national_tidy.csv"))
    nat_d = nat[(nat.measure == "Deaths") & (nat.metric == "Number")
                & (nat.sex == "Both") & (nat.age == "All ages")]

    # ---- 映射表完备性 ----
    all_members = [c for v in REGION_MEMBERS.values() for c in v]
    assert len(all_members) == len(set(all_members)), "映射表有重复国家"
    gbd204 = set(nat_d.location.unique())
    miss = gbd204 - set(all_members)
    extra = set(all_members) - gbd204
    if miss or extra:
        sys.exit(f"[FATAL] 映射表不完备: 漏 {sorted(miss)}; 多 {sorted(extra)}")
    log.append(f"映射表覆盖 204/204 国, 无重复")

    # ---- 区域加总校验 (vs 官方区域值) ----
    reg_official = pd.read_csv(os.path.join(ROOT, "output", "clean",
                                            "burden_regional_v2_tidy.csv"))
    reg_official = reg_official[
        (reg_official.measure == "Deaths") & (reg_official.metric == "Number")
        & (reg_official.sex == "Both") & (reg_official.age == "All ages")
        & (reg_official.year.isin([1990, 2023]))]
    # GBD 区域聚合含 204 报告国之外的小属地(如法属波利尼西亚/Kosovo/Aruba),
    # 故成员和只会 <= 官方值; 若出现"一区多一区少"成对偏差才说明归属放错。
    coverage = {}
    any_over = False
    for reg, members in REGION_MEMBERS.items():
        for y in [1990, 2023]:
            s = nat_d[(nat_d.location.isin(members))
                      & (nat_d.year == y)]["val"].sum()
            o = reg_official[(reg_official.location == reg)
                             & (reg_official.year == y)].iloc[0]["val"]
            cov = s / o
            coverage[reg] = min(coverage.get(reg, 1.0), cov)
            if cov > 1.002:
                any_over = True
                log.append(f"[FATAL候补] {reg} {y}: 成员和超官方值 {cov:.4f} 倍 — 归属放错")
            elif cov < 0.998:
                log.append(f"[WARN] {reg} {y}: 成员和覆盖官方值 {cov:.1%} (属地缺口)")
    if any_over:
        sys.exit("[FATAL] 区域归属存在错放:\n" + "\n".join(log))
    log.append("区域归属方向性校验: 无错放(属地缺口只减不增); 聚合实体分解一律用官方聚合级数据")

    # ---- 聚合级官方年龄别数据 (Global/region/SDI 精确分解用) ----
    agg_raw = pd.read_csv(
        os.path.join(ROOT, "date", "IHME-GBD_2023_DATA-eb342066-1补充下载.csv"),
        encoding="utf-8-sig")
    assert list(agg_raw["cause_name"].unique()) == [
        "Liver cancer due to hepatitis B"]
    assert len(agg_raw) == 27 * 34 * 18 * 2, f"聚合级行数异常 {len(agg_raw)}"
    EXPECT_ID = {"Global": 1, "South Asia": 159,
                 "North Africa and Middle East": 138, "Middle SDI": 44639}
    for nm, ei in EXPECT_ID.items():
        got = agg_raw[agg_raw.location_name == nm]["location_id"].unique()
        assert list(got) == [ei], f"{nm} id {got} ≠ {ei}"
    apiv = agg_raw[agg_raw.year.isin([1990, 2023])].pivot_table(
        index=["location_name", "age_name", "year"], columns="metric_name",
        values="val").reset_index().rename(
            columns={"location_name": "location", "age_name": "age"})
    apiv["pop"] = apiv["Number"] / apiv["Rate"] * 1e5
    log.append(f"聚合级官方年龄别数据: 27 位置, {len(apiv)} 行(1990/2023)")

    # 交叉校验: 聚合级 Global 年龄和 vs 全龄官方值
    gsum = apiv[apiv.location == "Global"].groupby("year")["Number"].sum()
    v2 = pd.read_csv(os.path.join(ROOT, "output", "clean",
                                  "burden_regional_v2_tidy.csv"))
    for y in [1990, 2023]:
        o = v2[(v2.location == "Global") & (v2.measure == "Deaths")
               & (v2.metric == "Number") & (v2.sex == "Both")
               & (v2.age == "All ages") & (v2.year == y)].iloc[0]["val"]
        rd = abs(gsum[y] - o) / o
        log.append(f"Global 年龄组和 vs 全龄官方 {y}: 相对差 {rd:.2e}"
                   + ("" if rd < 1e-3 else " [WARN >0.1%]"))

    # ---- 分解 ----
    AGG27 = sorted(apiv.location.unique())
    rows = []
    for name in AGG27 + sorted(gbd204):
        if name in AGG27:
            sub = apiv[apiv.location == name]
            src = "official aggregate"
        else:
            sub = piv[piv.location == name]
            src = "national"
        agg = sub.groupby(["age", "year"])[["Number", "pop"]].sum().reset_index()
        g1 = agg[agg.year == 1990].set_index("age")
        g2 = agg[agg.year == 2023].set_index("age")
        ages = sorted(set(g1.index) & set(g2.index))
        assert len(ages) == 18, (name, len(ages))
        P1, P2 = g1["pop"].sum(), g2["pop"].sum()
        c1 = (g1.loc[ages, "pop"] / P1).to_numpy()
        c2 = (g2.loc[ages, "pop"] / P2).to_numpy()
        r1 = (g1.loc[ages, "Number"] / g1.loc[ages, "pop"]).to_numpy()
        r2 = (g2.loc[ages, "Number"] / g2.loc[ages, "pop"]).to_numpy()
        D1, D2 = g1["Number"].sum(), g2["Number"].sum()
        eP, eA, eR = das_gupta_3(P1, c1, r1, P2, c2, r2)
        resid = (D2 - D1) - (eP + eA + eR)
        assert abs(resid) < max(1e-6 * max(abs(D1), abs(D2)), 1e-9), \
            f"{name} 分解恒等式残差 {resid}"
        tot = D2 - D1
        rows.append({
            "location": name,
            "source": src,
            "deaths_1990": D1, "deaths_2023": D2, "total_change": tot,
            "pop_growth": eP, "ageing": eA, "epi_change": eR,
            "pop_growth_pct_of_1990": 100 * eP / D1,
            "ageing_pct_of_1990": 100 * eA / D1,
            "epi_change_pct_of_1990": 100 * eR / D1,
            "total_change_pct_of_1990": 100 * tot / D1,
        })

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(OUT, "decomposition_1990_2023.csv"),
               index=False, encoding="utf-8-sig")
    with open(os.path.join(OUT, "decomposition_check_log.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print("\n".join(log))
    print(f"OK entities={len(out)}")


if __name__ == "__main__":
    main()
