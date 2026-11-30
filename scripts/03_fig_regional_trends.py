# -*- coding: utf-8 -*-
"""03_fig_regional_trends.py — 21 GBD 区域 ASR 趋势小倍数图 (男/女, 1990-2023)。

每个 measure (Deaths/Incidence/DALYs) 各出一张 4x6 网格图。
版式契约: 宽 180 mm (双栏满幅, 不会被期刊再缩放), 字号 7 pt, 自由 y 轴,
          男/女两线 + 95% UI 色带, 面板按 2023 年男女均值 ASR 降序排列。
输出: output/figures/fig_trends_<measure>.{svg,pdf,tiff,png}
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
TIDY = os.path.join(ROOT, "output", "clean", "burden_regional_tidy.csv")
OUT = os.path.join(ROOT, "output", "figures")
os.makedirs(OUT, exist_ok=True)

COL = {"Male": "#3b6fa0", "Female": "#c25757"}
YLAB = {
    "Deaths": "ASMR (per 100,000)",
    "Incidence": "ASIR (per 100,000)",
    "DALYs": "ASDR (per 100,000)",
}
MM = 1 / 25.4  # mm -> inch


def save_pub(fig, stem, dpi=600):
    fig.savefig(stem + ".svg")
    fig.savefig(stem + ".pdf")
    fig.savefig(stem + ".tiff", dpi=dpi)
    fig.savefig(stem + ".png", dpi=300)  # QA 预览


def draw(asr, measure):
    d = asr[asr["measure"] == measure]
    order = (d[d["year"] == 2023].groupby("location")["val"].mean()
             .sort_values(ascending=False).index.tolist())

    ncol, nrow = 4, 6
    fig, axes = plt.subplots(
        nrow, ncol, figsize=(7.087, 7.874), sharex=True)  # 180 mm x 200 mm
    axes = axes.ravel()

    for i, region in enumerate(order):
        ax = axes[i]
        for sex in ("Male", "Female"):
            g = d[(d["location"] == region) & (d["sex"] == sex)].sort_values("year")
            ax.fill_between(g["year"], g["lower"], g["upper"],
                            color=COL[sex], alpha=0.15, linewidth=0)
            ax.plot(g["year"], g["val"], color=COL[sex], linewidth=1.0,
                    label=sex if i == 0 else None)
        ax.set_title(region, pad=2)
        ax.set_ylim(bottom=0)
        ax.locator_params(axis="y", nbins=3)
        ax.set_xticks([1990, 2005, 2023])
        ax.tick_params(length=2, pad=1)

    for j in range(len(order), nrow * ncol):
        axes[j].set_visible(False)

    # sharex 只在最末行显示年份标签; 末行不满时, 每列最下方的可见面板补显示
    for c in range(ncol):
        vis = [r for r in range(nrow) if r * ncol + c < len(order)]
        if vis:
            axes[vis[-1] * ncol + c].xaxis.set_tick_params(labelbottom=True)

    fig.supylabel(YLAB[measure], fontsize=7, x=0.005)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=2,
               bbox_to_anchor=(0.99, 1.0))
    fig.subplots_adjust(left=0.07, right=0.99, top=0.95, bottom=0.04,
                        hspace=0.55, wspace=0.30)
    stem = os.path.join(OUT, f"fig_trends_{measure.lower()}")
    save_pub(fig, stem)
    plt.close(fig)
    print(f"OK {stem} regions={len(order)}")


def main():
    df = pd.read_csv(TIDY)
    df = df[df["location"] != "Global"]  # 全球趋势另图呈现, 此图仅 21 区域
    asr = df[(df["age"] == "Age-standardized") & (df["metric"] == "Rate")]
    for m in ("Deaths", "Incidence", "DALYs"):
        draw(asr, m)


if __name__ == "__main__":
    main()
