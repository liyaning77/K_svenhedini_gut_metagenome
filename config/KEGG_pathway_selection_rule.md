# KEGG pathway selection rule for the main figure (Figure 3)

**Project:** *Kronopolites svenhedini* gut metagenome (`kuanfulong1`), SOP v19.1.
**Current deliverable:** [Online Resource 7 workbook](../online_resources/Online_Resource_07_full_KEGG_pathway_statistics.xlsx).
**Authoritative selection record:** `figures_v5_1_final_audit_caption_fix/data/fig3_ecological_modules_audit.tsv`.

## 1. What is counted, and over what denominator

- **Source:** eggNOG-mapper v2.0.1 `KEGG_Pathway` column, run on the non-redundant gene catalogue
  `production/step11/nr_gene_set.faa` (command recorded in the file header of
  `production/step14/eggnog.emapper.annotations`).
- **Aggregation:** for each gene, the `ko`-prefixed pathway IDs in the `KEGG_Pathway` field are
  de-duplicated (so a gene is counted at most once per pathway), then summed across genes.
  eggNOG emits each pathway under both a `koXXXXX` and an equivalent `mapXXXXX` identifier; only the
  `ko` form is counted to avoid double-counting. This reproduces the Figure-3 audit counts exactly
  (e.g. ko00500 = 10,782; ko01230 = 29,649).
- **Denominator:** the full non-redundant catalogue = **988,084 genes** (`pct_of_nr_catalogue_988084`).
  A secondary denominator, **321,565 genes carrying ≥1 KEGG pathway**, is also reported
  (`pct_of_kegg_annotated_321565`). Percentages are annotation-based potential, not expression.
- **Result:** **399 distinct KEGG pathways** are present; all are listed in the full table.

## 2. The selection rule (pre-defined, ecology-oriented, descriptive)

Figure 3 is **not** a ranked list of the most abundant pathways, and it is **not** the output of a
statistical enrichment test (no enrichment ratio, fold-change, or significance is computed anywhere
in this study). It is a **pre-defined, ecology-oriented descriptive grouping** chosen to narrate the
three functional axes relevant to a detritivorous millipede gut community. The rule has three parts:

1. **Three fixed ecological groups, defined before inspecting counts:**
   - *Complex carbon & glycan utilization* — the plant-litter / complex-carbohydrate processing axis.
   - *Nutrient biosynthetic potential* — candidate host-provisioning (amino acids, cofactors/vitamins).
   - *Aromatic-compound transformation & stress response* — plant-phenolic/aromatic handling and
     oxidative-stress response, relevant to a lignin-rich detritivore diet.

2. **A pathway is shown in the main figure only if it is directly and specifically interpretable
   within one of those three axes** (`inclusion_status = included`). Pathways that are broad/global
   metabolism, core housekeeping, or only weakly linked to the detritivory narrative are moved to
   **Supplementary Figure S3B** (`inclusion_status = supplementary`) rather than deleted — they remain
   fully visible, just not in the main panel. All other pathways appear in this Online Resource table
   only (`selection_status = not_shown`).

3. **Every inclusion and every relegation carries a written rationale and, where relevant, a caution
   note** (columns `selection_rationale`, `caution_note`), frozen in the Figure-3 audit table.

This framing is deliberately conservative: it declares the grouping up front, keeps the excluded
broad/global pathways in the supplement, and attaches the reasoning to each pathway — which is what
distinguishes a descriptive ecological grouping from post-hoc cherry-picking.

## 3. Main-figure pathways (11, `inclusion_status = included`)

| KEGG | pathway | group | genes | % of NR |
|---|---|---|---:|---:|
| ko00500 | Starch and sucrose metabolism | Complex carbon & glycan | 10,782 | 1.09 |
| ko00040 | Pentose and glucuronate interconversions | Complex carbon & glycan | 5,055 | 0.51 |
| ko00520 | Amino sugar and nucleotide sugar metabolism | Complex carbon & glycan | 11,662 | 1.18 |
| ko00052 | Galactose metabolism | Complex carbon & glycan | 6,957 | 0.70 |
| ko00511 | Other glycan degradation | Complex carbon & glycan | 2,996 | 0.30 |
| ko01230 | Biosynthesis of amino acids | Nutrient biosynthetic potential | 29,649 | 3.00 |
| ko00790 | Folate biosynthesis | Nutrient biosynthetic potential | 4,278 | 0.43 |
| ko00780 | Biotin metabolism | Nutrient biosynthetic potential | 2,814 | 0.29 |
| ko00362 | Benzoate degradation | Aromatic / stress | 3,498 | 0.35 |
| ko00480 | Glutathione metabolism | Aromatic / stress | 3,204 | 0.32 |
| ko00627 | Aminobenzoate degradation | Aromatic / stress | 2,087 | 0.21 |

## 4. Relegated to Supplementary Figure S3B (4, `inclusion_status = supplementary`)

| KEGG | pathway | reason relegated |
|---|---|---|
| ko00760 | Nicotinate and nicotinamide metabolism | broad metabolism; not de-novo niacin biosynthesis evidence |
| ko00230 | Purine metabolism | broad core nucleotide metabolism; not host provisioning |
| ko00240 | Pyrimidine metabolism | broad core nucleotide metabolism; not host provisioning |
| ko00623 | Toluene degradation | weakly connected to the detritivory story |

## 5. Cautions carried into the figure caption

- Counts are **annotation-based potential** (one gene may map to several pathways — non-exclusive),
  **not** expression, metabolic flux, or demonstrated host benefit.
- Aminobenzoate/benzoate degradation must **not** be equated with broad plant-phenolic transformation.
- Biotin/folate are reported as metabolism with biosynthesis modules detected (M00123, M00126), not
  confirmed complete de-novo vitamin biosynthesis.
- The global metabolic-overview maps (ko01100 metabolic pathways, ko01110, ko01120, ko01130) dominate
  by gene count but are umbrella maps; they are intentionally in the full table only, never the main
  figure, consistent with the rule above.

## 6. Naming caveat (no invented names)

The 15 curated pathways use their documented names verbatim from the Figure-3 audit table. For the
remaining pathways, no local KEGG pathway-name map exists on this offline system (only KO-number names
are present under `humann3_databases/utility_mapping/map_ko_name.txt.gz`). Those rows therefore retain
the KEGG pathway **ID** as the authoritative identifier and flag the name column accordingly rather
than inventing names. The IDs are standard KEGG pathway accessions and resolve directly at
`https://www.genome.jp/entry/<koXXXXX>`.
