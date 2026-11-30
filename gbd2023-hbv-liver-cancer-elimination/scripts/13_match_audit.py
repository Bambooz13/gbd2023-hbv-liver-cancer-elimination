# -*- coding: utf-8 -*-
"""13_match_audit.py — GBD 204 国名 vs Natural Earth 50m 匹配审计。

输出未匹配清单, 供 14 号画图脚本的映射表定稿。
"""
import os

import geopandas as gpd
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NE = os.path.join(ROOT, "date", "naturalearth", "ne_50m",
                  "ne_50m_admin_0_countries.shp")

# GBD 名 -> NE ADMIN/NAME_LONG 名（人工核定）
GBD2NE = {
    "United States of America": "United States",
    "Russian Federation": "Russia",
    "Viet Nam": "Vietnam",
    "Republic of Korea": "South Korea",
    "Democratic People's Republic of Korea": "North Korea",
    "Iran (Islamic Republic of)": "Iran",
    "Bolivia (Plurinational State of)": "Bolivia",
    "Venezuela (Bolivarian Republic of)": "Venezuela",
    "United Republic of Tanzania": "Tanzania",
    "Syrian Arab Republic": "Syria",
    "Lao People's Democratic Republic": "Laos",
    "Czechia": "Czech Republic",
    "Republic of Moldova": "Moldova",
    "Brunei Darussalam": "Brunei",
    "Micronesia (Federated States of)": "Federated States of Micronesia",
    "Democratic Republic of the Congo": "Democratic Republic of the Congo",
    "Congo": "Republic of the Congo",
    "Côte d'Ivoire": "Ivory Coast",
    "Cabo Verde": "Cape Verde",
    "Eswatini": "eSwatini",
    "North Macedonia": "North Macedonia",
    "Türkiye": "Turkey",
    "Timor-Leste": "East Timor",
    "Bahamas": "The Bahamas",
    "Gambia": "The Gambia",
    "Serbia": "Republic of Serbia",
    "United States Virgin Islands": "United States Virgin Islands",
    "Taiwan (Province of China)": "Taiwan",
    "Palestine": "Palestine",
    "Sao Tome and Principe": "São Tomé and Principe",
    "Saint Vincent and the Grenadines": "Saint Vincent and the Grenadines",
}


def main():
    world = gpd.read_file(NE)
    e = pd.read_csv(os.path.join(ROOT, "output", "tables", "eapc_national.csv"))
    gbd = sorted(e["location"].unique())
    ne_names = set(world["ADMIN"]) | set(world["NAME_LONG"]) | set(world["NAME"])

    unmatched = []
    for g in gbd:
        target = GBD2NE.get(g, g)
        if target not in ne_names:
            unmatched.append(g)
    print(f"GBD 国家数: {len(gbd)}; 未匹配: {len(unmatched)}")
    for u in unmatched:
        print(" -", u)


if __name__ == "__main__":
    main()
