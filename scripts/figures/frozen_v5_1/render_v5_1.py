#!/usr/bin/env python3
"""
render_v5_1.py -- v5.1 FINAL AUDIT / CAPTION MICRO-FIX pass. Produces every individual panel,
assembled composite (Figures 1-7) and the supplementary figures.

Export policy (item 8):
  * PDF + SVG are the clean FINAL-CANDIDATE vector deliverables -- NO watermark of any kind.
  * PNG is a review copy ONLY and carries a small 'v5.1 final-candidate - PNG review copy'
    label OUTSIDE every plotting area. The word DRAFT is no longer used anywhere.
Reuses the draw_*(ax) primitives in figlib_v5_1.py so panels and composites share one code path.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figlib_v5_1 as L

POUT = f"{L.ROOT}/figures_v5_1_final_audit_caption_fix/out/panels"
COUT = f"{L.ROOT}/figures_v5_1_final_audit_caption_fix/out/composites"
os.makedirs(POUT, exist_ok=True); os.makedirs(COUT, exist_ok=True)
made = []

# Review-copy label for PNG only (no 'DRAFT'); final PDF/SVG stay watermark-free.
PNG_REVIEW_LABEL = "v5.1 final-candidate - PNG review copy"

def _save(fig, path_stem):
    # Clean FINAL-CANDIDATE vector deliverables -- NO watermark.
    fig.savefig(f"{path_stem}.pdf")
    fig.savefig(f"{path_stem}.svg")
    # PNG review copy ONLY: small label ABOVE the top edge (figure fraction y>1),
    # so it sits outside every axes / tick / legend / CGC coordinate.
    txt = fig.text(0.995, 1.012, PNG_REVIEW_LABEL, ha="right", va="bottom",
                   fontsize=6, color=L.MUTE, style="italic")
    fig.savefig(f"{path_stem}.png", dpi=300)
    txt.remove()
    plt.close(fig)
    made.append(os.path.basename(path_stem))
    print("  rendered", os.path.basename(path_stem))

def panel(stem): return f"{POUT}/{stem}"
def comp(stem):  return f"{COUT}/{stem}"

def label(ax, s, dx=-0.02, dy=1.02):
    ax.text(dx, dy, s, transform=ax.transAxes, ha="right", va="bottom",
            fontsize=L.FS_PANEL, weight="bold", color=L.INK)

# Nature widths (inches): single 89 mm, double 183 mm
W1, W2 = L.W1, L.W2
CAP = 7                  # caption note font size (readable >= 7 pt)

def caption(f, text, y=-0.045):
    f.text(0.5, y, text, ha="center", va="top", fontsize=CAP, color=L.MUTE, wrap=True)

# short in-figure titles for Fig 3 groups (full names live in the caption/manuscript)
FIG3_SHORT = {"Complex carbon & glycan utilization": "Complex glycan use",
              "Nutrient biosynthetic potential": "Biosynthetic potential",
              "Aromatic-compound transformation & stress response": "Aromatic / stress response"}

# ============================ INDIVIDUAL PANELS ============================
def panels_all():
    print("Individual panels:")
    # Fig1
    f, a = plt.subplots(figsize=(W1, 1.9)); L.draw_fig1a(a); _save(f, panel("Fig1A_read_processing"))
    f, a = plt.subplots(figsize=(W2, 3.0)); L.draw_fig1b(a); _save(f, panel("Fig1B_resource_cards"))
    # Fig2
    f, a = plt.subplots(figsize=(W2, 1.7)); L.draw_fig2a(a); _save(f, panel("Fig2A_kraken2_coverage"))
    f, a = plt.subplots(figsize=(W1, 2.9)); L.draw_fig2b(a); _save(f, panel("Fig2B_phylum_bac_arch"))
    f, a = plt.subplots(figsize=(W1, 3.2)); L.draw_fig2c(a); _save(f, panel("Fig2C_genus_top_others"))
    # Fig3 (each group its own panel, single-column width; short titles)
    for g, tag in [("Complex carbon & glycan utilization", "Fig3A_carbon_glycan"),
                   ("Nutrient biosynthetic potential", "Fig3B_biosynthesis"),
                   ("Aromatic-compound transformation & stress response", "Fig3C_aromatic_stress")]:
        f, a = plt.subplots(figsize=(W1, 2.2)); L.draw_fig3_group(a, g, title=FIG3_SHORT[g]); _save(f, panel(tag))
    # Fig4
    f, a = plt.subplots(figsize=(W1, 2.7)); L.draw_fig4a(a); _save(f, panel("Fig4A_cazyme_class"))
    f, a = plt.subplots(figsize=(W1, 4.2)); L.draw_fig4b(a); _save(f, panel("Fig4B_top_families"))
    f, a = plt.subplots(figsize=(W1, 2.9)); L.draw_fig4c(a); _save(f, panel("Fig4C_provisional_substrate"))
    # Fig5
    f = plt.figure(figsize=(W2, 4.0))
    gs = f.add_gridspec(1, 3, width_ratios=[1.1, 3.0, 0.12], wspace=0.08)
    aA = f.add_subplot(gs[0, 0]); aH = f.add_subplot(gs[0, 1]); cax = f.add_subplot(gs[0, 2])
    L.draw_fig5(aA, aH, cax); _save(f, panel("Fig5_abundance_vs_cazyme"))
    # Fig6
    f, a = plt.subplots(figsize=(W2, 1.7)); L.draw_fig6a(a); _save(f, panel("Fig6A_cgc_composition"))
    f = plt.figure(figsize=(W2, 2.6))
    gs = f.add_gridspec(1, 2, width_ratios=[1.3, 1.0], wspace=0.3)
    L.draw_fig6b(f.add_subplot(gs[0, 0]), f.add_subplot(gs[0, 1])); _save(f, panel("Fig6B_size_edge"))
    cand = [r for r in L.rd(f"{L.D}/cgc_internal_candidate_table.tsv") if r["representative_selected"] == "TRUE"]
    for i, r in enumerate(cand):
        f, a = plt.subplots(figsize=(W2, 1.9)); L.draw_cgc_arrows(a, r["CGC_ID"])
        _save(f, panel(f"Fig6{'CDE'[i]}_repCGC_{r['CGC_ID']}"))
    # Fig7
    f, a = plt.subplots(figsize=(W1, 3.4)); L.draw_fig7a(a); _save(f, panel("Fig7A_bin_landscape"))
    f, a = plt.subplots(figsize=(W2, 1.6)); L.draw_fig7b(a); _save(f, panel("Fig7B_prod_mag_features"))
    f, a = plt.subplots(figsize=(W2, 1.5)); L.draw_fig7c_main(a); _save(f, panel("Fig7C_posthoc_mag_table"))

# ============================ COMPOSITES ============================
# In-figure "Figure N ..." titles are intentionally omitted (item 9): only panel letters
# A/B/C appear inside the graphic; full titles/captions belong to the manuscript.
def composites_all():
    print("Composites:")
    # ---- Figure 1 (double column) -- A weighted (horizontal flow), B full-width cards
    f = plt.figure(figsize=(W2, 4.6))
    gs = f.add_gridspec(2, 2, height_ratios=[0.85, 1.25], width_ratios=[1.15, 0.85],
                        hspace=0.32, wspace=0.22)
    a1 = f.add_subplot(gs[0, 0]); L.draw_fig1a(a1); label(a1, "(A)", dx=-0.26, dy=1.06)
    a2 = f.add_subplot(gs[1, :]); L.draw_fig1b(a2); label(a2, "(B)", dx=-0.02, dy=1.04)
    caption(f, "One pooled metagenomic sample from ten individuals. Each block in (B) is a distinct "
               "analytical unit — contigs, ORFs, non-redundant genes, CAZyme genes, CGCs and MAGs are "
               "not the same statistical entity.", y=0.02)
    _save(f, comp("Figure1_study_overview"))

    # ---- Figure 2 (double column) -- enlarge B/C; Panel A tall enough for its 3-line labels
    f = plt.figure(figsize=(W2, 4.8))
    gs = f.add_gridspec(2, 2, height_ratios=[0.62, 2.2], width_ratios=[1, 1],
                        hspace=0.5, wspace=0.5)
    aA = f.add_subplot(gs[0, :]); L.draw_fig2a(aA); label(aA, "(A)", dx=-0.02, dy=1.28)
    aB = f.add_subplot(gs[1, 0]); L.draw_fig2b(aB); label(aB, "(B)", dx=-0.06, dy=1.02)
    aC = f.add_subplot(gs[1, 1]); L.draw_fig2c(aC); label(aC, "(C)", dx=-0.06, dy=1.02)
    # v5.1 item 1: compact denominator-cascade note (three distinct denominators).
    caption(f,
            "Denominator cascade (three distinct denominators): (A) Kraken2 read-pair classification over "
            "60,518,373 host-depleted read pairs; (B) 22,147,539 bacterial/archaeal Bracken-estimated "
            "phylum-level read pairs; (C) 22,581,134 genus-classified Bracken-estimated read pairs. "
            "Reconciliation of (B): 22,601,788 all-domain Bracken phylum-level read pairs − 454,249 "
            "viral/eukaryotic phylum-level read pairs = 22,147,539 bacterial/archaeal phylum denominator.",
            y=-0.01)
    _save(f, comp("Figure2_taxonomy"))

    # ---- Figure 3 (double column; 3 groups stacked; short titles)
    f = plt.figure(figsize=(W2, 5.4))
    gs = f.add_gridspec(3, 1, hspace=0.8)
    for i, g in enumerate(["Complex carbon & glycan utilization", "Nutrient biosynthetic potential",
                           "Aromatic-compound transformation & stress response"]):
        a = f.add_subplot(gs[i, 0]); L.draw_fig3_group(a, g, title=FIG3_SHORT[g])
        label(a, f"({'ABC'[i]})", dx=-0.30, dy=1.08)
    caption(f,
            "Annotation-based potential from non-exclusive KEGG pathway modules (one gene may map to "
            "several): potential metabolic capacity, not expression, not metabolic flux, and not "
            "demonstrated host benefit. Broad/global modules (purine, pyrimidine, nicotinate/nicotinamide, "
            "toluene degradation) are in Supplementary Figure S3B.", y=0.03)
    _save(f, comp("Figure3_ecological_function"))

    # ---- Figure 4 (double column) -- more vertical room for the B family ranking
    f = plt.figure(figsize=(W2, 5.8))
    gs = f.add_gridspec(2, 2, height_ratios=[1, 1.55], hspace=0.4, wspace=0.42)
    aA = f.add_subplot(gs[0, 0]); L.draw_fig4a(aA); label(aA, "(A)", dx=-0.10, dy=1.04)
    aC = f.add_subplot(gs[0, 1]); L.draw_fig4c(aC); label(aC, "(C)", dx=-0.10, dy=1.04)
    aB = f.add_subplot(gs[1, :]); L.draw_fig4b(aB); label(aB, "(B)", dx=-0.05, dy=1.02)
    # v5.1 items 2 & 3: three distinct CAZyme counts + Fig4C excluded-category rationale.
    caption(f,
            "CAZyme counts are three distinct quantities: 15,593 unique canonical CAZyme genes; "
            "17,859 non-exclusive gene-to-class assignments (A); and 19,112 non-exclusive "
            "gene-to-family assignments (B). 19,112 exceeds 17,859 because some genes carry more than "
            "one family within the same CAZyme class. (C) Provisional high-confidence plant/fungal "
            "substrate classes only. Fungal-cell-wall/chitin and general oligosaccharide categories "
            "were not shown in the main panel because the supporting CAZy families could not be assigned "
            "specifically enough to dietary fungal-cell-wall degradation or plant-litter substrate "
            "interpretation without substantial ambiguity; these exclusions follow the main_text_eligible "
            "and reviewer-facing justification fields in cazy_family_substrate_map.v3.tsv.",
            y=0.005)
    _save(f, comp("Figure4_cazyme"))

    # ---- Figure 5 (double column) -- central figure; Bacteroidota subtly emphasised
    f = plt.figure(figsize=(W2, 4.2))
    gs = f.add_gridspec(1, 3, width_ratios=[1.1, 3.0, 0.12], wspace=0.08)
    aA = f.add_subplot(gs[0, 0]); aH = f.add_subplot(gs[0, 1]); cax = f.add_subplot(gs[0, 2])
    L.draw_fig5(aA, aH, cax); label(aA, "(A)", dx=-0.10, dy=1.03); label(aH, "(B)", dx=-0.02, dy=1.03)
    caption(f, "Phylum-level contributions to CAZyme-class assignments. Separate axes and denominators "
               "(read-based abundance vs CAZyme-class assignment counts); no enrichment, fold-change or "
               "significance is computed. NA (grey) = no bacterial/archaeal read-based abundance. The "
               "Bacteroidota row is highlighted for orientation only. The 'Other assigned phyla' residual "
               "row aggregates all remaining assigned phyla so each heatmap column total reconciles exactly "
               "to the Figure 4A per-class totals (GH 9,435; GT 4,712; CBM 2,282; CE 850; PL 501; AA 79).",
               y=-0.02)
    _save(f, comp("Figure5_taxon_cazyme"))

    # ---- Figure 6 (double column) -- C full width, D/E half width
    f = plt.figure(figsize=(W2, 7.2))
    gs = f.add_gridspec(4, 2, height_ratios=[0.9, 1.1, 1.0, 1.0], hspace=0.95, wspace=0.28)
    aA = f.add_subplot(gs[0, :]); L.draw_fig6a(aA); label(aA, "(A)", dx=-0.02, dy=1.55)
    aB1 = f.add_subplot(gs[1, 0]); aB2 = f.add_subplot(gs[1, 1])
    L.draw_fig6b(aB1, aB2); label(aB1, "(B)", dx=-0.10, dy=1.06)
    cand = [r for r in L.rd(f"{L.D}/cgc_internal_candidate_table.tsv") if r["representative_selected"] == "TRUE"]
    axes6 = [f.add_subplot(gs[2, :]), f.add_subplot(gs[3, 0]), f.add_subplot(gs[3, 1])]
    for i, (r, ax) in enumerate(zip(cand, axes6)):
        L.draw_cgc_arrows(ax, r["CGC_ID"], show_legend=(i == 0)); label(ax, f"({'CDE'[i]})", dx=-0.02, dy=1.14)
    subnote = "; ".join(
        f"({'CDE'[i]}) {r['CGC_ID']}: {L._short_substrate(r['predicted_substrate_module_PROVISIONAL'])}"
        for i, r in enumerate(cand))
    caption(f,
            "C–E, representative well-contained internal CGCs (both contig margins ≥2 kb; not size-selected). "
            "Arrow direction = strand; colour = gene type (CAZyme/TC/TF/STP). Provisional substrate "
            "associations (see panel Fig 4C mapping): " + subnote + ".", y=0.01)
    _save(f, comp("Figure6_cgc"))

    # ---- Figure 7 (double column)
    f = plt.figure(figsize=(W2, 6.0))
    gs = f.add_gridspec(3, 1, height_ratios=[2.7, 0.7, 0.7], hspace=0.45)
    aA = f.add_subplot(gs[0, 0]); L.draw_fig7a(aA); label(aA, "(A)", dx=-0.06, dy=1.02)
    aB = f.add_subplot(gs[1, 0]); L.draw_fig7b(aB); label(aB, "(B)", dx=-0.02, dy=1.12)
    aC = f.add_subplot(gs[2, 0]); L.draw_fig7c_main(aC); label(aC, "(C)", dx=-0.02, dy=1.12)
    _save(f, comp("Figure7_mags"))

if __name__ == "__main__":
    print("=== render_v5_1.py :: v5.1 final-candidate panels + composites ===")
    panels_all()
    composites_all()
    print(f"\nDONE. {len(made)} outputs to out/panels and out/composites")
