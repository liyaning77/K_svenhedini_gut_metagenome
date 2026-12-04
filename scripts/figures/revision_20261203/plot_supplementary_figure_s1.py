#!/usr/bin/env python3
"""Render Supplementary Figure S1 from frozen Online Resource 13 records."""
from collections import Counter
import textwrap

import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.text import Text

from render_common import DATA, FONT_DIR, plt, read_tsv, save_figure


COMPLETE = "#238B75"
PARTIAL = "#E9A23B"
UNDETECTED = "#9AA0A6"
INK = "#24323D"
MUTED = "#667681"
LIGHT = "#F5F7F8"
CELL = "#4C78A8"


def load_fonts() -> None:
    font_files = sorted(FONT_DIR.glob("arial*.ttf"))
    if not font_files:
        raise FileNotFoundError(f"Arial fonts not found in {FONT_DIR}")
    for font_file in font_files:
        font_manager.fontManager.addfont(str(font_file))
    if "Arial" not in {f.name for f in font_manager.fontManager.ttflist}:
        raise RuntimeError("Arial did not register with Matplotlib")
    mpl.rcParams.update(
        {
            "font.family": "Arial",
            "font.sans-serif": ["Arial"],
            "font.size": 9,
            "axes.unicode_minus": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "savefig.facecolor": "white",
        }
    )


def rounded_box(ax, x, y, w, h, text, fc="white", ec=INK, lw=1.0,
                fontsize=8.2, linestyle="solid", radius=0.02, color=INK,
                weight="normal", zorder=3, ha="center"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.006,rounding_size={radius}",
        transform=ax.transAxes, fc=fc, ec=ec, lw=lw, linestyle=linestyle,
        zorder=zorder,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, transform=ax.transAxes,
            ha=ha, va="center", fontsize=fontsize, color=color,
            weight=weight, zorder=zorder + 1, linespacing=1.15)
    return box


def title(ax, panel, text):
    ax.text(0.0, 1.015, panel, fontsize=14, weight="bold", color=INK,
            transform=ax.transAxes, va="bottom")
    ax.text(0.075, 1.015, text, fontsize=12, weight="bold", color=INK,
            transform=ax.transAxes, va="bottom")


def coverage_label(row, required_steps=False):
    steps = f"{row['steps_satisfied']}/{row['steps_total']}"
    status = row["status"].capitalize()
    if required_steps:
        return f"{status} ({steps} required steps)"
    return f"{status} {steps}"


def module_text(row):
    function = row["name"].replace("=>", "→").replace("CO2", r"CO$_2$")
    function = textwrap.fill(function, width=46)
    return f"{row['module']}\n{function}\n{coverage_label(row)}"


def draw_aromatic(ax, summary, background):
    title(ax, "a", "Aromatic-compound evidence boundaries")
    rounded_box(
        ax, 0.02, 0.60, 0.22, 0.20, "Lignin-containing\nplant material",
        fc="#F8F2EA", ec="#9B7042", lw=1.4, fontsize=10.2,
        weight="bold", color="#80572E",
    )
    central_box = rounded_box(
        ax, 0.35, 0.57, 0.30, 0.26,
        "No evidence for\nlignin-specific initial\ndepolymerization",
        fc="#F7F7F7", ec=UNDETECTED, lw=1.4, fontsize=9.6,
        linestyle="--", weight="bold", color=INK,
    )
    central_text = ax.texts[-1]
    rounded_box(
        ax, 0.77, 0.60, 0.21, 0.20, "Aromatic\nintermediates",
        fc="#EEF4F8", ec=CELL, lw=1.4, fontsize=10.2,
        weight="bold", color=CELL,
    )

    rounded_box(
        ax, 0.13, 0.38, 0.34, 0.15,
        "129 DyP/laccase candidates\nBroad candidates only\nnot lignin-specific proof",
        fc="white", ec=PARTIAL, lw=1.1, fontsize=8.8, linestyle="--",
    )
    rounded_box(
        ax, 0.53, 0.38, 0.34, 0.15,
        "26 CE15/LCC-associated genes\nLignin–carbohydrate-complex\ncontext only",
        fc="white", ec=PARTIAL, lw=1.1, fontsize=8.8, linestyle=":",
    )

    ax.text(
        0.02, 0.30, "Strict aromatic-transformation Modules (n = 23)",
        transform=ax.transAxes, fontsize=10.0, weight="bold", color=INK,
    )
    total = sum(summary.values())
    x0, y0, width, height = 0.02, 0.205, 0.82, 0.075
    x = x0
    for status, color, label in [
        ("complete", COMPLETE, "8 Complete"),
        ("partial", PARTIAL, "13 Partial"),
        ("undetected", UNDETECTED, "2"),
    ]:
        segment = width * summary[status] / total
        ax.add_patch(
            Rectangle(
                (x, y0), segment, height, transform=ax.transAxes,
                fc=color, ec="white", lw=1.0,
            )
        )
        ax.text(
            x + segment / 2, y0 + height / 2, label,
            transform=ax.transAxes, ha="center", va="center", fontsize=9.2,
            weight="bold", color="white" if status != "partial" else INK,
        )
        x += segment
    ax.text(
        x0 + width + 0.014, y0 + height / 2, "Undetected",
        transform=ax.transAxes, va="center", fontsize=8.8, color=MUTED,
    )

    rounded_box(
        ax, 0.02, 0.055, 0.96, 0.095,
        f"M00039 · Monolignol biosynthesis background · {coverage_label(background)}\n"
        "Shown separately; excluded from the strict 23-Module set",
        fc="#F5F6F7", ec=UNDETECTED, lw=1.0, fontsize=9.2,
        color=INK, weight="bold",
    )
    return central_box, central_text


def validate_central_padding(fig, box, text) -> tuple[float, float, float, float]:
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    box_bounds = box.get_window_extent(renderer)
    text_bounds = text.get_window_extent(renderer)
    padding = (
        text_bounds.x0 - box_bounds.x0,
        box_bounds.x1 - text_bounds.x1,
        text_bounds.y0 - box_bounds.y0,
        box_bounds.y1 - text_bounds.y1,
    )
    # Require at least 8 rendered pixels on every side at the validation DPI.
    if min(padding) < 8.0:
        raise RuntimeError(f"Central text padding check failed: {padding}")
    return padding


def draw_methanogenesis(ax, modules, markers):
    title(ax, "b", "Methanogenesis evidence boundaries")
    ax.text(0.0, 0.91, "Pathway Modules", transform=ax.transAxes,
            fontsize=10.2, weight="bold", color=INK)
    positions = {
        "M00356": (0.00, 0.70), "M00357": (0.51, 0.70),
        "M00563": (0.00, 0.50), "M00567": (0.51, 0.50),
    }
    for module, (x, y) in positions.items():
        rounded_box(ax, x, y, 0.48, 0.19, module_text(modules[module]),
                    fc="#FFF7E8", ec=PARTIAL, lw=1.1,
                    fontsize=8.7, color=INK, ha="center")

    ax.text(0.0, 0.42, "mcr annotation-level fragments", transform=ax.transAxes,
            fontsize=10.2, weight="bold", color=INK)
    rounded_box(
        ax, 0.0, 0.235, 0.98, 0.15,
        f"Four short fragments: {markers}\n"
        "No conserved-domain support\n"
        "No MAG assignment",
        fc="#F6F6F6", ec=UNDETECTED, lw=1.1, fontsize=9.0,
        linestyle="--", color=INK,
    )
    rounded_box(
        ax, 0.0, 0.035, 0.98, 0.15,
        f"M00617 — {coverage_label(modules['M00617'], required_steps=True)}\n"
        "Each of the four alternative pathway Modules is partial.\n"
        "The nested OR therefore has no complete alternative.",
        fc="#F5F6F7", ec=UNDETECTED, lw=1.1, fontsize=9.0,
        color=INK, weight="bold",
    )

    for patch in ax.patches:
        patch.set_clip_on(False)


def intersection(a, b):
    return max(0.0, min(a.x1, b.x1) - max(a.x0, b.x0)), max(0.0, min(a.y1, b.y1) - max(a.y0, b.y0))


def validate_layout(fig):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    width, height = fig.canvas.get_width_height()
    texts = [item for item in fig.findobj(Text) if item.get_visible() and item.get_text().strip()]
    assert min(item.get_fontsize() for item in texts) >= 8.7
    for item in texts:
        box = item.get_window_extent(renderer)
        assert box.x0 >= -0.5 and box.y0 >= -0.5 and box.x1 <= width + 0.5 and box.y1 <= height + 0.5, item.get_text()
    overlaps = []
    for index, first in enumerate(texts):
        box_a = first.get_window_extent(renderer).expanded(0.99, 0.95)
        for second in texts[index + 1:]:
            if first.axes is not second.axes:
                continue
            dx, dy = intersection(box_a, second.get_window_extent(renderer).expanded(0.99, 0.95))
            if dx > 1.0 and dy > 1.0:
                overlaps.append((first.get_text(), second.get_text(), dx, dy))
    assert not overlaps, overlaps[:5]
    return len(texts), min(item.get_fontsize() for item in texts)


def main():
    modules = {row["module"]: row for row in read_tsv(DATA / "S1" / "OR13_S1_modules.tsv")}
    summary = Counter(row["status"] for row in read_tsv(DATA / "S1" / "OR13_strict_aromatic_23.tsv"))
    assert summary == {"complete": 8, "partial": 13, "undetected": 2}
    alternatives = read_tsv(DATA / "S1" / "OR13_M00617_nested_reference_checks.tsv")
    parent = modules["M00617"]
    assert {row["reference"] for row in alternatives} == set(parent["definition"].split(","))
    for row in alternatives:
        child = modules[row["reference"]]
        assert row["reference_complete"] == "False" and child["status"] == "partial"
        assert row["parent_step_state"] == "missing"
        assert (child["steps_satisfied"], child["steps_total"]) == (
            row["child_satisfied"], row["child_required"],
        )
    assert coverage_label(parent, required_steps=True) == "Undetected (0/1 required steps)"

    fragments = read_tsv(DATA / "S1" / "OR13_mcr_fragments.tsv")
    assert all(row["domain_status"] == "no_frozen_domain_hit" and not row["mag_assignment"] for row in fragments)
    marker_labels = []
    for marker in ("mcrA", "mcrB", "mcrG"):
        lengths = [row["protein_length_aa"] for row in fragments if row["marker"] == marker]
        marker_labels.append(f"{marker} ({' and '.join(lengths)} aa)")
    markers = ", ".join(marker_labels)

    load_fonts()
    plt.rcParams.update({
        "savefig.bbox": None,
        "mathtext.fontset": "custom",
        "mathtext.rm": "Arial",
        "mathtext.it": "Arial:italic",
        "mathtext.bf": "Arial:bold",
        "mathtext.cal": "Arial",
        "mathtext.fallback": None,
    })
    figure = plt.figure(figsize=(170 / 25.4, 235 / 25.4), facecolor="white")
    ax_a = figure.add_axes([0.075, 0.545, 0.86, 0.40])
    ax_b = figure.add_axes([0.075, 0.055, 0.86, 0.42])
    for axis in (ax_a, ax_b):
        axis.set_xlim(0, 1)
        axis.set_ylim(0, 1)
        axis.axis("off")
    central_box, central_text = draw_aromatic(ax_a, summary, modules["M00039"])
    draw_methanogenesis(ax_b, modules, markers)
    validate_layout(figure)
    validate_central_padding(figure, central_box, central_text)
    save_figure(figure, "Supplementary_Figure_S1")


if __name__ == "__main__":
    main()
