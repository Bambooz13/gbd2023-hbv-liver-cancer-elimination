# -*- coding: utf-8 -*-
"""19_fig4_apc.py — Figure 4: Global APC 四面板。

a) age curve (fitted age-specific rate, log 轴)
b) local drifts + net drift 参考线
c) period RR (ref 2009-2013)
d) cohort RR (ref 1959 出生队列; 标签=五年格点中点四舍五入)
契约: 180 mm 宽, 7 pt Arial, SVG/PDF/TIFF600/PNG。
数据: output/tables/apc_global_detail.csv, apc_netdrift.csv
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
C_MAIN = "#2E5A87"
C_REF = "#C76A6A"


def band(ax, x, est, lo, hi, color=C_MAIN):
    ax.plot(x, est, color=color, linewidth=1.2, marker="o", markersize=2.2,
            zorder=3)
    ax.fill_between(x, lo, hi, color=color, alpha=0.18, linewidth=0)


def fmt_neg(v):
    return f"{v:g}".replace("-", "−")


def main():
    d = pd.read_csv(os.path.join(ROOT, "output", "tables",
                                 "apc_global_detail.csv"))
    nd = pd.read_csv(os.path.join(ROOT, "output", "tables",
                                  "apc_netdrift.csv"))
    net = nd[nd.location == "Global"].iloc[0]

    fig, axes = plt.subplots(2, 2, figsize=(175 * MM, 130 * MM))
    (ax_a, ax_b), (ax_c, ax_d) = axes

    # a: age curve
    ac = d[d.component == "age_curve"]
    band(ax_a, ac.x, ac.est, ac.lo, ac.hi)
    ax_a.set_yscale("log")
    ax_a.set_xlabel("Age (years)")
    ax_a.set_ylabel("Mortality rate per 100,000\nperson-years (fitted)")

    # b: local drifts
    ld = d[d.component == "local_drift"]
    band(ax_b, ld.x, ld.est, ld.lo, ld.hi)
    ax_b.axhline(0, color="0.6", linewidth=0.6, linestyle=":")
    ax_b.axhline(net.net_drift, color=C_REF, linewidth=0.9,
                 linestyle="--")
    ax_b.text(0.03, 0.97,
              f"Net drift {fmt_neg(round(net.net_drift, 2))}% "
              f"({fmt_neg(round(net.net_lo, 2))} to "
              f"{fmt_neg(round(net.net_hi, 2))}) per year",
              transform=ax_b.transAxes, fontsize=6, color=C_REF,
              va="top", ha="left")
    ax_b.set_xlabel("Age (years)")
    ax_b.set_ylabel("Local drift, % per year")

    # c: period RR
    pr = d[d.component == "period_rr"]
    band(ax_c, pr.x, pr.est, pr.lo, pr.hi)
    ax_c.axhline(1, color="0.6", linewidth=0.6, linestyle=":")
    ax_c.set_xlabel("Calendar period (midpoint)")
    ax_c.set_ylabel("Period rate ratio\n(detrended; ref 2009–2013)")

    # d: cohort RR
    cr = d[d.component == "cohort_rr"]
    band(ax_d, cr.x, cr.est, cr.lo, cr.hi)
    ax_d.axhline(1, color="0.6", linewidth=0.6, linestyle=":")
    ax_d.set_yscale("log")
    ax_d.set_xlabel("Birth cohort (midpoint)")
    ax_d.set_ylabel("Cohort rate ratio\n(detrended; ref 1959)")

    for ax, lab in zip([ax_a, ax_b, ax_c, ax_d], "abcd"):
        ax.text(-0.22, 1.04, lab, transform=ax.transAxes, fontsize=9,
                fontweight="bold", va="bottom")
        yt = ax.get_yticks()
        if ax in (ax_b,):
            ax.set_yticks(yt)
            ax.set_yticklabels([fmt_neg(round(t, 2)) for t in yt])

    fig.subplots_adjust(left=0.10, right=0.98, top=0.95, bottom=0.09,
                        hspace=0.45, wspace=0.32)
    base = os.path.join(OUT, "fig4_apc")
    fig.savefig(base + ".svg", bbox_inches="tight")
    fig.savefig(base + ".pdf", bbox_inches="tight")
    fig.savefig(base + ".tiff", dpi=800, bbox_inches="tight",
                pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(base + ".png", dpi=300, bbox_inches="tight")
    print("OK ->", base)
    from panel_export import save_panels
    save_panels(fig, base, [("a", [ax_a]), ("b", [ax_b]),
                            ("c", [ax_c]), ("d", [ax_d])])


if __name__ == "__main__":
    main()
