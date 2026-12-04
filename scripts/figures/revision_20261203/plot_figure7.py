#!/usr/bin/env python3
"""Render the 170-mm Biologia Figure 7 from frozen primary/exploratory bin tables."""

from __future__ import annotations

import csv
import hashlib
from decimal import Decimal
from pathlib import Path

from render_common import DATA, FONT_DIR, REPO, plt, save_figure

from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.text import Text


FIGURE_DATA = DATA / "Figure7"
PRIMARY_QC = REPO / "data" / "small_summary_tables" / "mag_qc_summary.tsv"
PRIMARY_FUNCTION = DATA / "prod_mag_functional_summary.tsv"
EXPLORATORY = DATA / "posthoc_mag_7C_restricted.tsv"
ASSEMBLY_DISPLAY = FIGURE_DATA / "assembly_statistics_display.tsv"

FROZEN_HASHES = {
    PRIMARY_QC: "9c4e3af4dcf0c5d8ba8e91aca7a718195ecd1974c310067dd47d1d42e7c2a012",
    PRIMARY_FUNCTION: "3fdaab332f650f0eaae9d1ce066adbdc209df779368926c8d1fc76d8fee4d98e",
    EXPLORATORY: "a6aebd868830867415e577bf0b9941ed52b410de2a287efd386acb0d1d46539a",
}

EXPECTED_PRIMARY = {
    "bin.15": (59.03, 2.76, "Frigididesulfovibrio", 30, 13),
    "bin.2": (53.21, 8.97, "Pseudomonas", 53, 20),
    "bin.23": (50.99, 0.75, "Mycobacterium", 95, 29),
}
EXPECTED_EXPLORATORY = {
    "maxbin2_mb.002": ("MaxBin2", 54.90, 8.17, "Pseudomonadota / Enterobacteriaceae"),
    "semibin2_SemiBin_23": ("SemiBin2", 57.39, 5.64, "Actinomycetota / JAJYRW01"),
}

INK = "#24323D"
MUTED = "#657681"
GRID = "#DCE3E7"
PRIMARY_COLOR = "#A8B0B5"
HIGHLIGHT = "#D55E00"
OPERATIONAL = "#3977B5"
REFERENCE = "#2A9D8F"
EXPLORATORY_COLOR = "#7868A6"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_tsv(path: Path):
    with path.open(encoding="utf-8", newline="") as handle:
        lines = [line for line in handle if not line.startswith("#")]
        return list(csv.DictReader(lines, delimiter="\t"))


def register_fonts():
    for filename in ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"):
        path = FONT_DIR / filename
        if not path.exists():
            raise FileNotFoundError(path)
        font_manager.fontManager.addfont(str(path))
    plt.rcParams.update(
        {
            "font.family": "Arial",
            "font.sans-serif": ["Arial"],
            "font.size": 8.0,
            "axes.titlesize": 9.0,
            "axes.labelsize": 8.0,
            "xtick.labelsize": 8.0,
            "ytick.labelsize": 8.0,
            "legend.fontsize": 8.0,
            "axes.linewidth": 0.7,
            "xtick.major.width": 0.7,
            "ytick.major.width": 0.7,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )


def genus_from_gtdb(value: str) -> str:
    for field in value.split(";"):
        if field.startswith("g__"):
            return field[3:]
    return ""


def load_and_validate():
    for path, expected_hash in FROZEN_HASHES.items():
        assert sha256(path) == expected_hash, f"Frozen source changed: {path}"

    primary = read_tsv(PRIMARY_QC)
    function = read_tsv(PRIMARY_FUNCTION)
    exploratory = read_tsv(EXPLORATORY)
    assert len(primary) == 86
    assert len(function) == 3
    assert len(exploratory) == 2

    function_lookup = {row["MAG"]: row for row in function}
    primary_lookup = {row["bin"]: row for row in primary}
    operational = []
    for row in primary:
        completeness = float(row["completeness"])
        contamination = float(row["contamination"])
        if completeness >= 50 and contamination < 10:
            operational.append(row["bin"])
    assert set(operational) == set(EXPECTED_PRIMARY)
    assert len(operational) == 3

    for bin_id, (comp, cont, genus, cazy, cgc) in EXPECTED_PRIMARY.items():
        q = primary_lookup[bin_id]
        f = function_lookup[bin_id]
        assert float(q["completeness"]) == comp == float(f["completeness"])
        assert float(q["contamination"]) == cont == float(f["contamination"])
        assert genus_from_gtdb(q["gtdbtk_classification"]) == genus
        assert int(f["cazyme_genes"]) == cazy
        assert int(f["CGC_count"]) == cgc

    for row in exploratory:
        expected = EXPECTED_EXPLORATORY[row["post_hoc_MAG"]]
        assert row["source_binner"] == expected[0]
        assert float(row["completeness"]) == expected[1]
        assert float(row["contamination"]) == expected[2]
        assert expected[1] >= 50 and expected[2] < 10
    assembly = read_tsv(ASSEMBLY_DISPLAY)
    assert [row["primary_bin"] for row in assembly] == list(EXPECTED_PRIMARY)
    for row in assembly:
        frozen = function_lookup[row["primary_bin"]]
        # Check the already approved manuscript formatting against the frozen table.
        size_mbp = Decimal(frozen["genome_size_bp"]).scaleb(-6)
        assert row["assembly_size_mbp"] == f"{size_mbp:.2f}"
        assert row["n50_bp"] == f"{int(frozen['N50']):,}"
        assert row["contigs"] == frozen["n_contigs"]
    return primary, exploratory, assembly


def panel_label(fig, x, y, label):
    fig.text(x, y, label, fontsize=12, weight="bold", color=INK, va="top")


def draw_panel_a(ax, primary):
    selected = set(EXPECTED_PRIMARY)
    for row in primary:
        comp = float(row["completeness"])
        cont = float(row["contamination"])
        is_selected = row["bin"] in selected
        ax.scatter(
            comp,
            cont,
            s=55 if is_selected else 25,
            facecolor=HIGHLIGHT if is_selected else PRIMARY_COLOR,
            edgecolor=INK if is_selected else "white",
            linewidth=0.6 if is_selected else 0.35,
            alpha=1.0 if is_selected else 0.82,
            zorder=4 if is_selected else 2,
        )

    # Threshold regions/lines are descriptive overlays, not additional filtering.
    ax.add_patch(Rectangle((50, 0), 50, 10, facecolor=OPERATIONAL, alpha=0.07, edgecolor="none", zorder=0))
    ax.axvline(50, color=OPERATIONAL, linestyle=(0, (4, 3)), linewidth=1.0, zorder=1)
    ax.axhline(10, color=OPERATIONAL, linestyle=(0, (4, 3)), linewidth=1.0, zorder=1)
    ax.axvline(90, color=REFERENCE, linestyle=(0, (1.5, 2.2)), linewidth=1.0, zorder=1)
    ax.axhline(5, color=REFERENCE, linestyle=(0, (1.5, 2.2)), linewidth=1.0, zorder=1)

    label_offsets = {"bin.15": (7, 7), "bin.2": (7, 7), "bin.23": (7, 7)}
    for row in primary:
        if row["bin"] in selected:
            ax.annotate(
                row["bin"],
                (float(row["completeness"]), float(row["contamination"])),
                xytext=label_offsets[row["bin"]],
                textcoords="offset points",
                fontsize=8.0,
                weight="bold",
                color=INK,
                ha="left",
                va="bottom",
            )

    ax.set_xlim(0, 100)
    ax.set_ylim(-3, 100)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("Completeness (%)")
    ax.set_ylabel("Contamination (%)")
    ax.set_title("Quality estimates for 86 primary bins", loc="left", weight="bold", pad=7)
    ax.grid(color=GRID, linewidth=0.55, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(
        handles=[
            Line2D([], [], marker="o", linestyle="none", markerfacecolor=HIGHLIGHT, markeredgecolor=INK,
                   label="3 primary bins meeting operational threshold"),
            Line2D([], [], marker="o", linestyle="none", markerfacecolor=PRIMARY_COLOR, markeredgecolor="white",
                   label="Other primary bins"),
            Line2D([], [], color=OPERATIONAL, linestyle=(0, (4, 3)),
                   label="Operational: completeness ≥50%, contamination <10%"),
            Line2D([], [], color=REFERENCE, linestyle=(0, (1.5, 2.2)),
                   label="Reference: completeness ≥90%, contamination <5%"),
        ],
        frameon=True,
        facecolor="white",
        edgecolor="none",
        framealpha=0.96,
        loc="upper left",
        bbox_to_anchor=(0.01, 0.99),
        ncol=1,
        columnspacing=1.2,
        handletextpad=0.5,
        borderaxespad=0.2,
    )


def style_table(table, header_color, highlight_last=False):
    table.auto_set_font_size(False)
    table.set_fontsize(8.0)
    table.scale(1.0, 1.62)
    for (row, col), cell in table.get_celld().items():
        cell.PAD = 0.055
        cell.set_linewidth(0.5)
        if row == 0:
            cell.set_facecolor(header_color)
            cell.set_text_props(weight="bold", color=INK)
            cell.set_edgecolor("white")
        else:
            cell.set_facecolor("white")
            cell.set_edgecolor(GRID)
    if highlight_last:
        max_row = max(row for row, _ in table.get_celld())
        max_col = max(col for _, col in table.get_celld())
        for row in range(1, max_row + 1):
            table[row, max_col].set_facecolor("#EAF5F2")
            table[row, max_col].set_text_props(color="#237A6E", weight="bold")


def draw_panel_b(ax):
    ax.axis("off")
    ax.set_title("Primary bins meeting the operational threshold", loc="left", weight="bold", pad=7)
    headers = ["Primary bin", "Taxonomy (genus)", "Completeness\n(%)", "Contamination\n(%)", "CAZyme\ngenes", "Candidate\nCGCs"]
    rows = []
    for bin_id in ("bin.15", "bin.2", "bin.23"):
        comp, cont, genus, cazy, cgc = EXPECTED_PRIMARY[bin_id]
        rows.append([bin_id, genus, f"{comp:.2f}", f"{cont:.2f}", f"{cazy}", f"{cgc}"])
    table = ax.table(
        cellText=rows,
        colLabels=headers,
        cellLoc="center",
        colWidths=[0.13, 0.25, 0.15, 0.15, 0.15, 0.14],
        bbox=[0.0, 0.0, 1.0, 0.86],
    )
    style_table(table, "#E8F0F7")
    for row in range(1, 4):
        table[row, 1].set_text_props(fontstyle="italic")


def draw_assembly_statistics(ax, assembly):
    ax.axis("off")
    ax.set_title("Assembly statistics", loc="left", weight="bold", pad=5)
    table = ax.table(
        cellText=[
            [row["primary_bin"], row["assembly_size_mbp"], row["n50_bp"], row["contigs"]]
            for row in assembly
        ],
        colLabels=["Primary bin", "Assembly size (Mbp)", "N50 (bp)", "Contigs"],
        cellLoc="center",
        colWidths=[0.2, 0.32, 0.24, 0.24],
        bbox=[0.0, 0.0, 1.0, 0.92],
    )
    style_table(table, "#E8F0F7")


def draw_panel_c(ax, exploratory):
    ax.axis("off")
    ax.set_title("Exploratory multi-binner bins (reported separately)", loc="left", weight="bold", pad=7)
    headers = ["Exploratory\nbin", "Binner", "GTDB taxonomy", "Completeness\n(%)", "Contamination\n(%)", "Operational\nassessment"]
    display_ids = {"maxbin2_mb.002": "mb.002", "semibin2_SemiBin_23": "SemiBin_23"}
    rows = []
    lookup = {row["post_hoc_MAG"]: row for row in exploratory}
    for bin_id in ("maxbin2_mb.002", "semibin2_SemiBin_23"):
        source, comp, cont, taxonomy = EXPECTED_EXPLORATORY[bin_id]
        assert lookup[bin_id]["source_binner"] == source
        rows.append([display_ids[bin_id], source, taxonomy.replace(" / ", " /\n"), f"{comp:.2f}", f"{cont:.2f}", "Meets operational\nthreshold"])
    table = ax.table(
        cellText=rows,
        colLabels=headers,
        cellLoc="center",
        colWidths=[0.135, 0.11, 0.22, 0.16, 0.17, 0.205],
        bbox=[0.0, 0.12, 1.0, 0.85],
    )
    style_table(table, "#EEEAF7", highlight_last=True)
    ax.text(
        0.0,
        0.0,
        "Separate from the 86 primary bins; not included in the CAZyme/CGC comparison.",
        transform=ax.transAxes,
        fontsize=8.0,
        color=MUTED,
        ha="left",
        va="bottom",
    )


def draw_figure(primary, exploratory, assembly):
    previous_height_mm = 190
    added_height_mm = 34
    height_mm = previous_height_mm + added_height_mm
    fig = plt.figure(figsize=(170 / 25.4, height_mm / 25.4), facecolor="white")

    # Keep panels a and b at their original physical positions from the top.
    def top_anchored(y):
        return (y * previous_height_mm + added_height_mm) / height_mm

    # Preserve the physical size and bottom margin of panel c.
    def scale_height(fraction):
        return fraction * previous_height_mm / height_mm

    ax_a = fig.add_axes([0.115, top_anchored(0.525), 0.835, scale_height(0.405)])
    ax_b = fig.add_axes([0.075, top_anchored(0.285), 0.875, scale_height(0.165)])
    ax_assembly = fig.add_axes([0.075, (height_mm - 170) / height_mm, 0.875, 26 / height_mm])
    ax_c = fig.add_axes([0.075, scale_height(0.055), 0.875, scale_height(0.165)])
    panel_label(fig, 0.035, top_anchored(0.955), "a")
    panel_label(fig, 0.035, top_anchored(0.470), "b")
    panel_label(fig, 0.035, scale_height(0.240), "c")
    draw_panel_a(ax_a, primary)
    draw_panel_b(ax_b)
    draw_assembly_statistics(ax_assembly, assembly)
    draw_panel_c(ax_c, exploratory)
    return fig


def intersections(a, b):
    return max(0.0, min(a.x1, b.x1) - max(a.x0, b.x0)), max(0.0, min(a.y1, b.y1) - max(a.y0, b.y0))


def validate_layout(fig):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    width, height = fig.canvas.get_width_height()
    texts = [item for item in fig.findobj(Text) if item.get_visible() and item.get_text().strip()]
    minimum = min(item.get_fontsize() for item in texts)
    assert minimum >= 8.0
    for item in texts:
        box = item.get_window_extent(renderer)
        assert box.x0 >= -0.5 and box.y0 >= -0.5 and box.x1 <= width + 0.5 and box.y1 <= height + 0.5, f"Clipped: {item.get_text()}"
    overlaps = []
    for index, first in enumerate(texts):
        if first.axes is None:
            continue
        box_a = first.get_window_extent(renderer).expanded(0.99, 0.94)
        for second in texts[index + 1 :]:
            if first.axes is not second.axes:
                continue
            dx, dy = intersections(box_a, second.get_window_extent(renderer).expanded(0.99, 0.94))
            if dx > 1.0 and dy > 1.0:
                # Matplotlib tables manage their own cell geometry; those text pairs
                # are also inspected in the rendered preview.
                if first.get_text() in {"0", "20", "40", "60", "80", "100"} and second.get_text() in {"0", "20", "40", "60", "80", "100"}:
                    continue
                overlaps.append((first.get_text(), second.get_text(), dx, dy))
    assert not overlaps, overlaps[:10]
    return {"text_objects": len(texts), "minimum_font_pt": minimum, "overlaps": len(overlaps)}


def main():
    register_fonts()
    primary, exploratory, assembly = load_and_validate()
    fig = draw_figure(primary, exploratory, assembly)
    report = validate_layout(fig)
    renderer = fig.canvas.get_renderer()
    for ax, padding_pt in zip(fig.axes[1:], (0, 2, 3)):
        table = ax.tables[0]
        pad = padding_pt * fig.dpi / 72
        for cell in table.get_celld().values():
            frame = cell.get_window_extent(renderer)
            label = cell.get_text().get_window_extent(renderer)
            assert (frame.x0 + pad <= label.x0 and label.x1 <= frame.x1 - pad
                    and frame.y0 + pad <= label.y0 and label.y1 <= frame.y1 - pad), cell.get_text().get_text()
    save_figure(fig, "Figure7")
    print("PASS: frozen primary-bin, assembly, and exploratory-bin values verified")
    print("PASS: layout", report)


if __name__ == "__main__":
    main()
