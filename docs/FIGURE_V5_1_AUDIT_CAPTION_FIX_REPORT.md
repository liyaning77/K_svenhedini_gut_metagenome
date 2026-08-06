# FIGURE AUDIT / CAPTION MICRO-FIX REPORT — v5.1 (final audit + caption pass)

**Organism:** *Kronopolites svenhedini* gut metagenome (`kuanfulong1`).
**Input:** v5 (`figures_v5_final_visual_polish`) — preserved unchanged. v1–v5 outputs are not modified.
**Frozen production:** v19.1, manifest MD5 `4ffb565a459ca53b1ec5f517203a5efa` — **unchanged**.
**Date:** 2026-07-30.
**Scope:** audit / caption micro-fixes only. This is **not** a figure redesign. No biological
definition, source table, denominator, threshold, inclusion rule, representative-CGC selection, or
the overall v5 layout was changed — **except** the single allowed addition of a residual display row
to Figure 5B (item 4). See §Confirmation.

---

## 1. Deliverables (this pass)

| # | Deliverable | Where |
|---|---|---|
| 1 | Figure 2 denominator-cascade note | rendered in `Figure2_taxonomy` caption; `CAPTIONS_V5_1.md` |
| 2 | Figure 4B 19,112 family-level total note | in-panel note on `Fig4B`; `Figure4_cazyme` caption; `CAPTIONS_V5_1.md` |
| 3 | Figure 4C excluded-substrate note | `Figure4_cazyme` caption; `CAPTIONS_V5_1.md` |
| 4 | Figure 5 column-total reconciliation table | `fig5_column_total_reconciliation.tsv` (+ `scripts/reconcile_fig5_columns.py`) |
| 5 | Figure 5 residual row (reconciles to Fig 4A) | `Fig5_abundance_vs_cazyme`, `Figure5_taxon_cazyme` |
| 6 | Figure 5 redesign-ratification note | `FIGURE_REVIEWER_DEFENSE_NOTES.md` §2 |
| 7 | Figure 7C intentional-restriction note | `FIGURE_REVIEWER_DEFENSE_NOTES.md` §3 |
| 8 | Kraken2 unclassified discussion | `FIGURE_REVIEWER_DEFENSE_NOTES.md` §1 |
| 9 | Updated source/output/checksum manifest | `SOURCE_OUTPUT_MANIFEST_V5_1.tsv` |
| 10 | Confirmation of no source/threshold/rule changes | §Confirmation (below) |

---

## 2. Item-by-item

### Item 1 — Figure 2 denominator cascade
A compact three-denominator note was added to the Figure 2 composite caption and to
`CAPTIONS_V5_1.md`: Panel A over 60,518,373 host-depleted read pairs; Panel B over 22,147,539
bacterial/archaeal phylum-level read pairs; Panel C over 22,581,134 genus-classified read pairs; with
the Panel-B reconciliation 22,601,788 − 454,249 = 22,147,539. **No Figure 2 value changed.**

### Item 2 — Figure 4B family-level total
An in-panel note on Fig4B (and the Figure 4 caption) states **Total family-level assignments =
19,112** (non-exclusive gene→family), explicitly distinguished from **15,593** unique canonical
CAZyme genes and **17,859** non-exclusive gene→class assignments. 19,112 > 17,859 because some genes
carry >1 family within the same class. **No Figure 4A value changed.**

### Item 3 — Figure 4C excluded categories
The Figure 4 caption explains that fungal-cell-wall/chitin and general oligosaccharide categories are
absent from the main panel (families not specifically assignable without substantial ambiguity; per
the `main_text_eligible` / reviewer-facing justification fields in `cazy_family_substrate_map.v3.tsv`).
GH18/chitin is **not** reintroduced as a main-text substrate category.

### Items 4 & 5 — Figure 5 reconciliation + residual row
`scripts/reconcile_fig5_columns.py` compares the plotted Figure 5B per-class column totals against the
Figure 4A totals and writes `fig5_column_total_reconciliation.tsv`. The 10 displayed phyla alone sum
to less than Figure 4A, so a residual row **"Other assigned phyla"** (= Fig4A class total − sum over
displayed phyla) was added to Panel B. Column totals now close **exactly**:

| class | displayed | residual | Fig 5B total | Fig 4A | reconciles |
|---|---:|---:|---:|---:|:--:|
| GH | 9,277 | 158 | **9,435** | 9,435 | YES |
| GT | 4,642 | 70 | **4,712** | 4,712 | YES |
| CBM | 2,252 | 30 | **2,282** | 2,282 | YES |
| CE | 838 | 12 | **850** | 850 | YES |
| PL | 490 | 11 | **501** | 501 | YES |
| AA | 79 | 0 | **79** | 79 | YES |
| **TOTAL** | 17,578 | 281 | **17,859** | 17,859 | YES |

The standing warning is retained: *separate axes and denominators; no enrichment, fold-change or
significance is computed.* No enrichment ratios or statistical tests were computed.

> **Audit note (not changed here):** the auxiliary full-taxon table
> `figure_audit/taxon_cazyme_absolute_counts.tsv` sums to **exactly 2×** the Figure 4A per-class
> totals (a genuine 2× multiplicity in that table). The residual is therefore derived from the
> **canonical Figure 4A totals**, not from that table, so the reconciliation is exact and
> self-consistent. Fixing the 2× auxiliary table is out of scope for this caption/audit pass.

### Item 6 — Figure 5 redesign ratification
Logged in `FIGURE_REVIEWER_DEFENSE_NOTES.md` §2: Figure 5 shows *taxon-level contributions to CAZyme
class assignments* rather than taxon-by-substrate, because the latter would compound taxonomic and
provisional-substrate uncertainty; the class-level heatmap is more defensible.

### Item 7 — Figure 7C intentional restriction
Logged in `FIGURE_REVIEWER_DEFENSE_NOTES.md` §3. Figure 7C keeps only provenance, binner, GTDB
taxonomy, completeness, contamination and acceptance status for the 2 post hoc MAGs. **No CAZyme/CGC/
KEGG/pathway column was added** (no production-equivalent annotation). Coverage was **not** added (it
adds clutter without changing the message and remains in Supplementary S9). Figure 7C is unchanged.

### Item 8 — Kraken2 unclassified discussion
`FIGURE_REVIEWER_DEFENSE_NOTES.md` §1 provides the prepared explanation for the 62.7% unclassified
rate (non-model gut novelty; incomplete reference representation; residual non-bacterial/eukaryotic/
dietary DNA; conservative exact-k-mer classification), and advises against over-interpreting the
classified fraction as the complete community. No literature comparisons were invented.

### Item 9 — CGC category documentation correction
A repo-wide scan (`*.md`, `*.py`, `*.tsv`) for "CAZyme+STP" / "CAZyme+TF" **without TC** found **no
mislabel** in current data or documentation. The authoritative categories
(`figure_audit/cgc_exact_combination_counts.tsv`) are the four mutually exclusive combinations, all
sharing the TC base: **CAZyme+TC** (1,194), **CAZyme+TC+STP** (121), **CAZyme+TC+TF** (33),
**CAZyme+TC+TF+STP** (23). The correct form is recorded in `FIGURE_REVIEWER_DEFENSE_NOTES.md` §4 and
here so it is unambiguous going forward.

### Item — Final export (watermarks)
PDF and SVG are the clean **final-candidate** vector deliverables and contain **no watermark** of any
kind (verified: 0 hits for "DRAFT"/"review copy" in all SVGs and spot-checked PDFs). PNGs are review
copies only and carry the label **"v5.1 final-candidate - PNG review copy"** outside every plotting
area — the word **DRAFT is no longer used** anywhere.

---

## 3. Reconstructed inputs (upstream deletion — provenance)

Between the v5 render and this pass, the external input directory `kuanfulong1/figures/data/` was
**deleted filesystem-wide**. Four inputs v5 read from there no longer existed, so v5.1 rebuilds them
into its own `data/` (making v5.1 self-contained) from **authoritative surviving sources**, via
`scripts/reconstruct_missing_inputs.py`. Every value was cross-checked against the preserved v5 SVGs:

| file | figure | reconstruction source | verification |
|---|---|---|---|
| `cgc_per_cgc_gene_counts.tsv` | Fig 6B | `figure_audit/cgc_component_membership.tsv` (n_genes/CGC) + v5 internal-candidate table (edge status) | 491 internal / 880 edge / median 3 — matches v5 SVG |
| `prod_mag_functional_summary.tsv` | Fig 7B | comp/cont from `manifest/mag_qc_summary.tsv`; size/N50/contigs **computed** from `production/step22/gtdbtk_in/<bin>.fa`; CAZy/CGC from `denominator_audit_v3.tsv` | 341/5904, 692/7212, 706/5697 — matches v5 SVG exactly |
| `posthoc_mag_7C_restricted.tsv` | Fig 7C, S9 | taxonomy from v19.2 gtdbtk; comp/cont from v19.2 dereplication; frac/CV/GC from v5 S9 SVG; `fasta_md5` **computed** from v19.2 `gtdbtk/in/<mag>.fa` | md5 prefixes `fe5674f30d0d…`, `4aeab3f4b032…` match v5 S9 SVG |
| `_eggnog_raw_summary.txt` | Supp S3 | COG per-category counts = exact v5 S3 SVG integers; scheme-coverage counts recovered from the v5 S3 SVG integer percentages of 773,034 | reproduces the displayed integer percentages exactly |

The reconstructed inputs are labelled `RECONSTRUCTED_UPSTREAM_DELETED` in the manifest (Section 2) and
do **not** count as source-table edits. **All 17 original v5 data tables remain byte-identical**
(manifest verdict: 0 original tables differ). Only `_eggnog_raw_summary.txt` contains any non-exact
value (the six scheme-coverage counts, which reproduce the displayed integer percentages); it feeds
Supplementary S3 only and no main-figure quantity.

---

## 4. Confirmation — no source data / thresholds / denominators / rules changed

- **Source data:** all 17 original v5 data tables are **byte-identical** to v5
  (`SOURCE_OUTPUT_MANIFEST_V5_1.tsv` §2, 0 differing). `figlib_v5_1` is a fork of the proven v5 draw
  logic; per-panel computations share the same code path.
- **Denominators / thresholds / inclusion rules / biological definitions / representative-CGC
  selections:** unchanged. The three representative CGCs remain `k127_1358008_CGC3`,
  `k127_997404_CGC1`, `k127_622125_CGC1`.
- **The only figure change** is the addition of the Figure 5B residual display row **"Other assigned
  phyla"**, which makes column totals reconcile exactly to Figure 4A and introduces no new source
  value (the residual is derived from the canonical Figure 4A totals). Everything else added in this
  pass is caption text or an annotating in-panel note.
- **No enrichment ratio, fold-change, or statistical test** was computed anywhere.

---

## 5. Reproduce

```bash
PY=/ifs1/User/liyaning/.conda/envs/bigscape/bin/python3
cd /ifs1/User/liyaning/kuanfulong1/figures_v5_1_final_audit_caption_fix/scripts
$PY reconstruct_missing_inputs.py   # restore the 4 deleted figures/data inputs into ../data
$PY reconcile_fig5_columns.py       # Fig5B column-total reconciliation table (asserts exact closure)
$PY render_v5_1.py                  # 20 panels + 7 composites (clean pdf+svg + png review copy)
$PY render_supp_v5_1.py             # 7 supplementary figures
$PY build_manifest_v5_1.py          # SOURCE_OUTPUT_MANIFEST_V5_1.tsv + data-integrity check
```

## 6. Deliverable files

- `out/panels/` (20), `out/composites/` (7), `out/supplementary/` (7) — each **PDF + SVG + PNG** (102 files)
- `SOURCE_OUTPUT_MANIFEST_V5_1.tsv` — output checksums + data-integrity proof (17/17 original identical)
- `fig5_column_total_reconciliation.tsv` — Figure 5B → Figure 4A reconciliation (exact)
- `CAPTIONS_V5_1.md` — caption notes (items 1–3, 5, 7)
- `FIGURE_REVIEWER_DEFENSE_NOTES.md` — Kraken2 defense + Fig 5 / Fig 7C ratification + CGC categories
- `FIGURE_V5_1_AUDIT_CAPTION_FIX_REPORT.md` — this file
- `scripts/figlib_v5_1.py`, `render_v5_1.py`, `render_supp_v5_1.py`, `build_manifest_v5_1.py`,
  `reconcile_fig5_columns.py`, `reconstruct_missing_inputs.py`
- `data/` — 17 original tables (byte-identical to v5) + 4 reconstructed inputs (provenance in §3)
