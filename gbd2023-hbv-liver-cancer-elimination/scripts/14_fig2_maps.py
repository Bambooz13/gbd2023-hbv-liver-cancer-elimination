# -*- coding: utf-8 -*-
"""14_fig2_maps.py — Figure 2: 204 国 2023 ASMR (a) + ASMR EAPC 1990-2023 (b) 世界地图。

契约: 180 mm 全宽, 双面板 (quantitative grid), 7 pt Arial, Robinson 投影,
      SVG/PDF/TIFF600/PNG。无数据灰色; Tokelau 在 NE 50m 无要素, 不可显示(QA注记)。
数据: output/clean/burden_national_tidy.csv (ASMR 2023 Both)
      output/tables/eapc_national.csv (Deaths, Both)
边界: date/naturalearth/ne_50m (Natural Earth, public domain)
"""
import os

import geopandas as gpd
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NE = os.path.join(ROOT, "date", "naturalearth", "ne_50m",
                  "ne_50m_admin_0_countries.shp")
OUT = os.path.join(ROOT, "output", "figures")

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "font.size": 7,
    "axes.linewidth": 0.8,
    "legend.frameon": False,
})

MM = 1 / 25.4  # mm -> inch

# GBD 名 -> NE 名（13 号审计脚本定稿; Cabo Verde 直接同名; Tokelau 无要素）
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
    "Congo": "Republic of the Congo",
    "Côte d'Ivoire": "Ivory Coast",
    "Eswatini": "eSwatini",
    "Türkiye": "Turkey",
    "Timor-Leste": "East Timor",
    "Bahamas": "The Bahamas",
    "Gambia": "The Gambia",
    "Serbia": "Republic of Serbia",
    "Taiwan (Province of China)": "Taiwan",
    "Sao Tome and Principe": "São Tomé and Principe",
}


def load_world():
    w = gpd.read_file(NE)
    w = w[w["ADMIN"] != "Antarctica"].copy()
    # 三列名字做候选键
    name2idx = {}
    for idx, row in w.iterrows():
        for col in ["ADMIN", "NAME_LONG", "NAME"]:
            name2idx.setdefault(row[col], idx)
    return w, name2idx


def attach(w, name2idx, series, colname):
    """series: index=GBD location, value=指标。返回 w 带 colname 列。"""
    w[colname] = np.nan
    missing = []
    for gbd, v in series.items():
        key = GBD2NE.get(gbd, gbd)
        idx = name2idx.get(key)
        if idx is None:
            missing.append(gbd)
            continue
        w.loc[idx, colname] = v
    return w, missing


def classed_map(ax, w, col, bounds, cmap_colors, legend_title, fmt):
    cmap = ListedColormap(cmap_colors)
    norm = BoundaryNorm(bounds, ncolors=len(cmap_colors))
    w.plot(ax=ax, color="#d9d9d9", edgecolor="white", linewidth=0.2)  # 无数据底色
    has = w[w[col].notna()]
    has.plot(ax=ax, column=col, cmap=cmap, norm=norm,
             edgecolor="white", linewidth=0.2)
    ax.set_axis_off()
    # 离散图例
    labels = []
    for i in range(len(cmap_colors)):
        lo, hi = bounds[i], bounds[i + 1]
        if i == 0 and np.isinf(-lo):
            labels.append(f"<{fmt(hi)}")
        elif i == len(cmap_colors) - 1 and np.isinf(hi):
            labels.append(f"≥{fmt(lo)}")
        else:
            labels.append(f"{fmt(lo)} to <{fmt(hi)}")
    handles = [Patch(facecolor=c, edgecolor="none") for c in cmap_colors]
    handles.append(Patch(facecolor="#d9d9d9", edgecolor="none"))
    labels.append("No data")
    ax.legend(handles, labels, title=legend_title, loc="lower left",
              bbox_to_anchor=(0.0, 0.02), fontsize=6, title_fontsize=6.5,
              ncol=2, handlelength=1.2, handleheight=1.0,
              columnspacing=0.8, labelspacing=0.3, borderaxespad=0)


def main():
    w, name2idx = load_world()
    w = w.to_crs("ESRI:54030")  # Robinson

    T = pd.read_csv(os.path.join(ROOT, "output", "clean",
                                 "burden_national_tidy.csv"))
    asmr = T[(T.measure == "Deaths") & (T.metric == "Rate") & (T.sex == "Both")
             & (T.age == "Age-standardized") & (T.year == 2023)]
    asmr_s = asmr.set_index("location")["val"]

    E = pd.read_csv(os.path.join(ROOT, "output", "tables",
                                 "eapc_national.csv"))
    e = E[(E.measure == "Deaths") & (E.sex == "Both")]
    eapc_s = e.set_index("location")["EAPC"]

    w, miss_a = attach(w, name2idx, asmr_s, "asmr")
    w, miss_b = attach(w, name2idx, eapc_s, "eapc")
    print("地图缺失(仅应 Tokelau):", sorted(set(miss_a) | set(miss_b)))
    print(f"面板a 匹配国家数: {w['asmr'].notna().sum()}")
    print(f"面板b 匹配国家数: {w['eapc'].notna().sum()}")

    fig, axes = plt.subplots(2, 1, figsize=(175 * MM, 180 * MM))

    # 面板 a: ASMR 2023, 顺序色 (YlOrRd 取 7 级)
    bounds_a = [-np.inf, 0.25, 0.5, 1, 2, 4, 8, np.inf]
    colors_a = [mpl.colormaps["YlOrRd"](x) for x in np.linspace(0.08, 0.92, 7)]
    classed_map(axes[0], w, "asmr", bounds_a, colors_a,
                "ASMR per 100,000 (2023)",
                lambda v: f"{v:g}")

    # 面板 b: EAPC, 发散色 (RdBu_r 8 级, 0 为中点)
    bounds_b = [-np.inf, -3, -2, -1, 0, 1, 2, 3, np.inf]
    colors_b = [mpl.colormaps["RdBu_r"](x) for x in np.linspace(0.06, 0.94, 8)]
    classed_map(axes[1], w, "eapc", bounds_b, colors_b,
                "EAPC of ASMR, 1990–2023 (%)",
                lambda v: f"{v:g}".replace("-", "−"))

    for ax, lab in zip(axes, ["a", "b"]):
        ax.text(-0.01, 1.02, lab, transform=ax.transAxes, fontsize=9,
                fontweight="bold", va="top", ha="left")

    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01,
                        hspace=0.04)
    base = os.path.join(OUT, "fig2_maps")
    fig.savefig(base + ".svg", bbox_inches="tight")
    fig.savefig(base + ".pdf", bbox_inches="tight")
    fig.savefig(base + ".tiff", dpi=800, bbox_inches="tight",
                pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(base + ".png", dpi=300, bbox_inches="tight")
    print("OK ->", base + ".{svg,pdf,tiff,png}")
    from panel_export import save_panels
    save_panels(fig, base, [("a", [axes[0]]), ("b", [axes[1]])])


if __name__ == "__main__":
    main()
