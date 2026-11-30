# -*- coding: utf-8 -*-
"""37_fig1_sdi_trends.py — 新 Fig 1 (Liver Int 适配): Global + 5 SDI quintile
ASMR 分性别趋势, 2x3 = 6 面板 (每图 ≤6 面板限制; 21 区域版降为补充图 S1-S3)。

版式: 宽 175 mm (Liver Int 双栏上限 17.5 cm), 高 100 mm, 7pt, 自由 y 轴。
数据: output/clean/burden_regional_v2_tidy.csv (Deaths/Rate/Age-standardized,
Male+Female, 95% UI)。输出: output/figures/fig1_sdi_trends.{svg,pdf,tiff,png,eps}
"""
import os

import matplotlib as mpl
import matplotlib.pyplot as plt
import pandas as pd

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "font.size": 7,
    "axes.titlesize": 7,
    "axes.labelsize": 7,
    "xtick.labelsize": 6,
    "ytick.labelsize": 6,
    "legend.fontsize": 7,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "legend.frameon": False,
})

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIDY = os.path.join(ROOT, "output", "clean", "burden_regional_v2_tidy.csv")
OUT = os.path.join(ROOT, "output", "figures")

COL = {"Male": "#3b6fa0", "Female": "#c25757"}
PANELS = ["Global", "High SDI", "High-middle SDI", "Middle SDI",
          "Low-middle SDI", "Low SDI"]
MM = 1 / 25.4

df = pd.read_csv(TIDY)
asr = df[(df.measure == "Deaths") & (df.metric == "Rate")
         & (df.age == "Age-standardized") & (df.location.isin(PANELS))]
assert set(asr.location) == set(PANELS)

fig, axes = plt.subplots(2, 3, figsize=(175 * MM, 100 * MM), sharex=True)
axes = axes.ravel()
for i, loc in enumerate(PANELS):
    ax = axes[i]
    for sex in ("Male", "Female"):
        g = asr[(asr.location == loc) & (asr.sex == sex)].sort_values("year")
        assert len(g) == 34, (loc, sex, len(g))
        ax.fill_between(g.year, g.lower, g.upper, color=COL[sex],
                        alpha=0.15, linewidth=0)
        ax.plot(g.year, g.val, color=COL[sex], linewidth=1.0,
                label=sex if i == 0 else None)
    ax.set_title(loc, pad=2)
    ax.set_ylim(bottom=0)
    ax.locator_params(axis="y", nbins=4)
    ax.set_xticks([1990, 2005, 2023])
    ax.tick_params(length=2, pad=1)
for c in range(3):
    axes[3 + c].xaxis.set_tick_params(labelbottom=True)

fig.supylabel("ASMR (per 100,000)", fontsize=7, x=0.008)
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper right", ncol=2,
           bbox_to_anchor=(0.99, 1.02))
fig.subplots_adjust(left=0.075, right=0.99, top=0.90, bottom=0.07,
                    hspace=0.35, wspace=0.28)

stem = os.path.join(OUT, "fig1_sdi_trends")
fig.savefig(stem + ".svg")
fig.savefig(stem + ".pdf")
fig.savefig(stem + ".eps")
fig.savefig(stem + ".tiff", dpi=800)
fig.savefig(stem + ".png", dpi=300)
plt.close(fig)
print("OK", stem, "(6 panels, 175x100 mm)")
