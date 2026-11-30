# -*- coding: utf-8 -*-
"""16_fig3_decomposition.py — Figure 3: Das Gupta 分解条形图 (Global + 21 region + 5 SDI)。

面板 a: Global + 21 GBD regions; 面板 b: 5 SDI quintiles。
横向堆叠条: 三个分量(人口增长/老龄化/流行病学变化, % of 1990 deaths),
黑色菱形 = 净变化。排序按净变化降序。
契约: 180 mm 宽, 7 pt Arial, SVG/PDF/TIFF600/PNG。
数据: output/tables/decomposition_1990_2023.csv (仅 official aggregate 行)
"""
import os

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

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

C_POP = "#8DB8D8"   # 人口增长
C_AGE = "#F2C57C"   # 老龄化
C_EPI = "#C76A6A"   # 流行病学变化
SDI5 = ["High SDI", "High-middle SDI", "Middle SDI", "Low-middle SDI",
        "Low SDI"]


def stacked_signed_barh(ax, labels, comps, colors, net):
    """横向有符号堆叠: 正分量向右叠, 负分量向左叠; net 画菱形。"""
    y = np.arange(len(labels))[::-1]
    for i in range(len(labels)):
        pos_base, neg_base = 0.0, 0.0
        for v, c in zip(comps[i], colors):
            if v >= 0:
                ax.barh(y[i], v, left=pos_base, color=c, height=0.62,
                        edgecolor="white", linewidth=0.3)
                pos_base += v
            else:
                ax.barh(y[i], v, left=neg_base, color=c, height=0.62,
                        edgecolor="white", linewidth=0.3)
                neg_base += v
    ax.scatter(net, y, marker="D", s=9, color="black", zorder=5,
               linewidths=0)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Contribution to change in deaths, 1990–2023 "
                  "(% of 1990 deaths)")
    ax.tick_params(axis="y", length=0)


def fmt_minus(ax):
    ax.set_xticklabels([f"{t:g}".replace("-", "−")
                        for t in ax.get_xticks()])


def main():
    d = pd.read_csv(os.path.join(ROOT, "output", "tables",
                                 "decomposition_1990_2023.csv"))
    d = d[d.source == "official aggregate"].copy()

    reg = d[~d.location.isin(SDI5)].copy()  # Global + 21 region
    reg = reg.sort_values("total_change_pct_of_1990", ascending=False)
    sdi = d[d.location.isin(SDI5)].set_index("location").loc[SDI5].reset_index()

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(175 * MM, 160 * MM),
        gridspec_kw={"height_ratios": [22, 5.5], "hspace": 0.30})

    cols = ["pop_growth_pct_of_1990", "ageing_pct_of_1990",
            "epi_change_pct_of_1990"]
    stacked_signed_barh(
        ax1, reg["location"].tolist(),
        reg[cols].to_numpy(), [C_POP, C_AGE, C_EPI],
        reg["total_change_pct_of_1990"].to_numpy())
    labels_bold = ["Global"]
    for t in ax1.get_yticklabels():
        if t.get_text() in labels_bold:
            t.set_fontweight("bold")

    stacked_signed_barh(
        ax2, sdi["location"].tolist(),
        sdi[cols].to_numpy(), [C_POP, C_AGE, C_EPI],
        sdi["total_change_pct_of_1990"].to_numpy())

    xmax = max(ax1.get_xlim()[1], ax2.get_xlim()[1])
    xmin = min(ax1.get_xlim()[0], ax2.get_xlim()[0])
    for ax in (ax1, ax2):
        ax.set_xlim(xmin, xmax)
        fmt_minus(ax)

    handles = [
        mpl.patches.Patch(facecolor=C_POP, label="Population growth"),
        mpl.patches.Patch(facecolor=C_AGE, label="Population ageing"),
        mpl.patches.Patch(facecolor=C_EPI, label="Epidemiological change"),
        mpl.lines.Line2D([], [], marker="D", linestyle="none", color="black",
                         markersize=3, label="Net change"),
    ]
    ax1.legend(handles=handles, loc="lower right", fontsize=6,
               handlelength=1.2, labelspacing=0.4)

    for ax, lab in zip((ax1, ax2), ["a", "b"]):
        ax.text(-0.32, 1.01, lab, transform=ax.transAxes, fontsize=9,
                fontweight="bold", va="bottom", ha="left")

    fig.subplots_adjust(left=0.30, right=0.97, top=0.97, bottom=0.07)
    base = os.path.join(OUT, "fig3_decomposition")
    fig.savefig(base + ".svg", bbox_inches="tight")
    fig.savefig(base + ".pdf", bbox_inches="tight")
    fig.savefig(base + ".tiff", dpi=800, bbox_inches="tight",
                pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(base + ".png", dpi=300, bbox_inches="tight")
    print("OK ->", base)
    from panel_export import save_panels
    save_panels(fig, base, [("a", [ax1]), ("b", [ax2])])


if __name__ == "__main__":
    main()
