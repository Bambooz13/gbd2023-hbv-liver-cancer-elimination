# Shared helper: export individual panels of a multi-panel matplotlib figure
# as separate submission files (Liver Int: each panel of a multi-panel figure
# as a separate file). Panel label texts attached to an Axes (transAxes) are
# captured automatically by the tight bbox.
import os

from matplotlib.transforms import Bbox

MM = 1 / 25.4


def save_panels(fig, stem, panels, dpi=800, pad_mm=2.0):
    """panels: list of (suffix, [axes...]) -> <stem>_<suffix>.tiff/.png.

    The crop box is the union of each axes' tight bbox (includes titles,
    tick labels, and ax.text labels), padded by pad_mm on all sides.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    out = []
    for suffix, axes in panels:
        boxes = [ax.get_tightbbox(renderer).transformed(
            fig.dpi_scale_trans.inverted()) for ax in axes]
        union = Bbox.union(boxes).padded(pad_mm * MM)
        fig.savefig(f"{stem}_{suffix}.tiff", dpi=dpi, bbox_inches=union)
        fig.savefig(f"{stem}_{suffix}.png", dpi=300, bbox_inches=union)
        out.append(os.path.basename(f"{stem}_{suffix}"))
    print("panels:", ", ".join(out))
