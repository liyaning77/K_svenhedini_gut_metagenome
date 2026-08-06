# Figure reviewer-defense notes — v5.1

*Kronopolites svenhedini* gut metagenome (`kuanfulong1`). Prepared for the v5.1 final
audit/caption pass, 2026-07-30. These are drafting aids for the manuscript writer, not final
manuscript text. No literature comparisons are invented here; add citations when the manuscript
writer incorporates them.

---

## 1. Kraken2 62.7% unclassified read-pair rate (Figure 2A)

Figure 2A reports 22,602,302 of 60,518,373 host-depleted read pairs classified by Kraken2 (37.3%),
leaving 37,916,071 unclassified (**62.7%**).

**Prepared explanation.** The high unclassified fraction is *not* treated as a pipeline failure by
itself. It most likely reflects a combination of:

- **non-model invertebrate gut-microbiome novelty** — the millipede gut community is phylogenetically
  distant from the human/host-associated taxa that dominate reference databases;
- **incomplete representation of millipede-associated microbes** in current reference databases, so
  many genuine reads have no close reference match;
- **residual non-bacterial / eukaryotic / dietary DNA** (plant litter and fungal material the animal
  ingests) that is not represented, or only sparsely represented, in the classification database;
- **the conservative nature of read-level exact-k-mer classification** — Kraken2 leaves a read
  unclassified rather than forcing a low-confidence assignment, which is the desired behaviour for a
  novel community but inflates the unclassified count.

The manuscript should **discuss this explicitly** and should **avoid over-interpreting the classified
fraction as the complete community**: the classified 37.3% is a lower bound on community composition,
biased toward reference-represented lineages. Assembly- and ORF-based views (Supplementary Figure S2,
Kaiju ORF-level) are provided precisely because they use a different denominator and give a
complementary, not identical, coverage picture.

> Do not add quantitative literature comparisons ("comparable to X% reported in …") unless the
> manuscript writer later supplies citations.

---

## 2. Figure 5 redesign — ratification (why class-level, not taxon-by-substrate)

**Logged decision.** Figure 5 was **intentionally redesigned** to show *taxon-level contributions to
CAZyme-class assignments* (a phylum × CAZyme-class count heatmap), **rather than a taxon-by-substrate
degradation plot.**

**Reason.** A taxon-by-substrate plot would **compound two independent sources of uncertainty**:
(i) taxonomic-assignment uncertainty for the contributing genes, and (ii) the *provisional*
family→substrate mapping uncertainty already flagged for Figure 4C / Figure 6C–E. Multiplying an
uncertain taxonomy by an uncertain substrate call would produce a figure whose cells could not be
defended individually. The class-level heatmap uses only the CAZyme-class assignment (a direct,
non-provisional annotation output) crossed with phylum, and is therefore **more defensible**.

**Standing caveat kept on the figure and in the caption:** *separate axes and denominators
(read-based abundance vs CAZyme-class assignment counts); no enrichment, fold-change or significance
is computed.* Read-based abundance (Panel A, bac/arch denominator 22,147,539) and CAZyme-class
assignment counts (Panel B) are different units and are juxtaposed descriptively only.

**v5.1 column-total reconciliation.** Panel B now includes a residual row **"Other assigned phyla"** so
that each CAZyme-class column total reconciles **exactly** to the Figure 4A per-class totals
(GH 9,435; GT 4,712; CBM 2,282; CE 850; PL 501; AA 79; total 17,859). See
`fig5_column_total_reconciliation.tsv` and `scripts/reconcile_fig5_columns.py`.

---

## 3. Figure 7C — intentional restriction (post hoc MAGs)

**Logged decision.** Figure 7C intentionally includes **only**: provenance (post-hoc MAG ID),
binner, GTDB taxonomy, completeness, contamination, and acceptance status for the 2 accepted post
hoc MAGs (`maxbin2_mb.002`, `semibin2_SemiBin_23`).

It **deliberately does not** carry CAZyme, CGC, KEGG, or pathway columns, because the post hoc MAGs
have **not** undergone production-equivalent functional annotation. Adding such columns would
falsely imply parity with the 3 production MAGs in Figure 7B. This restriction must not be relaxed
unless production-equivalent annotation is explicitly performed and audited.

Coverage was **not** added as a column: it was judged to add clutter without changing the message,
and any coverage/quality-gate metrics remain in the supplementary audit table (Supplementary Figure
S9: frac_Bacteria, coverage CV, GC weighted SD, FASTA MD5). The post hoc MAGs remain **separate**
from the frozen production set (86 bins / 3 MAGs); they are not merged into it.

---

## 4. CGC composition categories (Figure 6A) — correct labels

The four **mutually exclusive** Figure 6A component-combination categories are, correctly:

| category | n_CGCs | % of 1,371 |
|---|---:|---:|
| **CAZyme+TC** | 1,194 | 87.09 |
| **CAZyme+TC+STP** | 121 | 8.83 |
| **CAZyme+TC+TF** | 33 | 2.41 |
| **CAZyme+TC+TF+STP** | 23 | 1.68 |

**TC (transporter) is the common base in all four categories.** The categories must **never** be
written as "CAZyme+STP" or "CAZyme+TF" (i.e. without TC) — those labels would be incorrect. A repo
scan during the v5.1 pass found no such mislabel in the current data or documentation
(`figure_audit/cgc_exact_combination_counts.tsv` is authoritative); this table is recorded here so
the correct form is unambiguous going forward.

---

## 5. Other standing caveats (unchanged from v5)

- **Figure 3** — annotation-based *potential* from non-exclusive KEGG pathway modules; not
  expression, not flux, not demonstrated host benefit. Broad/global modules are in Supplementary S3B.
- **Figure 4C / Figure 6C–E** — family→substrate associations are **PROVISIONAL**. Fungal-cell-wall/
  chitin (e.g. GH18) and general oligosaccharide categories are intentionally **excluded** from the
  main Figure 4C because their families cannot be assigned specifically enough to dietary
  fungal-cell-wall degradation or plant-litter substrate without substantial ambiguity (per the
  `main_text_eligible` / reviewer-facing justification fields in `cazy_family_substrate_map.v3.tsv`).
- **BGC main-text panel** — intentionally absent (upstream GECCO "63 intact" status defect); unchanged.
