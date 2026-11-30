# -*- coding: utf-8 -*-
"""22_fig5_inequality.py — Figure 5: 跨国不平等双面板 (Deaths)。

a) SII 散点: x=SDI 排序人口累计中点 rank, y=ASMR, 气泡=人口, 1990/2023 两色
   + 人口加权回归线; 标注 China/India/Nigeria/Mongolia。
b) 集中曲线: 累计人口份额 vs 累计负担份额, 1990/2023 + 对角线。
契约: 180 mm 宽, 7 pt Arial, SVG/PDF/TIFF600/PNG。
数据: output/tables/inequality_country_detail.csv, inequality_sii_ci.csv
"""
import os

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "figures")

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
C90 = "#8DB8D8"
C23 = "#C76A6A"


def main():
    d = pd.read_csv(os.path.join(ROOT, "output", "tables",
                                 "inequality_country_detail.csv"))
    s = pd.read_csv(os.path.join(ROOT, "output", "tables",
                                 "inequality_sii_ci.csv"))
    d = d[d.measure == "Deaths"]
    s = s[s.measure == "Deaths"]

    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(175 * MM, 78 * MM))

    # ---- a: SII 散点 ----
    for y, c in [(1990, C90), (2023, C23)]:
        g = d[d.year == y]
        size = np.sqrt(g["pop"] / 1e6) * 2.2
        ax_a.scatter(g["rank"], g["asr"], s=size, color=c, alpha=0.55,
                     linewidths=0, zorder=2)
        X = sm.add_constant(g["rank"])
        fit = sm.WLS(g["asr"], X, weights=g["pop"]).fit()
        xs = np.linspace(0, 1, 50)
        ax_a.plot(xs, fit.params.iloc[0] + fit.params.iloc[1] * xs, color=c,
                  linewidth=1.2, zorder=3)
    handles_a = [mpl.lines.Line2D([], [], marker="o", linestyle="none",
                                  color=c, alpha=0.7, markersize=4, label=l)
                 for c, l in [(C90, "1990"), (C23, "2023")]]
    ax_a.legend(handles=handles_a, loc="upper left", fontsize=6,
                handletextpad=0.3)
    g23 = d[d.year == 2023].set_index("location")
    for n, dx, dy in [("China", 0.02, 0.6), ("India", 0.0, 0.8),
                      ("Nigeria", 0.0, 0.8), ("Mongolia", 0.03, 0.0)]:
        r = g23.loc[n]
        ax_a.annotate(n, (r["rank"], r["asr"]),
                      xytext=(r["rank"] + dx, r["asr"] + dy),
                      fontsize=6, ha="left", va="bottom")
    ax_a.set_xlabel("Relative rank by SDI\n(population cumulative midpoint)")
    ax_a.set_ylabel("ASMR per 100,000")
    ax_a.set_xlim(0, 1)
    ax_a.set_ylim(bottom=0)

    # ---- b: 集中曲线 ----
    for y, c in [(1990, C90), (2023, C23)]:
        g = d[d.year == y].sort_values("sdi")
        w = g["pop"].to_numpy()
        cumpop = np.concatenate([[0], np.cumsum(w) / w.sum()])
        burden = (g["asr"] * g["pop"]).to_numpy()
        cumb = np.concatenate([[0], np.cumsum(burden) / burden.sum()])
        ci_val = s[s.year == y].iloc[0]["concentration_index"]
        neg = "−" if ci_val < 0 else ""
        ax_b.plot(cumpop, cumb, color=c, linewidth=1.2,
                  label=f"{y} (C = {neg}{abs(ci_val):.2f})")
    ax_b.plot([0, 1], [0, 1], color="0.5", linewidth=0.7, linestyle=":")
    ax_b.set_xlabel("Cumulative share of population,\nranked by SDI")
    ax_b.set_ylabel("Cumulative share of deaths")
    ax_b.set_xlim(0, 1)
    ax_b.set_ylim(0, 1)
    ax_b.set_aspect("equal")
    ax_b.legend(loc="upper left", fontsize=6, handletextpad=0.5)

    for ax, lab in zip([ax_a, ax_b], "ab"):
        ax.text(-0.20, 1.04, lab, transform=ax.transAxes, fontsize=9,
                fontweight="bold", va="bottom")

    fig.subplots_adjust(left=0.09, right=0.98, top=0.93, bottom=0.17,
                        wspace=0.35)
    base = os.path.join(OUT, "fig5_inequality")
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
