# v5.1 caption notes (audit/caption micro-fixes)

> Historical report. For the December 2026 revision, see the [current index or captions](submission_figure_captions.md).

These caption notes are the recommended manuscript text for the v5.1 audit fixes. Where noted they
are also rendered directly onto the figure (composite caption or in-panel note). No figure values,
denominators, thresholds, inclusion rules, or representative-CGC selections were changed to add them
(the only figure change is the Figure 5 residual display row — see §4).

---

## Figure 2 — denominator cascade (rendered in the composite caption)

**Figure 2 uses three different denominators.** State them explicitly so panels are not read on a
single shared axis:

- **Panel A** — Kraken2 read-pair classification over **60,518,373 host-depleted read pairs**.
- **Panel B** — **22,147,539 bacterial/archaeal** Bracken-estimated **phylum-level** read pairs.
- **Panel C** — **22,581,134 genus-classified** Bracken-estimated read pairs.

**Reconciliation of Panel B:** 22,601,788 all-domain Bracken phylum-level read pairs − 454,249
viral/eukaryotic phylum-level read pairs = **22,147,539** bacterial/archaeal phylum denominator.
(The 12 excluded viral/eukaryotic phyla are listed in `fig2b_bracken_phylum_bac_arch_main.tsv`; the
all-domain view is Supplementary Figure S2B.)

*Figure 2 values are unchanged.*

---

## Figure 4A/4B — three distinct CAZyme counts (rendered: Fig4B in-panel note + composite caption)

CAZyme counts are **three distinct quantities** and must not be conflated:

- **15,593** unique canonical CAZyme genes;
- **17,859** non-exclusive gene-to-**class** assignments (Panel A);
- **19,112** non-exclusive gene-to-**family** assignments (Panel B).

**19,112 exceeds 17,859** because some genes carry **more than one family within the same CAZyme
class** (1,253 extra intra-class family assignments; 1,128 genes have ≥2 families in one class; see
`cazyme_family_multiplicity_summary.tsv`). *Figure 4A values are unchanged.*

---

## Figure 4C — excluded substrate categories (rendered in the composite caption)

Panel C shows **provisional, high-confidence** plant/fungal substrate classes only.
**Fungal-cell-wall/chitin and general oligosaccharide categories were not shown in the main panel**
because the supporting CAZy families could not be assigned specifically enough to dietary
fungal-cell-wall degradation or plant-litter substrate interpretation without substantial ambiguity.
These exclusions follow the `main_text_eligible` and reviewer-facing justification fields in
`cazy_family_substrate_map.v3.tsv`. GH18/chitin is **not** reintroduced as a main-text substrate
category.

---

## Figure 5 — phylum-level contributions; column-total reconciliation (rendered in the caption)

Phylum-level contributions to CAZyme-class assignments. **Separate axes and denominators**
(read-based abundance vs CAZyme-class assignment counts); **no enrichment, fold-change or
significance is computed.** NA (grey) = no bacterial/archaeal read-based abundance. The *Bacteroidota*
row is highlighted for orientation only.

**Residual row (v5.1):** the **"Other assigned phyla"** row aggregates all remaining assigned phyla so
that each heatmap **column total reconciles exactly to the Figure 4A per-class totals**
(GH 9,435; GT 4,712; CBM 2,282; CE 850; PL 501; AA 79; total 17,859). See
`fig5_column_total_reconciliation.tsv`. This residual display row is the *only* figure change in the
v5.1 pass.

---

## Figure 7C — intentional restriction (documented; figure unchanged)

Panel C intentionally lists **only** provenance, binner, GTDB taxonomy, completeness, contamination
and acceptance status for the 2 accepted post hoc MAGs. It carries **no** CAZyme/CGC/KEGG/pathway
columns (no production-equivalent annotation was performed). Coverage and other quality-gate metrics
are listed in [Online Resource 11](../online_resources/Online_Resource_11_exploratory_bin_quality_gates.pdf).
