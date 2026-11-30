# -*- coding: utf-8 -*-
"""28_fig6_projection.py — Figure 6 (主打图): 2030 预测与 WHO 消除目标对标。

a) Global ASMR: 官方 1990-2023 实线 + 主分析(全序列 BAPC) 2024-2030 扇面
   + 预 COVID 敏感性(1990-2019 拟合) 虚线扇面 + WHO 2030 目标线 (2015×0.35)。
b) 204 国 on/off-track 世界地图 (主分析): on-track/possibly/off-track/无法显示。
契约: 180 mm 宽, 7 pt Arial, SVG/PDF/TIFF600/PNG。
"""
import os

import geopandas as gpd
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "figures")
T = os.path.join(ROOT, "output", "tables")
NE = os.path.join(ROOT, "date", "naturalearth", "ne_50m",
                  "ne_50m_admin_0_countries.shp")

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "font.size": 7,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.linewidth": 0.8,
    "legend.frameon": False,
})
MM = 1 / 25.4
C_OBS = "#2E5A87"
C_MAIN = "#C76A6A"
C_SENS = "#8DB8D8"
C_ON = "#4C8C58"
C_POSS = "#F2C57C"
C_OFF = "#C76A6A"
C_ND = "#d9d9d9"

GBD2NE = {
    "United States of America": "United States",
    "Russian Federation": "Russia", "Viet Nam": "Vietnam",
    "Republic of Korea": "South Korea",
    "Democratic People's Republic of Korea": "North Korea",
    "Iran (Islamic Republic of)": "Iran",
    "Bolivia (Plurinational State of)": "Bolivia",
    "Venezuela (Bolivarian Republic of)": "Venezuela",
    "United Republic of Tanzania": "Tanzania",
    "Syrian Arab Republic": "Syria",
    "Lao People's Democratic Republic": "Laos",
    "Czechia": "Czech Republic", "Republic of Moldova": "Moldova",
    "Brunei Darussalam": "Brunei",
    "Micronesia (Federated States of)": "Federated States of Micronesia",
    "Congo": "Republic of the Congo", "Côte d'Ivoire": "Ivory Coast",
    "Eswatini": "eSwatini", "Türkiye": "Turkey", "Timor-Leste": "East Timor",
    "Bahamas": "The Bahamas", "Gambia": "The Gambia",
    "Serbia": "Republic of Serbia", "Taiwan": "Taiwan",
    "Sao Tome and Principe": "São Tomé and Principe",
}


def main():
    v2 = pd.read_csv(os.path.join(ROOT, "output", "clean",
                                  "burden_regional_v2_tidy.csv"))
    obs = v2[(v2.location == "Global") & (v2.measure == "Deaths")
             & (v2.metric == "Rate") & (v2.sex == "Both")
             & (v2.age == "Age-standardized")].sort_values("year")
    import glob
    bm = pd.concat([pd.read_csv(f)
                    for f in glob.glob(os.path.join(T, "bapc_main_*.csv"))])
    bs = pd.concat([pd.read_csv(f)
                    for f in glob.glob(os.path.join(T, "bapc_pre19_*.csv"))])
    gm = bm[(bm.location == "Global") & (bm.year >= 2023)].sort_values("year")
    gs = bs[(bs.location == "Global") & (bs.year >= 2023)].sort_values("year")
    ot = pd.read_csv(os.path.join(T, "ontrack_main.csv"))
    target = ot[ot.location == "Global"].iloc[0]["target2030"]

    fig = plt.figure(figsize=(175 * MM, 150 * MM))
    gsp = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.55], hspace=0.28)
    ax_a = fig.add_subplot(gsp[0])
    ax_b = fig.add_subplot(gsp[1])

    # ---- a ----
    ax_a.plot(obs.year, obs.val, color=C_OBS, linewidth=1.3,
              label="Observed (GBD 2023)")
    ax_a.fill_between(obs.year, obs.lower, obs.upper, color=C_OBS,
                      alpha=0.12, linewidth=0)
    ax_a.plot(gm.year, gm.asmr_med, color=C_MAIN, linewidth=1.3,
              label="Projected, full series (BAPC)")
    ax_a.fill_between(gm.year, gm.asmr_lo, gm.asmr_hi, color=C_MAIN,
                      alpha=0.18, linewidth=0)
    ax_a.plot(gs.year, gs.asmr_med, color=C_SENS, linewidth=1.3,
              linestyle="--", label="Projected, pre-pandemic trend (fit to 2019)")
    ax_a.fill_between(gs.year, gs.asmr_lo, gs.asmr_hi, color=C_SENS,
                      alpha=0.18, linewidth=0)
    ax_a.axhline(target, color="0.25", linewidth=0.9, linestyle=":")
    ax_a.text(1991, target + 0.05, "WHO 2030 target "
              f"({target:.2f} = 65% below 2015)", fontsize=6, color="0.25")
    ax_a.axvline(2023.5, color="0.8", linewidth=0.6)
    ax_a.set_xlim(1990, 2030)
    ax_a.set_ylim(0, 4.2)
    ax_a.set_xlabel("Year")
    ax_a.set_ylabel("Global ASMR per 100,000")
    ax_a.legend(loc="upper left", bbox_to_anchor=(0.01, 1.00), fontsize=6,
                labelspacing=0.35)

    # ---- b ----
    w = gpd.read_file(NE)
    w = w[w["ADMIN"] != "Antarctica"].copy().to_crs("ESRI:54030")
    name2idx = {}
    for idx, row in w.iterrows():
        for col in ["ADMIN", "NAME_LONG", "NAME"]:
            name2idx.setdefault(row[col], idx)
    cmap = {"on-track": C_ON, "possibly on-track": C_POSS,
            "off-track": C_OFF}
    AGG = set(v2.location.unique())
    cty = ot[~ot.location.isin(AGG)]
    w["color"] = C_ND
    missing = []
    for _, r in cty.iterrows():
        key = GBD2NE.get(r.location, r.location)
        idx = name2idx.get(key)
        if idx is None:
            missing.append(r.location)
            continue
        w.loc[idx, "color"] = cmap[r.status]
    print("地图缺失(仅应 Tokelau):", missing)
    w.plot(ax=ax_b, color=w["color"], edgecolor="white", linewidth=0.2)
    ax_b.set_axis_off()
    counts = cty.status.value_counts()
    handles = [
        Patch(facecolor=C_ON,
              label=f"On track (n = {counts.get('on-track', 0)})"),
        Patch(facecolor=C_POSS,
              label=f"Possibly on track (n = {counts.get('possibly on-track', 0)})"),
        Patch(facecolor=C_OFF,
              label=f"Off track (n = {counts.get('off-track', 0)})"),
        Patch(facecolor=C_ND, label="Not shown"),
    ]
    ax_b.legend(handles=handles, loc="lower left",
                bbox_to_anchor=(0.0, 0.02), fontsize=6,
                title="Status vs WHO 2030 target", title_fontsize=6.5,
                handlelength=1.2, labelspacing=0.35)

    ax_a.text(-0.075, 1.03, "a", transform=ax_a.transAxes, fontsize=9,
              fontweight="bold", va="bottom")
    ax_b.text(0.005, 0.98, "b", transform=ax_b.transAxes, fontsize=9,
              fontweight="bold", va="top")

    fig.subplots_adjust(left=0.085, right=0.985, top=0.97, bottom=0.07)
    base = os.path.join(OUT, "fig6_projection")
    fig.savefig(base + ".svg", bbox_inches="tight")
    fig.savefig(base + ".pdf", bbox_inches="tight")
    fig.savefig(base + ".tiff", dpi=800, bbox_inches="tight",
                pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(base + ".png", dpi=300, bbox_inches="tight")
    print("OK ->", base)
    from panel_export import save_panels
    save_panels(fig, base, [("a", [ax_a]), ("b", [ax_b])])


if __name__ == "__main__":
    main()
