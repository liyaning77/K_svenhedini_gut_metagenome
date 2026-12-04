#!/usr/bin/env python3
"""Render Figure 1 using the 2 December layout and 3 December labels."""
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

from render_common import DATA, FONT_DIR, plt, read_tsv, save_figure

READ_STAGES = (
    ("Vendor-provided\nclean read pairs", 64_617_942),
    ("After human/PhiX\nremoval", 62_164_167),
    ("After host-proxy\ndepletion", 60_518_373),
)
HOST_PROXY_REMOVED = 1_645_794
HOST_PROXY_DENOMINATOR = 62_164_167
HOST_PROXY_PERCENT = 2.65
HOST_ACCESSION = "GCA_013389785.1"
HOST_SPECIES = "Helicorthomorpha holstii"

RESOURCE_COLUMNS = (
    (
        "Genes",
        "#009E73",
        (
            ("1,009,133", "Predicted ORFs ≥100 nt"),
            ("988,084", "Non-redundant genes"),
        ),
    ),
    (
        "CAZyme catalogue",
        "#E69F00",
        (
            ("15,593", "Canonical CAZyme genes"),
            ("1,371", "Candidate CGCs"),
        ),
    ),
    (
        "Genome bins",
        "#CC79A7",
        (
            ("86", "Primary bins"),
            ("3", "Bins meeting\noperational criteria"),
        ),
    ),
)

INK = "#222222"
MUTE = "#5F6B73"
LIGHT_BG = "#F7F9FA"
LIGHT_EDGE = "#CBD3D8"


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
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "font.size": 7.2,
            "axes.labelsize": 7.2,
            "xtick.labelsize": 6.8,
            "ytick.labelsize": 7.0,
            "axes.linewidth": 0.6,
            "xtick.major.width": 0.6,
            "xtick.major.size": 2.5,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )


def panel_heading(ax, letter: str, title: str) -> None:
    ax.axis("off")
    ax.text(
        0.0,
        0.55,
        letter,
        transform=ax.transAxes,
        ha="left",
        va="center",
        fontsize=9.0,
        fontweight="bold",
        color=INK,
    )
    ax.text(
        0.052,
        0.55,
        title,
        transform=ax.transAxes,
        ha="left",
        va="center",
        fontsize=8.2,
        fontweight="bold",
        color=INK,
    )


def draw_panel_a(fig, slot) -> None:
    gs = slot.subgridspec(
        2,
        2,
        height_ratios=(0.23, 1.0),
        width_ratios=(3.15, 1.48),
        hspace=0.03,
        wspace=0.18,
    )
    title_ax = fig.add_subplot(gs[0, :])
    panel_heading(title_ax, "a", "Read-pair retention through filtering")

    ax = fig.add_subplot(gs[1, 0])
    labels = [x[0] for x in READ_STAGES]
    values = [x[1] / 1e6 for x in READ_STAGES]
    y = [2, 1, 0]
    ax.barh(y, values, height=0.58, color="#0072B2", edgecolor="none", zorder=3)
    for ypos, value, raw in zip(y, values, (x[1] for x in READ_STAGES)):
        ax.text(
            value - 1.1,
            ypos,
            f"{raw:,}",
            ha="right",
            va="center",
            fontsize=7.1,
            fontweight="bold",
            color="white",
            zorder=4,
        )
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 70)
    ax.set_xticks(range(0, 71, 10))
    ax.set_xlabel("Retained read pairs (millions)", labelpad=3)
    ax.grid(axis="x", color="#D9E0E4", linewidth=0.55, zorder=0)
    ax.tick_params(axis="y", length=0, pad=6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#7B858C")

    note = fig.add_subplot(gs[1, 1])
    note.set_xlim(0, 1)
    note.set_ylim(0, 1)
    note.axis("off")
    note.add_patch(
        FancyBboxPatch(
            (0.02, 0.01),
            0.96,
            0.98,
            transform=note.transAxes,
            boxstyle="round,pad=0.018,rounding_size=0.025",
            facecolor=LIGHT_BG,
            edgecolor=LIGHT_EDGE,
            linewidth=0.7,
        )
    )
    note.text(
        0.09,
        0.87,
        "Host-proxy screen",
        transform=note.transAxes,
        ha="left",
        va="center",
        fontsize=7.4,
        fontweight="bold",
        color="#0072B2",
    )
    note.text(
        0.09,
        0.73,
        f"Removed: {HOST_PROXY_REMOVED:,} read pairs",
        transform=note.transAxes,
        ha="left",
        va="center",
        fontsize=6.8,
        color=INK,
    )
    note.text(
        0.09,
        0.61,
        f"{HOST_PROXY_PERCENT:.2f}% of {HOST_PROXY_DENOMINATOR:,}",
        transform=note.transAxes,
        ha="left",
        va="center",
        fontsize=6.8,
        fontweight="bold",
        color=INK,
    )
    note.text(
        0.09,
        0.52,
        "input read pairs",
        transform=note.transAxes,
        ha="left",
        va="center",
        fontsize=6.8,
        color=INK,
    )
    note.text(
        0.09,
        0.40,
        f"Proxy: {HOST_ACCESSION}",
        transform=note.transAxes,
        ha="left",
        va="center",
        fontsize=6.8,
        color=INK,
    )
    note.text(
        0.09,
        0.31,
        HOST_SPECIES,
        transform=note.transAxes,
        ha="left",
        va="center",
        fontsize=6.8,
        fontstyle="italic",
        color=INK,
    )
    note.plot(
        [0.08, 0.92],
        [0.25, 0.25],
        transform=note.transAxes,
        color=LIGHT_EDGE,
        linewidth=0.65,
        solid_capstyle="round",
    )
    note.text(
        0.09,
        0.13,
        "Operational filter; not an estimate\nof the true host-DNA fraction.",
        transform=note.transAxes,
        ha="left",
        va="center",
        fontsize=6.8,
        color=MUTE,
        linespacing=1.12,
    )


def draw_resource_column(ax, title: str, color: str, items) -> None:
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(
        FancyBboxPatch(
            (0.0, 0.91),
            1.0,
            0.09,
            boxstyle="round,pad=0.012,rounding_size=0.025",
            facecolor=color,
            edgecolor="none",
        )
    )
    ax.text(
        0.5,
        0.955,
        title,
        ha="center",
        va="center",
        fontsize=7.1,
        fontweight="bold",
        color="white",
    )

    if len(items) == 5:
        card_h, gap, top = 0.148, 0.020, 0.875
    else:
        card_h, gap, top = 0.285, 0.035, 0.845

    for index, (value, description) in enumerate(items):
        y_top = top - index * (card_h + gap)
        y_bottom = y_top - card_h
        ax.add_patch(
            FancyBboxPatch(
                (0.0, y_bottom),
                1.0,
                card_h,
                boxstyle="round,pad=0.012,rounding_size=0.025",
                facecolor=LIGHT_BG,
                edgecolor=color,
                linewidth=0.72,
            )
        )
        value_y = y_bottom + card_h * (0.62 if "\n" not in description else 0.66)
        desc_y = y_bottom + card_h * (0.26 if "\n" not in description else 0.27)
        ax.text(
            0.5,
            value_y,
            value,
            ha="center",
            va="center",
            fontsize=8.8 if len(items) == 5 else 9.2,
            fontweight="bold",
            color=INK,
        )
        ax.text(
            0.5,
            desc_y,
            description,
            ha="center",
            va="center",
            fontsize=6.6 if len(items) == 5 else 6.8,
            color=MUTE,
            linespacing=1.12,
        )


def draw_panel_b(fig, slot):
    rows = read_tsv(DATA / "Figure1_assembly_statistics.tsv")
    grid = slot.subgridspec(
        2, 4, height_ratios=(0.23, 1), width_ratios=(1.85, 1.0, 1.16, 1.0),
        hspace=0.03, wspace=0.17,
    )
    panel_heading(fig.add_subplot(grid[0, :]), "b", "Assembly and gene-resource overview")
    ax = fig.add_subplot(grid[1, 0])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    boxstyle = "round,pad=0.012,rounding_size=0.025"
    ax.add_patch(FancyBboxPatch(
        (0, 0.91), 1, 0.09, boxstyle=boxstyle, facecolor="#0072B2", edgecolor="none",
    ))
    ax.text(0.5, 0.955, "Assembly sets", ha="center", va="center",
            color="white", fontsize=7.1, weight="bold")
    for index, row in enumerate(rows):
        bottom = 0.62 - index * 0.285
        ax.add_patch(FancyBboxPatch(
            (0, bottom), 1, 0.238, boxstyle=boxstyle, facecolor=LIGHT_BG,
            edgecolor="#0072B2", linewidth=0.72,
        ))
        ax.text(0.5, bottom + 0.177, row["assembly"], ha="center", va="center",
                fontsize=7.2, weight="bold")
        lengths = f"{int(row['contigs']):,} contigs · {int(row['length_bp']) / 1e6:,.2f} Mbp"
        ax.text(0.5, bottom + 0.115, lengths, ha="center", va="center", fontsize=6.7)
        info = f"N50 {int(row['N50_bp']):,} bp · GC {float(row['GC_pct']):.2f}%"
        ax.text(0.5, bottom + 0.050, info, ha="center", va="center", fontsize=6.7)
    labels = {
        "Predicted ORFs ≥100 nt": "Predicted ORFs\n≥100 nt",
        "Canonical CAZyme genes": "Canonical CAZyme\ngenes",
    }
    for index, (title, color, items) in enumerate(RESOURCE_COLUMNS, start=1):
        cards = [(value, labels.get(description, description)) for value, description in items]
        draw_resource_column(fig.add_subplot(grid[1, index]), title, color, cards)


def make_figure():
    width_in = 170.0 / 25.4
    height_in = 117.0 / 25.4
    fig = plt.figure(figsize=(width_in, height_in), facecolor="white")
    outer = fig.add_gridspec(
        2,
        1,
        height_ratios=(1.22, 2.28),
        left=0.135,
        right=0.985,
        top=0.975,
        bottom=0.105,
        hspace=0.24,
    )
    draw_panel_a(fig, outer[0])
    draw_panel_b(fig, outer[1])

    fig.text(
        0.135,
        0.050,
        "Counts use distinct analytical units: candidate CGCs are cluster counts, not independent CAZyme-gene counts.",
        ha="left",
        va="center",
        fontsize=6.8,
        color=MUTE,
    )
    fig.text(
        0.135,
        0.025,
        "The three bins meet study operational criteria only; no formal MIMAG quality designation is implied.",
        ha="left",
        va="center",
        fontsize=6.5,
        color=MUTE,
    )
    return fig


if __name__ == "__main__":
    register_fonts()
    save_figure(make_figure(), "Figure1")
