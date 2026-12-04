# Online Resource finalization report

> Historical report. For the December 2026 revision, see the [current index or captions](../online_resources/online_resource_index.md).

**Project:** *Kronopolites svenhedini* gut metagenome (`kuanfulong1`), SOP v19.1.
**Output folder (new):** `~/kuanfulong1/manuscript_final_support/online_resources_final/`
**Date:** 2026-08-03.

All 13 supplementary materials are now numbered as consecutive **Online Resources in workflow
order**, renamed with the `Online_Resource_XX` prefix. No audited biological count was changed, and no
existing folder was overwritten (all outputs are in the new `online_resources_final/`).

## 1. Files generated

**Index (3 formats):**
- `online_resource_index.tsv`, `online_resource_index.xlsx`, `online_resource_index.md`
  — columns: OR number, final title, old label, material type, manuscript section first cited
  (inferred), source file path, final file name, notes.

**Cross-reference / captions:**
- `old_to_new_online_resource_mapping.tsv` — old S-label → new Online Resource.
- `online_resource_captions_for_manuscript.txt` and `.docx` — manuscript-ready caption block
  (no S-numbers in caption bodies).

**The 13 Online Resources:**

| OR | Final file | Built from |
|---|---|---|
| 1 | `Online_Resource_01_database_manifest_and_contig_disposition.xlsx` (3 sheets) | `task1_db_manifest/` (manifest + disposition + notes) |
| 2 | `Online_Resource_02_software_versions_and_commands.xlsx` (2 sheets) | `task2_software/` |
| 3 | `Online_Resource_03_taxonomic_classification_coverage.{pdf,svg,png}` | `final_figures/supplementary/FigS2_classifier_complementary` |
| 4 | `Online_Resource_04_all_domain_phylum_composition.{pdf,svg,png}` | `FigS2B_phylum_all_domain` |
| 5 | `Online_Resource_05_annotation_overview_and_coverage.{pdf,svg,png}` | `FigS3_annotation_overview` |
| 6 | `Online_Resource_06_global_metabolism_not_shown.{pdf,svg,png}` | `FigS3B_global_metabolism_excluded` |
| 7 | `Online_Resource_07_full_KEGG_pathway_statistics.xlsx` | `task4_kegg/` |
| 8 | `Online_Resource_08_CAZy_family_substrate_mapping.xlsx` | `task3_cazy/` |
| 9 | `Online_Resource_09_full_CAZy_family_ranking.{pdf,svg,png}` | `FigS4_families_full` |
| 10 | `Online_Resource_10_all_domain_abundance_taxon_cazyme.{pdf,svg,png}` | `FigS5B_abundance_all_domain` |
| 11 | `Online_Resource_11_exploratory_bin_quality_gates.{pdf,svg,png}` | `FigS9_posthoc_audit` |
| 12 | `Online_Resource_12_BGC_candidate_screening.xlsx` (data + README) | `production/step25/bgc_merged_calls.tsv` |
| 13 | `Online_Resource_13_AMR_marker_catalogue.xlsx` (data + README) | `production/step14/amrfinder_hits.tsv` |

**Builder scripts (in this folder):** `_build_or1_or2.py`, `_build_or12_or13.py`, `_build_index.py`.

## 2. Source files used

- `task1_db_manifest/{database_manifest.tsv, contig_disposition_log.tsv, contig_screening_reproducibility_notes.md}`
- `task2_software/{software_versions_and_commands.tsv, .md}` — **updated 2026-08-04 to include dbCAN3 CGC-Finder row** (command, version 3.0.6, inputs, `--cgc_dis=2` null-gene rule, `--cgc_sig_genes=tp` signature set, 2-kb internal/edge criterion). CGC-Finder provenance drawn from: `scripts/step_lib_9_29.sh` (step_13, L124-125), `logs/dbcan_step13.log`, `manifest/provenance_master.tsv` (STEP13), `manifest/step12_dbcan_db_fingerprint.tsv`, installed dbCAN3 3.0.6 package source (`dbcan_cli/run_dbcan.py`, `dbcan/utils/CGCFinder.py`), and `figures_v5_1_final_audit_caption_fix/data/cgc_internal_candidate_table.tsv` (491 rows, 2-kb containment rule verified).
- `task3_cazy/Online_Resource_CAZy_family_substrate_mapping.xlsx`
- `task4_kegg/Online_Resource_full_KEGG_pathway_statistics.xlsx`
- `final_figures/supplementary/*.{pdf,svg,png}` (7 figures, re-rendered with S-numbers stripped from artwork)
- `production/step25/bgc_merged_calls.tsv` (82 candidate BGC regions; frozen)
- `production/step14/amrfinder_hits.tsv` (100 AMR hits; frozen) + `logs/amrfinder_step14.log`

## 3. Old-to-new numbering

| Old label | New |
|---|---|
| Supplementary Figure S2 | Online Resource 3 |
| Supplementary Figure S2B | Online Resource 4 |
| Supplementary Figure S3 | Online Resource 5 |
| Supplementary Figure S3B | Online Resource 6 |
| Supplementary Figure S4 | Online Resource 9 |
| Supplementary Figure S5B | Online Resource 10 |
| Supplementary Figure S9 | Online Resource 11 |
| Supplementary Table S10 (a.k.a. S1) | Online Resource 12 |
| Supplementary Table S11 (a.k.a. S2) | Online Resource 13 |

Online Resources 1, 2, 7 and 8 are new reproducibility materials with no prior S-label.

## 4. Missing / non-recoverable items

- **No manuscript document is present** in the project tree (searched `~/kuanfulong1` for `*.docx`,
  `*manuscript*`, `*main_text*`, `*paper*`). Therefore the **"manuscript section first cited"** column
  is **INFERRED** from workflow position and flagged as such in the index; it should be confirmed
  against the actual manuscript before submission.
- **OR12/OR13 old table numbers ambiguous:** the request listed each with two possible legacy labels
  (S10/S1 for BGC, S11/S2 for AMR). Both variants are carried in `old_to_new_online_resource_mapping.tsv`
  so either legacy citation resolves correctly.
- No source file was missing; every Online Resource was built from an existing frozen artifact.

## 5. Consistency checks

- **Caption text (OR1–OR13):** scanned — **zero** "Supplementary Figure/Table S-number" references in
  any caption body. (A single footer note *mentions* that S-numbers are intentionally omitted; it
  contains no actual cross-reference.) **PASS.**
- **Figure-resource artwork (all OR `.svg`):** scanned joined text runs — **no** "Supplementary",
  "Online Resource", S-number, or "Figure N" strings baked into the artwork. Supplementary figure
  suptitles were re-rendered to descriptive-only titles; numbering is carried by the captions. **PASS.**
- **Filenames:** all 13 use the `Online_Resource_XX_` prefix in workflow order; XLSX files open cleanly
  (verified with openpyxl). **PASS.**
- **Counts unchanged:** OR12 = 82 BGC rows and OR13 = 100 AMR rows match the source tables verbatim;
  no biological count was modified.

## 6. Caveat carried into OR12 (BGC)

The BGC `status` column is retained verbatim but flagged on the README sheet: all 63 "intact" regions
come from GECCO, which hard-codes an "intact" status for every region it emits. "Intact" therefore
means "GECCO candidate region", not a validated complete cluster; only the 19 antiSMASH-derived rows
carry a meaningful truncation flag. This is documented so the table is not over-interpreted.

**Result: all filenames, captions, and artwork use Online Resource numbering consistently; no old
Supplementary S-numbers remain in any final caption or figure.**
