#!/usr/bin/env python3
"""
figlib_v5_1.py -- shared style, palettes, data loaders and draw_*(ax) primitives for the
v5.1 FINAL AUDIT / CAPTION MICRO-FIX pass. Forked from figlib_v5 (visual polish).

v5.1 is an audit/caption pass, NOT a redesign. The ONLY data-display change relative to
v5 is the addition of a residual "Other assigned phyla" row to the Figure 5 heatmap so its
per-class column totals reconcile EXACTLY to the Figure 4A class totals (item 4). Every other
denominator, threshold, inclusion rule, biological definition, representative-CGC selection
and the overall v5 layout are unchanged. Small in-panel / caption NOTES were added
(Fig 4B 19,112 family-level total); these annotate, they do not change any plotted value.
Every draw function paints onto a caller-supplied Axes so the identical code produces both the
standalone panel file AND the assembled composite. Panel labels (A)/(B) are added by the harness.
"""
import os, csv, re, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch, FancyArrow, FancyBboxPatch, Rectangle
from matplotlib.lines import Line2D

ROOT = "/ifs1/User/liyaning/kuanfulong1"
D    = f"{ROOT}/figures_v5_1_final_audit_caption_fix/data"
AUD  = f"{ROOT}/figure_audit"
MAN  = f"{ROOT}/manifest"

# ---- Nature-style global style (v4 journal restyle) --------------------------
# Column widths: single 89 mm, double 183 mm. Composites are authored at their
# final physical width so nominal point sizes == printed point sizes.
MM = 1.0 / 25.4
W1 = 89.0 * MM      # single-column width  = 3.504 in
W2 = 183.0 * MM     # double-column width  = 7.205 in
# Consistent typographic scale: structural text (axes/ticks/legends/titles/panel
# letters) >= 7 pt; dense inline data annotations floored at 6.5 pt.
FS_TITLE, FS_LAB, FS_TICK, FS_LEG, FS_PANEL, FS_ANNO = 8, 7, 7, 7, 8, 6.5
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Liberation Sans", "Nimbus Sans", "Arial", "Helvetica", "DejaVu Sans"],
    "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",   # embed/keep editable text
    "font.size": FS_TICK,
    "axes.titlesize": FS_TITLE, "axes.titleweight": "normal",
    "axes.labelsize": FS_LAB, "xtick.labelsize": FS_TICK, "ytick.labelsize": FS_TICK,
    "legend.fontsize": FS_LEG,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 2.4, "ytick.major.size": 2.4,
    "lines.linewidth": 1.0, "patch.linewidth": 0.6,
    "figure.dpi": 150, "savefig.dpi": 300, "savefig.bbox": "tight",
    "savefig.pad_inches": 0.03,
})
INK, MUTE, GRAY = "#222222", "#5F5F5F", "#8A8A8A"
LW = 0.6

# CAZyme-class colors -- FIXED across Fig 4A, 4B, 5 (Okabe-Ito)
CLASSCOL = {"GH": "#0072B2", "GT": "#E69F00", "CBM": "#009E73",
            "CE": "#D55E00", "PL": "#CC79A7", "AA": "#56B4E9"}
CLASS_ORDER = ["GH", "GT", "CBM", "CE", "PL", "AA"]

# Taxonomy palette -- one color per exact phylum name; Others/unresolved neutral gray
TAXCOL = {
    "Pseudomonadota": "#0072B2", "Actinomycetota": "#E69F00", "Bacteroidota": "#009E73",
    "Bacillota": "#D55E00", "Planctomycetota": "#CC79A7", "Verrucomicrobiota": "#56B4E9",
    "Thermodesulfobacteriota": "#8B4513", "Myxococcota": "#117733", "Euryarchaeota": "#AA4499",
    "Cyanobacteriota": "#44AA99", "Uroviricota": "#DDCC77", "Elusimicrobiota": "#882255",
    "Others": GRAY, "unresolved": "#BBBBBB", "Unresolved": "#BBBBBB",
}
def taxcolor(name):
    return TAXCOL.get(name, "#7F7F7F")

BLUES = LinearSegmentedColormap.from_list("cbblue", ["#f2f7fb", "#c6dbef", "#6baed6", "#2171b5", "#08306b"])

# ---------- data loaders ----------
def rd(path):
    with open(path) as fh:
        return [r for r in csv.DictReader(fh, delimiter="\t")
                if not (r.get(list(r.keys())[0], "") or "").startswith("#")]

def rd_comments(path):
    meta = {}
    with open(path) as fh:
        for line in fh:
            if line.startswith("#"):
                parts = line.lstrip("#").strip().split("\t")
                if len(parts) == 2:
                    meta[parts[0]] = parts[1]
    return meta

def italic(name):
    """taxa italic; Others/unresolved/residual-aggregate rows upright"""
    return name not in ("Others", "unresolved", "Unresolved", "none",
                        "Other assigned phyla", "Remaining assigned taxa")

# v5.1 label for the Figure-5 residual (aggregate of all phyla not displayed individually)
FIG5_RESIDUAL_LABEL = "Other assigned phyla"

def fig4a_class_totals():
    """canonical per-class gene-to-class totals shown in Figure 4A (the reconciliation target)."""
    tot = {}
    for r in rd(f"{AUD}/cazyme_multiclass_summary.tsv"):
        if r["section"] == "per_class_gene_count":
            tot[r["key"]] = int(r["value"])
    return tot

# ============================================================ FIG 1
def draw_fig1a(ax):
    """Horizontal read-processing flow (top -> bottom), giving Panel A more visual weight."""
    fm = {r["metric"]: r["value"] for r in rd(f"{MAN}/final_metrics.tsv")}
    stages = ["Raw Clean Reads (vendor)", "Post strict human/PhiX decontamination", "Post full host depletion"]
    vals = [int(fm[s + "_pairs"]) for s in stages]
    labels = ["Vendor-provided\nclean read pairs", "After human / PhiX\nremoval", "After full\nhost depletion"]
    mv = max(vals) / 1e6
    ypos = list(range(len(vals)))[::-1]          # first stage at TOP
    ax.barh(ypos, [v/1e6 for v in vals], color="#0072B2", height=0.62, zorder=3)
    for yp, v in zip(ypos, vals):
        ax.text(v/1e6 - mv*0.02, yp, f"{v/1e6:.1f}M", ha="right", va="center",
                fontsize=7, color="white", weight="bold")
    ax.set_yticks(ypos); ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlim(0, mv * 1.08); ax.set_xlabel("read pairs (millions)", fontsize=7.5)
    ax.tick_params(labelsize=7)
    ax.spines["left"].set_visible(False)

def draw_fig1b(ax):
    """aligned numeric-resource cards grouped by analytical unit (NOT a single-axis cascade)."""
    fm = {r["metric"]: r["value"] for r in rd(f"{MAN}/final_metrics.tsv")}
    cards = [
        ("ASSEMBLY", [("Total contigs", "1,566,817", "contigs"),
                      ("Contigs ≥500 bp", "734,281", "contigs"),
                      ("Assembly length", "~1.25 Gbp", ""),
                      ("N50", "1,469 bp", ""), ("GC", "51.25%", "")]),
        ("GENES", [("Predicted ORFs ≥100 nt", "1,009,133", "ORFs"),
                   ("Non-redundant genes", "988,084", "genes")]),
        ("CAZyme CATALOGUE", [("Canonical CAZyme genes", "15,593", "genes"),
                              ("CAZyme gene clusters (CGCs)", "1,371", "CGCs")]),
        ("GENOMES", [("Production bins", "86", "bins"),
                     ("Medium-or-better MAGs", "3", "MAGs")]),
    ]
    groupcol = {"ASSEMBLY": "#0072B2", "GENES": "#009E73",
                "CAZyme CATALOGUE": "#E69F00", "GENOMES": "#CC79A7"}
    ax.set_xlim(0, 4); ax.set_ylim(0, 6); ax.axis("off")
    gap = 0.14                                   # consistent inter-card gutter
    cw = 1.0                                      # column pitch
    x = 0.02
    for (title, items) in cards:
        col = groupcol[title]
        bw = cw - gap                             # card body width
        # group header: thin coloured rule + coloured label (lighter than a filled bar)
        ax.add_patch(FancyBboxPatch((x, 5.62), bw, 0.30, boxstyle="round,pad=0.02,rounding_size=0.05",
                     facecolor=col, edgecolor="none"))
        ax.text(x + bw/2, 5.77, title, ha="center", va="center", fontsize=6.8,
                color="white", weight="bold")
        y = 5.40
        ch = 0.92                                 # card height (more internal padding)
        for name, val, unit in items:
            ax.add_patch(FancyBboxPatch((x, y - ch), bw, ch - 0.06,
                         boxstyle="round,pad=0.02,rounding_size=0.04",
                         facecolor="#f7f8fa", edgecolor=col, linewidth=0.6))
            ax.text(x + bw/2, y - 0.30, val, ha="center", va="center",
                    fontsize=9.5, color=INK, weight="bold")
            ax.text(x + bw/2, y - 0.60, name, ha="center", va="center",
                    fontsize=6.5, color=MUTE)
            if unit:
                ax.text(x + bw/2, y - 0.80, f"unit: {unit}", ha="center", va="center",
                        fontsize=6.5, color=GRAY, style="italic")
            y -= (ch + 0.08)                       # consistent vertical spacing
        x += cw
    # (analytical-unit caveat moved to the figure caption -- see render_v5)

# ============================================================ FIG 2
def draw_fig2a(ax):
    rows = rd(f"{D}/fig2a_kraken2_coverage.tsv")
    d = {r["category"]: r for r in rows}
    total = int(d["Classified"]["denominator"])
    cl = int(d["Classified"]["read_pairs"]); un = int(d["Unclassified"]["read_pairs"])
    ax.barh([0], [100*cl/total], color="#0072B2", height=0.5, zorder=3, label="Classified")
    ax.barh([0], [100*un/total], left=[100*cl/total], color=GRAY, height=0.5, zorder=3, label="Unclassified")
    ax.text(100*cl/total/2, 0, f"Classified\n{cl:,}\n({100*cl/total:.1f}%)", ha="center", va="center",
            fontsize=7, color="white", weight="bold")
    ax.text(100*cl/total + 100*un/total/2, 0, f"Unclassified\n{un:,}\n({100*un/total:.1f}%)",
            ha="center", va="center", fontsize=7, color="white", weight="bold")
    ax.set_xlim(0, 100); ax.set_ylim(-0.5, 0.5)
    ax.set_yticks([]); ax.set_xlabel("% of input read pairs", fontsize=7.5)
    ax.set_title(f"Kraken2 read-pair classification (denominator = {total:,} read pairs)", fontsize=7.8)
    for sp in ("left",): ax.spines[sp].set_visible(False)

def _bracken_panel(ax, path, namecol, valcol, pctcol, unitlabel, denom_key, barcolor=None):
    rows = rd(path); meta = rd_comments(path)
    denom = int(meta.get(denom_key, sum(int(r[valcol]) for r in rows)))
    rows = rows[::-1]
    names = [r[namecol] for r in rows]; pct = [float(r[pctcol]) for r in rows]
    if barcolor is None:
        cols = [taxcolor(n) for n in names]
    else:
        cols = [GRAY if n in ("Others", "unresolved", "Unresolved") else barcolor for n in names]
    ax.barh(range(len(names)), pct, color=cols, height=0.68, zorder=3)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([f"$\\it{{{n}}}$" if italic(n) else n for n in names], fontsize=7.2)
    for i, (v, r) in enumerate(zip(pct, rows)):
        ax.text(v + max(pct)*0.012, i, f"{v:.1f}%", va="center", fontsize=6.5, color=INK)
    ax.set_xlim(0, max(pct)*1.16); ax.set_xlabel(f"% of {unitlabel}", fontsize=7.5)
    return denom

def draw_fig2b(ax):
    return _bracken_panel(ax, f"{D}/fig2b_bracken_phylum_bac_arch_main.tsv",
                          "phylum", "new_est_reads", "pct_of_bac_arch",
                          "bacterial/archaeal read pairs", "filtered_bac_arch_denominator")

def draw_fig2c(ax):
    return _bracken_panel(ax, f"{D}/fig2c_bracken_genus_top_others.tsv",
                          "genus", "new_est_reads", "pct_of_genus_classified",
                          "genus-classified read pairs", "genus_denominator", barcolor="#4C72B0")

# ============================================================ FIG 3
FIG3_GROUPCOL = {"Complex carbon & glycan utilization": "#0072B2",
                 "Nutrient biosynthetic potential": "#009E73",
                 "Aromatic-compound transformation & stress response": "#D55E00"}
def draw_fig3_group(ax, group, title=None):
    rows = [r for r in rd(f"{D}/fig3_ecological_modules_audit.tsv")
            if r["ecological_group"] == group and r["inclusion_status"] == "included"]
    rows = sorted(rows, key=lambda r: int(r["gene_count"]))
    names = [r["pathway_or_module"] for r in rows]
    vals = [int(r["gene_count"]) for r in rows]
    pct = [float(r["percentage"]) for r in rows]
    ax.barh(range(len(names)), vals, color=FIG3_GROUPCOL[group], height=0.66, zorder=3)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=6.8)
    for i, (v, p) in enumerate(zip(vals, pct)):
        ax.text(v + max(vals)*0.015, i, f"{v:,} ({p:.1f}%)", va="center", fontsize=6.5, color=INK)
    ax.set_xlim(0, max(vals)*1.30); ax.set_xlabel("genes (eggNOG KEGG_Pathway)", fontsize=7)
    ax.set_title(title or group, fontsize=7.8, weight="bold")

# ============================================================ FIG 4
def draw_fig4a(ax):
    ms = {}
    for r in rd(f"{AUD}/cazyme_multiclass_summary.tsv"):
        ms.setdefault(r["section"], {})[r["key"]] = r["value"]
    vals = [int(ms["per_class_gene_count"][c]) for c in CLASS_ORDER]
    b = ax.bar(CLASS_ORDER, vals, color=[CLASSCOL[c] for c in CLASS_ORDER], width=0.66, zorder=3)
    for i, v in enumerate(vals):
        ax.text(i, v + max(vals)*0.01, f"{v:,}", ha="center", va="bottom", fontsize=7, color=INK)
    ax.set_ylabel("Non-exclusive gene-to-class assignments", fontsize=7.3)
    ax.set_ylim(0, max(vals)*1.14)
    ax.text(0.97, 0.72, "15,593 unique genes\n17,859 class assignments\n(counted separately)",
            transform=ax.transAxes, ha="right", va="top", fontsize=6.5, color=MUTE,
            bbox=dict(boxstyle="round,pad=0.3", fc="#f4f6f8", ec=GRAY, lw=0.6))

def draw_fig4b(ax, topn=18):
    rows = [r for r in rd(f"{D}/cazyme_family_counts_v2.tsv") if r["unclassified_within_class"] == "FALSE"]
    rows = rows[:topn][::-1]
    names = [r["cazy_family"] for r in rows]; vals = [int(r["n_genes"]) for r in rows]
    cols = [CLASSCOL.get(r["class"], GRAY) for r in rows]
    ax.barh(range(len(names)), vals, color=cols, height=0.72, zorder=3)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=6.9)
    for i, v in enumerate(vals):
        ax.text(v + max(vals)*0.01, i, f"{v}", va="center", fontsize=6.5, color=INK)
    ax.set_xlim(0, max(vals)*1.12)
    ax.set_xlabel("Non-exclusive gene-to-family assignments", fontsize=7.3)
    ax.legend(handles=[Patch(color=CLASSCOL[c], label=c) for c in CLASS_ORDER],
              fontsize=6.5, frameon=False, loc="lower right", ncol=2, handlelength=1.1)
    # v5.1 audit note: the family-level total is a THIRD count, distinct from the two
    # counts shown in panel A (15,593 unique genes; 17,859 gene-to-class assignments).
    # 19,112 > 17,859 because some genes carry >1 family within the same CAZyme class.
    ax.text(0.985, 0.37,
            "Total family-level assignments = 19,112\n(non-exclusive gene→family)\n"
            "vs 15,593 unique genes / 17,859 gene→class",
            transform=ax.transAxes, ha="right", va="top", fontsize=6.3, color=MUTE,
            bbox=dict(boxstyle="round,pad=0.3", fc="#f4f6f8", ec=GRAY, lw=0.6))

def _coarse_substrate(mod):
    low = mod.lower()
    if "pectin" in low or "rhamnogalacturonan" in low or "galactan (pectin" in low:
        return "Pectin"
    if "xylan" in low or "arabin" in low or "glucuronoxylan" in low or "hemicellulose" in low or "mannan" in low:
        return "Hemicellulose (xylan/arabinan/mannan)"
    if "cellulose" in low or "lpmo" in low:
        return "Cellulose"
    if "chitin" in low:
        return "Fungal cell-wall chitin"
    if "galactoside" in low or "raffinose" in low:
        return "Plant galactosides"
    return "Other plant/fungal"

def draw_fig4c(ax):
    """candidate MAIN-TEXT: HIGH-confidence plant/fungal substrate classes ONLY (PROVISIONAL).
    Restricted to evidence_strength=high, main_text_eligible=TRUE; aggregated to coarse
    substrate classes and families counted once."""
    fam = rd(f"{D}/cazy_family_substrate_map.v3.tsv")
    cnt = {r["cazy_family"]: int(r["n_genes"]) for r in rd(f"{D}/cazyme_family_counts_v2.tsv")}
    sub = collections.Counter()
    for r in fam:
        if (r["functional_category"] == "Plant/fungal substrate degradation-associated"
                and r["main_text_eligible"] == "TRUE" and r["evidence_strength"] == "high"):
            sub[_coarse_substrate(r["substrate_module"])] += cnt.get(r["cazy_family"], 0)
    items = sorted(sub.items(), key=lambda x: x[1])
    names = [k for k, _ in items]; vals = [v for _, v in items]
    ax.barh(range(len(names)), vals, color="#009E73", height=0.62, zorder=3)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=6.6)
    for i, v in enumerate(vals):
        ax.text(v + max(vals)*0.01, i, f"{v}", va="center", fontsize=6.5, color=INK)
    ax.set_xlim(0, max(vals)*1.15)
    ax.set_xlabel("genes (summed over mapped families; non-exclusive)", fontsize=7)
    # provisional flag kept, but as a small muted italic label only (no stamp-like box)
    ax.text(0.98, 0.04, "provisional substrate mapping", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=6.5, color="#9A3324", style="italic")

# ============================================================ FIG 5
def draw_fig5(ax_abund, ax_heat, cax):
    comb = rd(f"{D}/fig5_combined_abundance_function.tsv")
    phyla = [r["phylum"] for r in comb]
    A = np.array([[int(r[c]) for c in CLASS_ORDER] for r in comb], dtype=float)
    # v5.1 reconciliation (item 4): append a residual aggregate row so each heatmap column
    # total closes EXACTLY to the Figure 4A per-class total. The residual = Fig4A class total
    # minus the sum over the displayed phyla; it represents all remaining assigned phyla
    # (low individual counts) collapsed into one row. Abundance is NA for this aggregate.
    fig4a = fig4a_class_totals()
    resid = np.array([fig4a[c] - A[:, j].sum() for j, c in enumerate(CLASS_ORDER)], dtype=float)
    assert (resid >= 0).all(), f"negative residual (displayed exceeds Fig4A): {resid}"
    phyla = phyla + [FIG5_RESIDUAL_LABEL]
    A = np.vstack([A, resid])
    # per-phylum NA flags for the abundance panel (residual aggregate has no single abundance)
    na_flag = [r["bracken_pct_of_bac_arch"] == "NA" for r in comb] + [True]
    br = [(0.0 if r["bracken_pct_of_bac_arch"] == "NA" else float(r["bracken_pct_of_bac_arch"]))
          for r in comb] + [0.0]
    coltot = A.sum(axis=0); coltot[coltot == 0] = 1   # now equals the Fig4A class totals
    M = A / coltot  # column-normalized share within each class (columns sum to 1)
    n = len(phyla)
    emph = phyla.index("Bacteroidota") if "Bacteroidota" in phyla else None
    ax_abund.barh(range(n), br, color=[taxcolor(p) for p in phyla], height=0.7, zorder=3)
    # subtle emphasis band behind the Bacteroidota row (no stars / significance marks)
    if emph is not None:
        ax_abund.axhspan(emph - 0.5, emph + 0.5, color="#E6F5EF", zorder=0)
    ax_abund.set_yticks(range(n))
    ax_abund.set_yticklabels([f"$\\it{{{p}}}$" if italic(p) else p for p in phyla], fontsize=7)
    for i, (v, na) in enumerate(zip(br, na_flag)):
        lab = "NA" if na else f"{v:.1f}%"
        ax_abund.text(max(br)*0.02 if v == 0 else v + max(br)*0.02, i, lab, va="center",
                      fontsize=6.5, color=(GRAY if na else INK))
    ax_abund.set_xlim(0, max(br)*1.2)
    ax_abund.set_ylim(n - 0.5, -0.5)                       # exact alignment with heatmap rows
    ax_abund.set_xlabel("Bracken read-based\n% of bacterial/archaeal\nclassified (denom 22,147,539)", fontsize=6.5)
    ax_abund.set_title("Read-based abundance", fontsize=7.2)
    ax_abund.spines["left"].set_visible(False)
    # Heatmap
    im = ax_heat.imshow(M, cmap=BLUES, aspect="auto", vmin=0, vmax=max(0.6, M.max()))
    ax_heat.set_xticks(range(len(CLASS_ORDER))); ax_heat.set_xticklabels(CLASS_ORDER, fontsize=8)
    ax_heat.set_yticks(range(n)); ax_heat.set_yticklabels([])
    ax_heat.set_ylim(n - 0.5, -0.5)                        # identical row extent as abundance panel
    for i in range(n):
        for j in range(len(CLASS_ORDER)):
            ax_heat.text(j, i, f"{int(A[i,j])}", ha="center", va="center",
                         fontsize=6.5, color=("white" if M[i, j] > 0.45 else INK))
    # subtle thin outline around the emphasised Bacteroidota row
    if emph is not None:
        ax_heat.add_patch(Rectangle((-0.5, emph - 0.5), len(CLASS_ORDER), 1.0,
                          fill=False, edgecolor="#0B7A57", lw=1.0, zorder=5))
    ax_heat.set_title("CAZyme-class assignments (cell text = count)", fontsize=7.2)
    cb = ax_heat.figure.colorbar(im, cax=cax)
    cb.set_label("column-normalized share within class", fontsize=6.5)
    cb.ax.tick_params(labelsize=6.5)

# ============================================================ FIG 6
def draw_fig6a(ax):
    rows = rd(f"{AUD}/cgc_exact_combination_counts.tsv")
    rows = sorted(rows, key=lambda r: -int(r["n_CGCs"]))
    total = 1371
    left = 0.0
    seg_cols = ["#0072B2", "#009E73", "#E69F00", "#CC79A7"]
    handles = []
    for r, c in zip(rows, seg_cols):
        v = int(r["n_CGCs"]); w = 100*v/total
        ax.barh([0], [w], left=[left], color=c, height=0.6, zorder=3)
        if w > 50:      # only the dominant segment carries an inline label
            ax.text(left + w/2, 0, f"{r['exact_signature_combination']}\n{v:,} ({w:.1f}%)",
                    ha="center", va="center", fontsize=6.6, color="white", weight="bold")
        handles.append(Patch(color=c, label=f"{r['exact_signature_combination']}  ({v:,}, {w:.1f}%)"))
        left += w
    ax.set_xlim(0, 100); ax.set_ylim(-0.5, 0.5); ax.set_yticks([])
    ax.set_xlabel("% of 1,371 CGCs (mutually exclusive component combinations)", fontsize=7)
    ax.spines["left"].set_visible(False)
    # compact count/percentage legend for the thin segments (replaces crowded leader lines)
    ax.legend(handles=handles, fontsize=6.5, frameon=False, loc="lower center",
              bbox_to_anchor=(0.5, 1.02), ncol=2, handlelength=1.0,
              columnspacing=1.6, handletextpad=0.5)

def draw_fig6b(ax_hist, ax_edge):
    rows = rd(f"{D}/cgc_per_cgc_gene_counts.tsv")
    sizes = [int(r["total_gene_count"]) for r in rows]
    edge = collections.Counter(r["contig_edge_status"] for r in rows)
    bins = np.arange(min(sizes), max(sizes) + 2) - 0.5
    ax_hist.hist(sizes, bins=bins, color="#0072B2", zorder=3, rwidth=0.9)
    ax_hist.axvline(np.median(sizes), color="#D55E00", ls="--", lw=1.3, zorder=4)
    ax_hist.text(np.median(sizes) + 0.3, ax_hist.get_ylim()[1]*0.88,
                 f"median {int(np.median(sizes))} genes", fontsize=6.5, color="#D55E00")
    ax_hist.set_xlabel("genes per CGC", fontsize=7.3); ax_hist.set_ylabel("CGCs", fontsize=7.3)
    ax_hist.set_xlim(0, min(max(sizes), 25))
    inn = edge["internal"]; et = edge["edge_truncated"]; tot = inn + et
    ax_edge.barh([1], [100*inn/tot], color="#009E73", height=0.5, zorder=3)
    ax_edge.barh([0], [100*et/tot], color=GRAY, height=0.5, zorder=3)
    ax_edge.text(100*inn/tot/2, 1, f"internal\n{inn} ({100*inn/tot:.1f}%)", ha="center", va="center",
                 fontsize=6.5, color="white", weight="bold")
    ax_edge.text(100*et/tot/2, 0, f"contig-edge-associated\n{et} ({100*et/tot:.1f}%)", ha="center",
                 va="center", fontsize=6.5, color="white", weight="bold")
    ax_edge.set_xlim(0, 100); ax_edge.set_yticks([]); ax_edge.spines["left"].set_visible(False)
    ax_edge.set_xlabel("% of 1,371 CGCs", fontsize=7.3)

GENETYPECOL = {"CAZyme": "#0072B2", "TC": "#E69F00", "TF": "#CC79A7", "STP": "#009E73", "null": GRAY}
def _short_substrate(s):
    tags = []
    low = s.lower()
    for kw, tag in [("pectin", "pectin"), ("rhamnogalacturonan", "pectin"),
                    ("xylan", "hemicellulose"), ("arabin", "hemicellulose"),
                    ("hemicellulose", "hemicellulose"), ("cellulose", "cellulose"),
                    ("mannan", "mannan"), ("galactan", "galactan"), ("chitin", "chitin")]:
        if kw in low and tag not in tags:
            tags.append(tag)
    return ", ".join(tags) if tags else "uninformative"

def draw_cgc_arrows(ax, cgc_id, show_legend=True):
    genes = rd(f"{D}/cgc_arrow_{cgc_id}.tsv")
    cand = {r["CGC_ID"]: r for r in rd(f"{D}/cgc_internal_candidate_table.tsv")}[cgc_id]
    L = int(cand["contig_length"])
    cstart = min(int(g["start"]) for g in genes)
    cend = max(int(g["stop"]) for g in genes)
    pad = (cend - cstart) * 0.05
    x0, x1 = cstart - pad, cend + pad
    span = x1 - x0
    caz = []                                          # (x_center, family) for CAZyme genes
    for g in genes:
        s, e = int(g["start"]), int(g["stop"])
        strand = g["strand"]; gt = g["gene_type"]
        col = GENETYPECOL.get(gt, GRAY)
        y = 0
        alen = (e - s)
        head = min(alen*0.45, span*0.025)
        if strand == "+":
            ax.add_patch(FancyArrow(s, y, alen, 0, width=0.72, head_width=1.25, head_length=head,
                         length_includes_head=True, color=col, linewidth=0))
        else:
            ax.add_patch(FancyArrow(e, y, -alen, 0, width=0.72, head_width=1.25, head_length=head,
                         length_includes_head=True, color=col, linewidth=0))
        if gt == "CAZyme":
            fam = re.sub(r"\(.*?\)", "", g["family"]).split("|")[0]
            caz.append(((s + e) / 2, fam))
    # essential labels only (CAZyme families), HORIZONTAL, two-tier stagger so adjacent
    # labels never overlap; a thin leader connects raised labels to their gene.
    for k, (xc, fam) in enumerate(sorted(caz)):
        ytier = 0.62 if k % 2 == 0 else 1.28
        if ytier > 0.9:
            ax.plot([xc, xc], [0.40, ytier], color=GRAY, lw=0.4, zorder=1)
        ax.text(xc, ytier, fam, ha="center", va="bottom", fontsize=6.5, color=INK)
    # contig-boundary markers (internal -> both edges are far; show break marks)
    ax.plot([x0, x1], [0, 0], color="#cccccc", lw=0.6, zorder=0)
    ax.set_xlim(x0, x1); ax.set_ylim(-1.35, 2.3); ax.set_yticks([])
    ax.spines["left"].set_visible(False); ax.spines["bottom"].set_visible(True)
    ax.tick_params(axis="x", labelsize=6.5)
    ax.set_xlabel("contig position (bp)", fontsize=6.5)
    ph = cand["taxonomy_phylum"]
    sub = _short_substrate(cand["predicted_substrate_module_PROVISIONAL"])
    # SHORT subtitle (left) -- deliberately concise so it never runs into the
    # CAZyme/TC/TF/STP legend at the top-right; full descriptor lives in the caption.
    ax.set_title(f"{cgc_id}  ·  $\\it{{{ph}}}$  ·  internal CGC",
                 fontsize=7, loc="left", pad=3)
    # compact metrics line, top-left, inside the panel
    ax.text(0.005, 0.985, f"contig {L:,} bp · {cand['total_gene_count']} genes · "
            f"margins L {int(cand['distance_to_left_edge']):,} / R {int(cand['distance_to_right_edge']):,} bp",
            transform=ax.transAxes, fontsize=6.5, color=MUTE, va="top")
    # short provisional-substrate tag moved to the BOTTOM-left (out of the legend/label
    # zone); the detailed substrate notes are given in the figure caption (see render_v3).
    ax.text(0.005, 0.03, f"provisional substrate: {sub}",
            transform=ax.transAxes, fontsize=6.5, color="#9A3324", style="italic", va="bottom")
    # compact gene-type legend inside the panel (top-right) -- optional (one per composite)
    if not show_legend:
        return
    ax.legend(handles=[Patch(color=GENETYPECOL[k], label=k) for k in ("CAZyme", "TC", "TF", "STP")],
              fontsize=6.5, frameon=False, loc="upper right", ncol=4, handlelength=1.0,
              columnspacing=0.9, handletextpad=0.4, bbox_to_anchor=(1.0, 1.20))

# ============================================================ FIG 7
def draw_fig7a(ax):
    rows = rd(f"{MAN}/mag_qc_summary.tsv")
    mags = {"bin.15", "bin.2", "bin.23"}
    comp = [float(r["completeness"]) for r in rows]; cont = [float(r["contamination"]) for r in rows]
    # per-MAG label offsets (points) so labels clear the markers and threshold lines
    off = {"bin.2": (7, 5), "bin.15": (8, -3), "bin.23": (-9, 9)}
    ha_ = {"bin.2": "left", "bin.15": "left", "bin.23": "right"}
    for r in rows:
        c = float(r["completeness"]); x = float(r["contamination"]); ismag = r["bin"] in mags
        ax.scatter(c, x, s=(70 if ismag else 26), color=("#D55E00" if ismag else GRAY),
                   edgecolor=("black" if ismag else "none"), lw=0.6,
                   zorder=(4 if ismag else 2), alpha=(1 if ismag else 0.65))
        if ismag:
            ax.annotate(r["bin"], (c, x), fontsize=6.6, color=INK,
                        xytext=off.get(r["bin"], (4, 3)), ha=ha_.get(r["bin"], "left"),
                        textcoords="offset points", weight="bold")
    ax.axvline(50, color="#0072B2", ls="--", lw=0.9); ax.axhline(10, color="#0072B2", ls="--", lw=0.9)
    ax.axvline(90, color="#009E73", ls=":", lw=0.9); ax.axhline(5, color="#009E73", ls=":", lw=0.9)
    ax.set_xlabel("completeness (%)", fontsize=7.5); ax.set_ylabel("contamination (%)", fontsize=7.5)
    ax.set_xlim(0, 100); ax.set_ylim(-1, max(cont)*1.05 + 1)
    ax.legend(handles=[
        Line2D([], [], marker="o", color="none", markerfacecolor="#D55E00", markeredgecolor="black",
               label="3 production MAGs"),
        Line2D([], [], marker="o", color="none", markerfacecolor=GRAY, label="other bins"),
        Line2D([], [], ls="--", color="#0072B2", label="reference criterion ≥50% / <10%"),
        Line2D([], [], ls=":", color="#009E73", label="reference criterion ≥90% / <5%")],
        fontsize=6.5, frameon=False, loc="upper left")

def _tint(hexc, f=0.16):
    """blend a colour toward white (f = fraction of the original hue kept)."""
    from matplotlib.colors import to_rgb
    r, g, b = to_rgb(hexc)
    return (1 - f + f*r, 1 - f + f*g, 1 - f + f*b)

def _table(ax, hdr, tbl, colw, headcol="#0072B2", highlight_col=None):
    """Clean, low-ink table: no vertical rules, pale header tint, light horizontal
    separators, generous row height (less 'Excel-like')."""
    ax.axis("off")
    t = ax.table(cellText=tbl, colLabels=hdr, loc="center", cellLoc="center", colWidths=colw)
    t.auto_set_font_size(False); t.set_fontsize(7); t.scale(1, 1.7)
    nrow = len(tbl)
    head_fill = _tint(headcol, 0.20)
    hl_fill = _tint(headcol, 0.07)
    for (r, c), cell in t.get_celld().items():
        cell.set_linewidth(0)                       # drop the grid; add light rules below
        cell.set_edgecolor("none")
        cell.PAD = 0.04
        if r == 0:                                   # header row
            cell.set_facecolor(head_fill)
            cell.set_text_props(color=INK, weight="bold")
            cell.visible_edges = "B"                 # bottom rule under header
            cell.set_edgecolor(headcol); cell.set_linewidth(0.9)
        else:
            cell.set_facecolor("white")
            cell.visible_edges = "B"                 # faint row separator
            cell.set_edgecolor("#E2E2E2"); cell.set_linewidth(0.5)
    if highlight_col is not None:
        for i in range(1, nrow + 1):
            t[i, highlight_col].set_facecolor(hl_fill)
    return t

def draw_fig7b(ax):
    rows = rd(f"{D}/prod_mag_functional_summary.tsv")
    taxa = {"bin.15": "Frigididesulfovibrio", "bin.2": "Pseudomonas", "bin.23": "Mycobacterium"}
    hdr = ["MAG", "Taxonomy (genus)", "Comp %", "Cont %", "Genome\nsize (Mbp)", "N50\n(bp)",
           "Contigs", "CAZyme\ngenes", "CGCs"]
    tbl = []
    for r in rows:
        b = r["MAG"]
        gsize = f"{int(r['genome_size_bp'])/1e6:.2f}"
        tbl.append([b, taxa.get(b, ""), r["completeness"], r["contamination"],
                    gsize, r["N50"], r["n_contigs"], r["cazyme_genes"], r["CGC_count"]])
    t = _table(ax, hdr, tbl, [0.09, 0.20, 0.09, 0.09, 0.11, 0.10, 0.09, 0.11, 0.08],
               headcol="#0072B2", highlight_col=1)
    # italicize genus cells
    for i in range(1, len(tbl) + 1):
        t[i, 1].set_text_props(fontstyle="italic")

def draw_fig7c_main(ax):
    rows = rd(f"{D}/posthoc_mag_7C_restricted.tsv")
    def shorttax(t):
        parts = [p for p in t.split(";") if p and not p.endswith("__")]
        phy = next((p[3:] for p in parts if p.startswith("p__")), "")
        fam = next((p[3:] for p in parts if p.startswith("f__")), parts[-1].split("__")[-1] if parts else t)
        return f"{phy} / {fam}" if phy else fam
    hdr = ["Post hoc MAG", "Binner", "GTDB taxonomy", "Comp %", "Cont %", "Acceptance"]
    tbl = [[r["post_hoc_MAG"].replace("maxbin2_", "").replace("semibin2_", ""),
            r["source_binner"], shorttax(r["gtdb_taxonomy"]),
            r["completeness"], r["contamination"],
            r["acceptance_category"].replace("REFINED_MAG_", "")] for r in rows]
    _table(ax, hdr, tbl, [0.14, 0.10, 0.34, 0.10, 0.10, 0.16], headcol="#009E73", highlight_col=5)
