#!/usr/bin/env python3
"""Render the final Biologia Figure 3 revision.

Figure 3 only. Online Resource 5 is read directly from its XLSX container
using the Python standard library. KEGG Module values come from frozen,
already-audited tables. No metagenomic analysis is run by this script.
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


from render_common import DATA, FONT_DIR, REPO

OR5_XLSX = (
    REPO / "online_resources" / "Online_Resource_05_annotation_statistics_and_identifier_distributions.xlsx"
)
OR13_MODULES = DATA / "KEGG_Module_status_583.tsv"
FOCUS_STATUS = DATA / "Figure3" / "panel_B_module_status.tsv"
FOCUS_ROWS = DATA / "Figure3" / "panel_B_module_rows.tsv"
ENZYME_AUDIT = DATA / "Figure3" / "module_status_crosscheck.tsv"

HEXOSE_PROXY = "Hexose-monomer-utilisation proxy group"
PENTOSE_HEXOSE_PROXY = "Pentose-/hexose-monomer-utilisation proxy group"

DENOMINATOR = 988_084
EGGNOG_ANNOTATED = 773_034

INK = "#24323D"
MUTE = "#657681"
BLUE = "#3977B5"
BLUE_DARK = "#245B8E"
GREEN = "#5A9B78"
UNKNOWN = "#9AA0A6"
COMPLETE = "#238B75"
PARTIAL = "#E9A23B"
UNDETECTED = "#9AA0A6"
GRID = "#DCE2E6"

XML_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG_REL_NS = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def register_fonts() -> None:
    for filename in ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"):
        path = FONT_DIR / filename
        if not path.exists():
            raise FileNotFoundError(f"Required font missing: {path}")
        font_manager.fontManager.addfont(str(path))
    plt.rcParams.update(
        {
            "font.family": "Arial",
            "font.sans-serif": ["Arial"],
            "font.size": 8.0,
            "axes.labelsize": 8.0,
            "xtick.labelsize": 8.0,
            "ytick.labelsize": 8.0,
            "legend.fontsize": 8.0,
            "axes.linewidth": 0.65,
            "xtick.major.width": 0.65,
            "ytick.major.width": 0.65,
            "xtick.major.size": 2.7,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )


def column_index(cell_reference: str) -> int:
    letters = re.match(r"[A-Z]+", cell_reference).group(0)
    index = 0
    for letter in letters:
        index = index * 26 + ord(letter) - 64
    return index - 1


def read_xlsx_sheet(path: Path, sheet_name: str) -> list[dict[str, str]]:
    """Read an inline-string/numeric XLSX worksheet without third-party packages."""
    with ZipFile(path) as archive:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        relation_targets = {
            node.attrib["Id"]: node.attrib["Target"].lstrip("/")
            for node in relationships.findall(f"{PKG_REL_NS}Relationship")
        }
        sheet_target = None
        for sheet in workbook.findall(f".//{XML_NS}sheet"):
            if sheet.attrib["name"] == sheet_name:
                sheet_target = relation_targets[sheet.attrib[f"{REL_NS}id"]]
                break
        if sheet_target is None:
            raise KeyError(f"Worksheet not found: {sheet_name}")
        root = ET.fromstring(archive.read(sheet_target))

    matrix = []
    for row in root.findall(f".//{XML_NS}row"):
        values = {}
        for cell in row.findall(f"{XML_NS}c"):
            idx = column_index(cell.attrib["r"])
            inline = cell.find(f"{XML_NS}is")
            numeric = cell.find(f"{XML_NS}v")
            if inline is not None:
                value = "".join(inline.itertext())
            elif numeric is not None:
                value = numeric.text or ""
            else:
                value = ""
            values[idx] = value
        if values:
            width = max(values) + 1
            matrix.append([values.get(i, "") for i in range(width)])
    headers = matrix[0]
    return [dict(zip(headers, row + [""] * (len(headers) - len(row)))) for row in matrix[1:]]


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def load_and_validate():
    summary = read_xlsx_sheet(OR5_XLSX, "summary")
    cog24 = read_xlsx_sheet(OR5_XLSX, "COG_24")
    lookup = {row["annotation_scheme"]: row for row in summary}
    expected_counts = {
        "COG": 729_684,
        "GO": 225_920,
        "KEGG_Pathway": 321_565,
        "KO": 513_431,
        "EC": 274_183,
    }
    assert {key: int(lookup[key]["independent_genes_with_annotation"]) for key in expected_counts} == expected_counts
    assert {int(row["denominator_representative_genes"]) for row in summary} == {DENOMINATOR}
    assert {int(row["denominator_annotation_records"]) for row in summary} == {EGGNOG_ANNOTATED}

    coverage_rows = [
        ("eggNOG annotated", EGGNOG_ANNOTATED, 100 * EGGNOG_ANNOTATED / DENOMINATOR, BLUE_DARK),
        ("COG", 729_684, float(lookup["COG"]["coverage_of_representative_genes_pct"]), BLUE),
        ("KO", 513_431, float(lookup["KO"]["coverage_of_representative_genes_pct"]), BLUE),
        (
            "KEGG Pathway",
            321_565,
            float(lookup["KEGG_Pathway"]["coverage_of_representative_genes_pct"]),
            BLUE,
        ),
        ("EC", 274_183, float(lookup["EC"]["coverage_of_representative_genes_pct"]), BLUE),
        ("GO", 225_920, float(lookup["GO"]["coverage_of_representative_genes_pct"]), BLUE),
    ]
    assert [round(row[2], 2) for row in coverage_rows] == [78.24, 73.85, 51.96, 32.54, 27.75, 22.86]

    cog_top = sorted(cog24, key=lambda row: int(row["independent_gene_count"]), reverse=True)[:10]
    assert [row["category"] for row in cog_top] == ["S", "E", "G", "M", "L", "C", "P", "K", "J", "T"]
    assert [int(row["independent_gene_count"]) for row in cog_top] == [
        141_672,
        62_665,
        60_204,
        58_945,
        54_428,
        54_343,
        50_117,
        49_959,
        38_964,
        33_545,
    ]

    modules = read_tsv(OR13_MODULES)
    assert len(modules) == 583
    global_status = Counter(row["status"] for row in modules)
    assert global_status == Counter({"complete": 248, "partial": 209, "undetected": 126})

    status_rows = read_tsv(FOCUS_STATUS)
    focus_status = defaultdict(dict)
    for row in status_rows:
        focus_status[row["focus_area"]][row["status"]] = int(row["n_modules"])
        assert int(row["denominator_modules"]) == sum(
            int(candidate["n_modules"])
            for candidate in status_rows
            if candidate["focus_area"] == row["focus_area"]
        )
    expected_focus = {
        HEXOSE_PROXY: {"complete": 6, "partial": 0, "undetected": 0},
        PENTOSE_HEXOSE_PROXY: {"complete": 3, "partial": 2, "undetected": 0},
        "pectin_uronate": {"complete": 4, "partial": 2, "undetected": 0},
        "aromatic_transformation": {"complete": 8, "partial": 13, "undetected": 2},
        "fermentation_acetate": {"complete": 5, "partial": 0, "undetected": 0},
    }
    assert {key: dict(focus_status[key]) for key in expected_focus} == expected_focus

    detail_rows = read_tsv(FOCUS_ROWS)
    detail_aggregate = {}
    for focus in expected_focus:
        module_status = {
            row["module"]: row["status"]
            for row in detail_rows
            if focus in row["focus_area"].split(";")
        }
        detail_aggregate[focus] = dict(Counter(module_status.values()))
    for focus, expected in expected_focus.items():
        assert detail_aggregate[focus] == {key: value for key, value in expected.items() if value}

    module_lookup = {row["module"]: row for row in modules}
    assert all(module_lookup[row["module"]]["status"] == row["status"] for row in detail_rows)
    audit_rows = read_tsv(ENZYME_AUDIT)
    for row in audit_rows:
        final_row = module_lookup[row["module"]]
        assert all(row[field] == final_row[field] for field in ("status", "satisfied", "required"))
    audit_lookup = {row["module"]: row["status"] for row in audit_rows}
    audited_detail = [row for row in detail_rows if row["module"] in audit_lookup]
    assert len(audited_detail) == 36
    assert all(audit_lookup[row["module"]] == row["status"] for row in audited_detail)

    module_rows = [
        ("All Modules", *(global_status[state] for state in ("complete", "partial", "undetected"))),
        (HEXOSE_PROXY, 6, 0, 0),
        (PENTOSE_HEXOSE_PROXY, 3, 2, 0),
        ("Pectin/uronate", 4, 2, 0),
        ("Aromatic transformation", 8, 13, 2),
        ("Acetate/acetyl-CoA-related group", 5, 0, 0),
    ]
    return coverage_rows, cog_top, module_rows


def style_axis(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#7B858C")
    ax.tick_params(axis="y", length=0, pad=6)
    ax.grid(axis="x", color=GRID, linewidth=0.55, zorder=0)


def figure_panel_title(fig, letter: str, title: str, y: float) -> None:
    fig.text(0.055, y, letter, ha="left", va="center", fontsize=10.5, fontweight="bold", color=INK)
    fig.text(0.105, y, title, ha="left", va="center", fontsize=9.2, fontweight="bold", color=INK)


def draw_panel_a(fig, ax, rows) -> None:
    names = [row[0] for row in rows]
    counts = [row[1] for row in rows]
    percentages = [row[2] for row in rows]
    colors = [row[3] for row in rows]
    y = list(range(len(rows)))
    ax.barh(y, percentages, color=colors, edgecolor="none", height=0.66, zorder=3)
    ax.set_yticks(y, names, fontsize=8.0)
    ax.invert_yaxis()
    for ypos, count, pct in zip(y, counts, percentages):
        ax.text(
            pct + 1.3,
            ypos,
            f"{count:,} ({pct:.2f}%)",
            ha="left",
            va="center",
            fontsize=8.0,
            color=INK,
        )
    ax.set_xlim(0, 100)
    ax.set_xticks((0, 20, 40, 60, 80, 100))
    ax.set_xlabel("Coverage of 988,084 non-redundant representative genes (%)", labelpad=5)
    style_axis(ax)
    figure_panel_title(fig, "a", "Global annotation coverage", 0.965)
    fig.text(
        0.24,
        0.700,
        "Annotation schemes overlap; counts are not additive.",
        ha="left",
        va="center",
        fontsize=8.0,
        color=MUTE,
    )


def draw_panel_b(fig, ax, rows) -> None:
    names = [f"{row['category']}  {row['category_name']}" for row in rows]
    counts = [int(row["independent_gene_count"]) for row in rows]
    percentages = [float(row["percent_of_representative_genes"]) for row in rows]
    colors = [UNKNOWN if row["category"] == "S" else GREEN for row in rows]
    y = list(range(len(rows)))
    ax.barh(y, counts, color=colors, edgecolor="none", height=0.68, zorder=3)
    ax.set_yticks(y, names, fontsize=8.0)
    ax.invert_yaxis()
    for ypos, count, pct in zip(y, counts, percentages):
        ax.text(
            count + 2_200,
            ypos,
            f"{count:,} ({pct:.2f}%)",
            ha="left",
            va="center",
            fontsize=8.0,
            color=INK,
        )
    ax.set_xlim(0, 205_000)
    ax.set_xticks((0, 50_000, 100_000, 150_000, 200_000))
    ax.set_xlabel("Genes per COG category", labelpad=5)
    style_axis(ax)
    figure_panel_title(fig, "b", "Broad COG functional categories", 0.665)
    fig.text(
        0.40,
        0.300,
        "Top 10 overlapping COG categories; full set: Online Resource 5.",
        ha="left",
        va="center",
        fontsize=8.0,
        color=MUTE,
    )


def draw_panel_c(fig, ax, rows) -> None:
    wrapped_names = {
        HEXOSE_PROXY: "Hexose-monomer\nutilisation proxy",
        PENTOSE_HEXOSE_PROXY: "Pentose-/hexose-monomer\nutilisation proxy",
    }
    names = [wrapped_names.get(row[0], row[0]) for row in rows]
    y = list(range(len(rows)))
    ax.set_xlim(0, 100)
    ax.set_xticks((0, 20, 40, 60, 80, 100))
    ax.set_yticks(y, names, fontsize=8.0)
    ax.invert_yaxis()
    ax.set_xlabel("Module fraction (%)", labelpad=5)
    style_axis(ax)
    for ypos, (_, complete, partial, undetected) in zip(y, rows):
        total = complete + partial + undetected
        left = 0.0
        for count, color, text_color in (
            (complete, COMPLETE, "white"),
            (partial, PARTIAL, INK),
            (undetected, UNDETECTED, "white"),
        ):
            if count == 0:
                continue
            width = 100 * count / total
            ax.barh(ypos, width, left=left, height=0.58, color=color, edgecolor="none", zorder=3)
            ax.text(
                left + width / 2,
                ypos,
                f"{count}/{total}",
                ha="center",
                va="center",
                fontsize=8.0,
                fontweight="bold",
                color=text_color,
                zorder=4,
            )
            left += width
    ax.axhline(0.5, color="#C9D1D6", linewidth=0.7)
    ax.legend(
        handles=[
            Patch(facecolor=COMPLETE, label="Complete"),
            Patch(facecolor=PARTIAL, label="Partial"),
            Patch(facecolor=UNDETECTED, label="Undetected"),
        ],
        ncol=3,
        frameon=False,
        loc="lower left",
        bbox_to_anchor=(0.0, 1.06),
        borderaxespad=0.0,
        handlelength=1.4,
        columnspacing=2.0,
    )
    figure_panel_title(fig, "c", "KEGG Module coverage and selected functional groups", 0.275)


def make_figure():
    coverage_rows, cog_rows, module_rows = load_and_validate()
    fig = plt.figure(figsize=(170.0 / 25.4, 240.0 / 25.4), facecolor="white")
    ax_a = fig.add_axes((0.24, 0.758, 0.70, 0.167))
    ax_b = fig.add_axes((0.40, 0.355, 0.54, 0.27))
    ax_c = fig.add_axes((0.34, 0.065, 0.60, 0.16))
    draw_panel_a(fig, ax_a, coverage_rows)
    draw_panel_b(fig, ax_b, cog_rows)
    draw_panel_c(fig, ax_c, module_rows)
    return fig


def ensure_writable(paths, overwrite: bool) -> None:
    existing = [path for path in paths if path.exists()]
    if existing and not overwrite:
        raise FileExistsError("Refusing to overwrite existing outputs:\n" + "\n".join(map(str, existing)))


def render(output_dir: Path, overwrite: bool) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        "pdf": output_dir / "Figure3_revised.pdf",
        "svg": output_dir / "Figure3_revised.svg",
        "tiff": output_dir / "Figure3_revised.tiff",
        "png": output_dir / "Figure3_revised.png",
    }
    ensure_writable(outputs.values(), overwrite)
    fig = make_figure()
    fig.savefig(outputs["pdf"], metadata={"Title": "Biologia Figure 3 revised"})
    fig.savefig(outputs["svg"], metadata={"Title": "Biologia Figure 3 revised"})
    fig.savefig(outputs["tiff"], dpi=600, pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(outputs["png"], dpi=300)
    plt.close(fig)
    for path in outputs.values():
        print(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    register_fonts()
    render(args.output_dir, args.overwrite)


if __name__ == "__main__":
    main()
