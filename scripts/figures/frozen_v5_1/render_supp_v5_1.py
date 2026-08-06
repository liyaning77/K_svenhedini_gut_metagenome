#!/usr/bin/env python3
"""
render_supp_v2.py -- supplementary figures for the DRAFT v2 revision:
  S2  Complementary read-pair- (Kraken2) and ORF-based (Kaiju) taxonomic COVERAGE, two
      independent summaries with separate axes/denominators (NOT one shared quantitative axis).
  S2B all-domain Bracken phylum composition (incl. viral/eukaryotic), original denominator.
  S3  Global annotation overview: COG categories + annotation-scheme coverage (moved from old Fig 3).
  S4  full CAZy family ranking INCLUDING GH0/GT0 (unclassified-within-class labels).
  S9  post hoc MAG internal-gate audit fields (frac_Bacteria, coverage CV, GC variation, MD5).
All vector (pdf/svg) clean + png review copy with DRAFT v2 label.
"""
import os, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import figlib_v5_1 as L

SOUT = f"{L.ROOT}/figures_v5_1_final_audit_caption_fix/out/supplementary"
os.makedirs(SOUT, exist_ok=True)
made = []

PNG_REVIEW_LABEL = "v5.1 final-candidate - PNG review copy"

def _save(fig, stem):
    # clean vector (no watermark); PNG review copy only gets the label. Supplementary
    # suptitles run long across the top, so the label goes in the BOTTOM margin
    # (below any caption / x-axis label), clear of all axes, ticks and legends.
    fig.savefig(f"{SOUT}/{stem}.pdf"); fig.savefig(f"{SOUT}/{stem}.svg")
    t = fig.text(0.995, -0.12, PNG_REVIEW_LABEL, ha="right", va="top",
                 fontsize=6.5, color=L.MUTE, style="italic")
    fig.savefig(f"{SOUT}/{stem}.png", dpi=300); t.remove(); plt.close(fig)
    made.append(stem); print("  rendered", stem)

# ---------- S2 : classifier coverage, two independent panels ----------
def figS2():
    d = {r["tool"]: r for r in L.rd(f"{L.AUD}/classifier_denominator_audit.tsv")}
    k = d["Kraken2"]; j = d["Kaiju"]
    ktot, kcl = int(k["total_input"]), int(k["classified"])
    jtot = 1009133; jcl = 660978  # from Kaiju audit row (ORF-level)
    f, ax = plt.subplots(1, 2, figsize=(7.2, 2.5))
    def draw(a, tot, cl, ccol, unit):
        pc = 100*cl/tot; pu = 100 - pc
        a.barh([0], [pc], color=ccol, height=0.62, zorder=3)
        a.barh([0], [pu], left=[pc], color=L.GRAY, height=0.62, zorder=3)
        a.text(pc/2, 0, f"classified\n{cl:,}\n({pc:.1f}%)", ha="center", va="center",
               color="white", weight="bold", fontsize=7)
        a.text(pc + pu/2, 0, f"unclassified\n{tot-cl:,}\n({pu:.1f}%)", ha="center", va="center",
               color="white", weight="bold", fontsize=7)
        a.set_xlim(0, 100); a.set_ylim(-0.5, 0.5); a.set_yticks([])
        a.set_xlabel(unit, fontsize=7.5); a.spines["left"].set_visible(False)
    draw(ax[0], ktot, kcl, "#0072B2", "% of read pairs")
    ax[0].set_title(f"Kraken2 (read pairs)\ndenominator = {ktot:,}", fontsize=7.6)
    draw(ax[1], jtot, jcl, "#009E73", "% of ORFs")
    ax[1].set_title(f"Kaiju (protein-coding ORFs)\ndenominator = {jtot:,}", fontsize=7.6)
    f.subplots_adjust(top=0.74)
    f.suptitle("Supplementary Figure S2  Complementary read-pair- and ORF-based taxonomic profiles",
               fontsize=8.5, y=1.08)
    f.text(0.5, -0.08, "Two independent classification-coverage summaries. Units and denominators differ "
           "(read pairs vs ORFs); the panels are NOT plotted on a shared quantitative axis.",
           ha="center", va="top", fontsize=7, color=L.MUTE, wrap=True)
    _save(f, "FigS2_classifier_complementary")

# ---------- S2B : all-domain Bracken phylum ----------
def figS2b():
    rows = L.rd(f"{L.D}/fig2b_bracken_phylum_all_domain_supp.tsv")
    meta = L.rd_comments(f"{L.D}/fig2b_bracken_phylum_all_domain_supp.tsv")
    denom = int(meta["all_domain_denominator"])
    rows = rows[::-1]
    names = [r["phylum"] for r in rows]; pct = [float(r["pct_of_all_domain"]) for r in rows]
    cols = []
    for r in rows:
        if r["domain_class"] == "excluded_from_main": cols.append("#D55E00")
        elif r["phylum"] in ("Others",): cols.append(L.GRAY)
        else: cols.append("#0072B2")
    f, ax = plt.subplots(figsize=(6.2, 4.4))
    ax.barh(range(len(names)), pct, color=cols, height=0.68, zorder=3)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([f"$\\it{{{n}}}$" if L.italic(n) else n for n in names], fontsize=7)
    for i, v in enumerate(pct): ax.text(v + max(pct)*0.01, i, f"{v:.2f}%", va="center", fontsize=6.5, color=L.INK)
    ax.set_xlim(0, max(pct)*1.16); ax.set_xlabel(f"% of all-domain Bracken classified read pairs (denom = {denom:,})", fontsize=7)
    ax.legend(handles=[Patch(color="#0072B2", label="bacteria/archaea"),
                       Patch(color="#D55E00", label="viral/eukaryotic (excluded from main-text Fig 2B)"),
                       Patch(color=L.GRAY, label="Others")], fontsize=6.5, frameon=False, loc="lower right")
    f.suptitle("Supplementary Figure S2B  All-domain read-based phylum composition (Bracken)", fontsize=8.5, y=1.0)
    _save(f, "FigS2B_phylum_all_domain")

# ---------- S3 : COG + annotation-scheme coverage ----------
COGDESC = {"J": "Translation", "A": "RNA processing", "K": "Transcription", "L": "Replication/repair",
"B": "Chromatin", "D": "Cell cycle/division", "Y": "Nuclear str.", "V": "Defense", "T": "Signal transduction",
"M": "Cell wall/membrane", "N": "Cell motility", "Z": "Cytoskeleton", "W": "Extracellular", "U": "Traffic/secretion",
"O": "PTM/chaperones", "C": "Energy production", "G": "Carbohydrate metab.", "E": "Amino-acid metab.",
"F": "Nucleotide metab.", "H": "Coenzyme metab.", "I": "Lipid metab.", "P": "Inorg-ion metab.",
"Q": "Secondary metab.", "S": "Function unknown"}
SUPER = {**{k: "Information storage" for k in "JAKLB"}, **{k: "Cellular processes" for k in "DYVTMNZWUO"},
         **{k: "Metabolism" for k in "CGEFHIPQ"}, "S": "Poorly characterized"}
SUPCOL = {"Information storage": "#0072B2", "Cellular processes": "#009E73",
          "Metabolism": "#E69F00", "Poorly characterized": L.GRAY}
def figS3():
    cog = {}; cov = {}
    for line in open(f"{L.D}/_eggnog_raw_summary.txt"):
        p = line.rstrip("\n").split("\t")
        if p[0] == "COG" and len(p) >= 3: cog[p[1]] = int(p[2])
        elif len(p) == 2: cov[p[0]] = int(p[1])
    cats = sorted([c for c in cog if c in COGDESC], key=lambda c: -cog[c])
    f, ax = plt.subplots(1, 2, figsize=(7.2, 4.4), gridspec_kw={"width_ratios": [1.55, 1]})
    yy = list(range(len(cats)))[::-1]
    ax[0].barh(yy, [cog[c] for c in cats], color=[SUPCOL[SUPER[c]] for c in cats], height=0.72, zorder=3)
    ax[0].set_yticks(yy); ax[0].set_yticklabels([f"{c}  {COGDESC[c]}" for c in cats], fontsize=6.6)
    ax[0].set_xlabel("gene COG-category occurrences (non-exclusive)", fontsize=7)
    ax[0].set_title("(A) COG functional categories", fontsize=8)
    for y, c in zip(yy, cats): ax[0].text(cog[c] + 900, y, f"{cog[c]:,}", va="center", fontsize=6.5)
    ax[0].set_xlim(0, max(cog.values())*1.16)
    ax[0].legend(handles=[Patch(color=v, label=k) for k, v in SUPCOL.items()], fontsize=6.5, frameon=False, loc="lower right")
    schemes = [("COG", "with_COG"), ("KEGG KO", "with_KEGG_ko"), ("KEGG module", "with_KEGG_module"),
               ("GO", "with_GO"), ("EC", "with_EC"), ("CAZy field", "with_CAZy_field")]
    tot = cov["total_annotated"]; names = [s[0] for s in schemes][::-1]; v = [cov[s[1]] for s in schemes][::-1]
    ax[1].barh(range(len(names)), [100*x/tot for x in v], color="#CC79A7", height=0.66, zorder=3)
    ax[1].set_yticks(range(len(names))); ax[1].set_yticklabels(names, fontsize=7.5)
    for i, x in enumerate(v): ax[1].text(100*x/tot + 1, i, f"{100*x/tot:.0f}%", va="center", fontsize=6.5)
    ax[1].set_xlabel(f"% of {tot:,} annotated genes", fontsize=7)
    ax[1].set_title("(B) Annotation-scheme coverage", fontsize=8); ax[1].set_xlim(0, 105)
    f.suptitle("Supplementary Figure S3  Global annotation overview and annotation-scheme coverage "
               "(eggNOG-mapper 2.0.1)", fontsize=8.5, y=1.02)
    f.text(0.5, -0.03, "COG categories are non-exclusive (one gene may carry several letters). "
           "Coverage denominator = 773,034 annotated non-redundant genes.", ha="center", fontsize=6.5, color=L.MUTE)
    _save(f, "FigS3_annotation_overview")

# ---------- S4 : full family ranking incl GH0/GT0 ----------
def figS4():
    rows = L.rd(f"{L.D}/cazyme_family_counts_v2.tsv")[:30][::-1]
    names = [r["cazy_family"] for r in rows]; vals = [int(r["n_genes"]) for r in rows]
    cols = [("#000000" if r["unclassified_within_class"] == "TRUE" else L.CLASSCOL.get(r["class"], L.GRAY)) for r in rows]
    f, ax = plt.subplots(figsize=(6.2, 6.4))
    ax.barh(range(len(names)), vals, color=cols, height=0.76, zorder=3)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=6.6)
    for i, v in enumerate(vals): ax.text(v + max(vals)*0.008, i, f"{v}", va="center", fontsize=6.5)
    ax.set_xlim(0, max(vals)*1.1); ax.set_xlabel("Non-exclusive gene-to-family assignments", fontsize=7.3)
    ax.legend(handles=[Patch(color=L.CLASSCOL[c], label=c) for c in L.CLASS_ORDER] +
              [Patch(color="#000000", label="GH0/GT0 (unclassified within class)")],
              fontsize=6.5, frameon=False, loc="lower right", ncol=2)
    f.suptitle("Supplementary Figure S4  Complete top-30 CAZy family ranking (incl. GH0/GT0)", fontsize=8.5, y=1.0)
    _save(f, "FigS4_families_full")

# ---------- S9 : post hoc MAG internal-gate audit ----------
def figS9():
    rows = L.rd(f"{L.D}/posthoc_mag_7C_restricted.tsv")
    hdr = ["Post hoc MAG", "frac_Bacteria", "coverage CV", "GC weighted SD", "FASTA MD5 (prefix)"]
    tbl = [[r["post_hoc_MAG"].replace("maxbin2_", "").replace("semibin2_", ""),
            r["frac_bacteria"], r["cov_CV"], r["GC_wSD"], r["fasta_md5"][:12] + "…"] for r in rows]
    f, ax = plt.subplots(figsize=(7.2, 2.6))
    L._table(ax, hdr, tbl, [0.20, 0.16, 0.15, 0.18, 0.22], headcol="#0072B2")
    f.suptitle("Supplementary Figure S9  Post hoc MAG internal-gate audit metrics", fontsize=8.5, y=0.98)
    f.text(0.5, 0.04, "Audit-oriented internal quality-gate metrics for the 2 accepted post hoc MAGs. "
           "No CAZyme/CGC/pathway comparison is shown (no production-equivalent annotation).",
           ha="center", va="top", fontsize=7, color=L.MUTE, wrap=True)
    _save(f, "FigS9_posthoc_audit")

# ---------- S3B : Fig 3 modules moved out of the main panels (global/other metabolism) ----------
def figS3b():
    rows = [r for r in L.rd(f"{L.D}/fig3_ecological_modules_audit.tsv")
            if r["inclusion_status"] == "supplementary"]
    rows = sorted(rows, key=lambda r: int(r["gene_count"]))
    names = [f"{r['pathway_or_module']}" for r in rows]
    vals = [int(r["gene_count"]) for r in rows]; pct = [float(r["percentage"]) for r in rows]
    f, ax = plt.subplots(figsize=(6.4, 2.8))
    ax.barh(range(len(names)), vals, color=L.GRAY, height=0.62, zorder=3)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=7)
    for i, (v, p) in enumerate(zip(vals, pct)):
        ax.text(v + max(vals)*0.01, i, f"{v:,} ({p:.1f}%)", va="center", fontsize=6.5, color=L.INK)
    ax.set_xlim(0, max(vals)*1.25); ax.set_xlabel("genes (eggNOG KEGG_Pathway); denom 988,084", fontsize=7)
    f.suptitle("Supplementary Figure S3B  Broad/global metabolism pathways excluded from main Figure 3",
               fontsize=8.5, y=1.02)
    f.text(0.5, -0.06, "Purine/pyrimidine metabolism = core nucleotide metabolism (not host provisioning); "
           "nicotinate and toluene degradation moved here as broad/weakly-linked categories.",
           ha="center", fontsize=6.5, color=L.MUTE)
    _save(f, "FigS3B_global_metabolism_excluded")

# ---------- S5B : all-domain Fig 5 abundance (for comparison with the bac/arch main panel) ----------
def figS5b():
    rows = L.rd(f"{L.D}/fig5_abundance_all_domain_supp.tsv")
    meta = L.rd_comments(f"{L.D}/fig5_abundance_all_domain_supp.tsv")
    denom = int(meta["all_domain_denominator"])
    phyla = [r["phylum"] for r in rows]
    pct = [float(r["bracken_pct_of_all_domain"]) if r["bracken_pct_of_all_domain"] != "NA" else 0.0 for r in rows]
    f, ax = plt.subplots(figsize=(5.6, 4.0))
    ax.barh(range(len(phyla)), pct, color=[L.taxcolor(p) for p in phyla], height=0.68, zorder=3)
    ax.invert_yaxis()
    ax.set_yticks(range(len(phyla)))
    ax.set_yticklabels([f"$\\it{{{p}}}$" if L.italic(p) else p for p in phyla], fontsize=7)
    for i, (v, r) in enumerate(zip(pct, rows)):
        lab = f"{v:.2f}%" if r["bracken_pct_of_all_domain"] != "NA" else "NA"
        ax.text(max(pct)*0.02 if v == 0 else v + max(pct)*0.02, i, lab, va="center", fontsize=6.5, color=L.INK)
    ax.set_xlim(0, max(pct)*1.2)
    ax.set_xlabel(f"Bracken read-based % of ALL-domain classified (denom {denom:,})", fontsize=6.8)
    f.suptitle("Supplementary Figure S5B  All-domain read-based abundance of the Figure 5 phyla", fontsize=8.5, y=1.0)
    _save(f, "FigS5B_abundance_all_domain")

if __name__ == "__main__":
    print("=== render_supp_v3.py :: supplementary figures ===")
    figS2(); figS2b(); figS3(); figS3b(); figS4(); figS5b(); figS9()
    print(f"\nDONE. {len(made)} supplementary figures to out/supplementary")
