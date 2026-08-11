#!/usr/bin/env python3
"""Build the Online Resource index (tsv/xlsx/md), the old->new mapping table, and the caption
text block. Manuscript section of first citation is INFERRED from workflow position (no manuscript
document is present on disk) and flagged as such."""
import csv, openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

OUT = "/ifs1/User/liyaning/kuanfulong1/manuscript_final_support/online_resources_final"

# OR#, final_title, old_label, type, section_first_cited(INFERRED), source_path, final_file_name, notes
OR = [
 (1, "Database manifest and contig-disposition provenance for contig-level screening",
  "(new; none)", "provenance",
  "Methods - Contig-level taxonomic screening (inferred)",
  "manuscript_final_support/task1_db_manifest/",
  "Online_Resource_01_database_manifest_and_contig_disposition.xlsx",
  "3 sheets: database_manifest, contig_disposition, reproducibility_notes. Two-pass Path-B classifier; disposition reconciles to 734,281 contigs."),
 (2, "Software versions, source logs and key command-line parameters",
  "(new; none)", "provenance",
  "Methods - Bioinformatic analysis (inferred)",
  "manuscript_final_support/task2_software/",
  "Online_Resource_02_software_versions_and_commands.xlsx",
  "3 sheets: sequencing_QC_report (vendor QC for sample Dms01), software_versions, notes. Versions verified from binaries (Kraken2 2.1.3, Bracken 2.9, Kaiju 1.10.0, MetaBAT2 2.15, MaxBin2 2.2.7, SemiBin2 1.5.1, dbCAN3 3.0.6, antiSMASH 8.0.4, GECCO 0.10.3, eggNOG-mapper 2.0.1/DIAMOND 2.1.9.163). Full commands, DB/model versions and non-default parameters for antiSMASH (3 medium+ MAGs), GECCO (contigs >=1 kb), eggNOG-mapper, and the dbCAN3 CGC-Finder row (--cgc_dis=2, --cgc_sig_genes=tp, 2-kb internal/edge criterion). Also documents the Kaiju ORF->contig aggregation rules (total-ORF-length denominator; >50% length-weighted majority; genus/species unanimity; no cross-rank fallback) and the eCAMI union-prefilter validation (100% concordance scoped to the >=2-of-3 consensus catalogue; 15-contig/9-CGC pilot). MaxBin2/SemiBin2 exploratory-only."),
 (3, "Complementary read-pair- and ORF-based taxonomic classification coverage",
  "Supplementary Figure S2", "figure",
  "Results - Taxonomic composition (inferred)",
  "manuscript_final_support/final_figures/supplementary/FigS2_classifier_complementary.*",
  "Online_Resource_03_taxonomic_classification_coverage.{pdf,svg,png}",
  "Kraken2 (read pairs) and Kaiju (ORFs) shown on separate axes/denominators, not a shared quantitative axis."),
 (4, "All-domain read-based phylum composition",
  "Supplementary Figure S2B", "figure",
  "Results - Taxonomic composition (inferred)",
  "manuscript_final_support/final_figures/supplementary/FigS2B_phylum_all_domain.*",
  "Online_Resource_04_all_domain_phylum_composition.{pdf,svg,png}",
  "All-domain Bracken phylum composition incl. viral/eukaryotic, original denominator."),
 (5, "Global annotation overview and annotation-scheme coverage",
  "Supplementary Figure S3", "figure",
  "Results - Functional annotation (inferred)",
  "manuscript_final_support/final_figures/supplementary/FigS3_annotation_overview.*",
  "Online_Resource_05_annotation_overview_and_coverage.{pdf,svg,png}",
  "COG categories + annotation-scheme coverage (eggNOG-mapper 2.0.1); denom 773,034 annotated genes."),
 (6, "Broad global-metabolism pathways not shown in the main figure",
  "Supplementary Figure S3B", "figure",
  "Results - Functional / ecological potential (inferred)",
  "manuscript_final_support/final_figures/supplementary/FigS3B_global_metabolism_excluded.*",
  "Online_Resource_06_global_metabolism_not_shown.{pdf,svg,png}",
  "Broad/global pathways relegated from the main ecological-function figure (denom 988,084 genes)."),
 (7, "Complete KEGG pathway statistics and pathway-selection rule",
  "(new; none)", "table",
  "Results - Functional / ecological potential (inferred)",
  "manuscript_final_support/task4_kegg/",
  "Online_Resource_07_full_KEGG_pathway_statistics.xlsx",
  "All 399 KEGG pathways with gene counts and two denominators; selection rule documented (pre-defined descriptive grouping, not enrichment)."),
 (8, "CAZy family-to-substrate mapping",
  "(new; none)", "table",
  "Results - Carbohydrate-active enzymes (inferred)",
  "manuscript_final_support/task3_cazy/",
  "Online_Resource_08_CAZy_family_substrate_mapping.xlsx",
  "60 families x 14 columns: class, substrate module, inclusion decision, operational high-confidence rule, evidence, ambiguity notes."),
 (9, "Complete top-30 CAZy family ranking",
  "Supplementary Figure S4", "figure",
  "Results - Carbohydrate-active enzymes (inferred)",
  "manuscript_final_support/final_figures/supplementary/FigS4_families_full.*",
  "Online_Resource_09_full_CAZy_family_ranking.{pdf,svg,png}",
  "Top-30 CAZy families incl. GH0/GT0 (unclassified-within-class)."),
 (10, "All-domain read-based abundance of the phyla shown in the taxon-labelled CAZyme panel",
  "Supplementary Figure S5B", "figure",
  "Results - Taxon-resolved CAZymes (inferred)",
  "manuscript_final_support/final_figures/supplementary/FigS5B_abundance_all_domain.*",
  "Online_Resource_10_all_domain_abundance_taxon_cazyme.{pdf,svg,png}",
  "All-domain Bracken abundance for the phyla in the taxon-labelled CAZyme panel."),
 (11, "Quality-gate metrics for the two bins from the exploratory multi-binner pass",
  "Supplementary Figure S9", "figure",
  "Results / Methods - MAG recovery (inferred)",
  "manuscript_final_support/final_figures/supplementary/FigS9_posthoc_audit.*",
  "Online_Resource_11_exploratory_bin_quality_gates.{pdf,svg,png}",
  "Internal quality-gate metrics for the 2 accepted post hoc (exploratory) MAGs plus skani v0.3.2 dereplication provenance (command; the ANI>=99% + mutual-AF>=25% redundancy rule; mb.002 and SemiBin_23 both non-redundant carry-forward with no qualifying edge). Separate from the frozen 86-bin/3-MAG production set."),
 (12, "Biosynthetic gene cluster candidate screening",
  "Supplementary Table S10 (a.k.a. S1)", "table",
  "Results - Secondary metabolism / BGCs (inferred)",
  "production/step25/bgc_merged_calls.tsv",
  "Online_Resource_12_BGC_candidate_screening.xlsx",
  "82 candidate regions (GECCO+antiSMASH). CAVEAT: GECCO emits hard-coded 'intact' status; 'intact' = candidate region, not a validated complete cluster (flagged on README sheet)."),
 (13, "Antimicrobial resistance marker catalogue",
  "Supplementary Table S11 (a.k.a. S2)", "table",
  "Results - Antimicrobial resistance (inferred)",
  "production/step14/amrfinder_hits.tsv",
  "Online_Resource_13_AMR_marker_catalogue.xlsx",
  "100 AMR protein-hit rows (100 unique proteins, 30 unique gene symbols); 100 AMR, 0 stress-response, 0 virulence, 0 other; 28 partial and 0 exact protein matches. AMRFinderPlus v4.2.7, DB 2026-03-24.1, protein-only search. Sheets: AMR_summary, AMR_markers (full hit-level table), README_provenance."),
]
HDR = ["online_resource_number", "final_title", "old_label", "material_type",
       "manuscript_section_first_cited", "source_file_path", "final_file_name", "notes"]

# ---- index.tsv ----
with open(f"{OUT}/online_resource_index.tsv", "w", newline="") as o:
    w = csv.writer(o, delimiter="\t"); w.writerow(HDR)
    for r in OR: w.writerow([f"Online Resource {r[0]}"] + list(r[1:]))

# ---- index.xlsx ----
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Online_Resource_index"
ws.append(HDR)
for r in OR: ws.append([f"Online Resource {r[0]}"] + list(r[1:]))
for c in range(1, len(HDR) + 1):
    cell = ws.cell(1, c); cell.fill = PatternFill("solid", fgColor="0072B2")
    cell.font = Font(bold=True, color="FFFFFF"); cell.alignment = Alignment(wrap_text=True, vertical="center")
ws.freeze_panes = "A2"
widths = [20, 52, 30, 12, 40, 46, 52, 60]
for i, wd in enumerate(widths, 1): ws.column_dimensions[chr(64 + i)].width = wd
for row in ws.iter_rows(min_row=2):
    for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
wb.save(f"{OUT}/online_resource_index.xlsx")

# ---- index.md ----
with open(f"{OUT}/online_resource_index.md", "w") as o:
    o.write("# Online Resource index\n\n")
    o.write("*Kronopolites svenhedini* gut metagenome (`kuanfulong1`), SOP v19.1. "
            "Online Resources numbered in workflow order. Manuscript sections of first citation are "
            "**inferred** from workflow position (no manuscript document is present in the project tree).\n\n")
    o.write("| OR | Final title | Old label | Type | Section (inferred) | Final file |\n")
    o.write("|---|---|---|---|---|---|\n")
    for r in OR:
        o.write(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | `{r[6]}` |\n")

# ---- old_to_new mapping ----
MAP = [("Supplementary Figure S2", "Online Resource 3"),
       ("Supplementary Figure S2B", "Online Resource 4"),
       ("Supplementary Figure S3", "Online Resource 5"),
       ("Supplementary Figure S3B", "Online Resource 6"),
       ("Supplementary Figure S4", "Online Resource 9"),
       ("Supplementary Figure S5B", "Online Resource 10"),
       ("Supplementary Figure S9", "Online Resource 11"),
       ("Supplementary Table S10", "Online Resource 12"),
       ("Supplementary Table S1", "Online Resource 12"),
       ("Supplementary Table S11", "Online Resource 13"),
       ("Supplementary Table S2", "Online Resource 13")]
with open(f"{OUT}/old_to_new_online_resource_mapping.tsv", "w", newline="") as o:
    w = csv.writer(o, delimiter="\t"); w.writerow(["old_label", "new_label"])
    w.writerows(MAP)

# ---- captions .txt ----
CAPS = {r[0]: (r[1], r[2], r[7]) for r in OR}
with open(f"{OUT}/online_resource_captions_for_manuscript.txt", "w") as o:
    o.write("ONLINE RESOURCE CAPTIONS\n")
    o.write("Kronopolites svenhedini gut metagenome (kuanfulong1), SOP v19.1\n")
    o.write("=" * 72 + "\n\n")
    for n in range(1, 14):
        title, old, note = CAPS[n]
        line = f"Online Resource {n}. {title}."
        o.write(line + "\n")
        o.write("    " + note + "\n")
        o.write("\n")
    o.write("=" * 72 + "\n")
    o.write("Note: old Supplementary Figure/Table S-numbers are intentionally NOT used in these\n")
    o.write("captions. See old_to_new_online_resource_mapping.tsv for the cross-reference.\n")
print("wrote index (tsv/xlsx/md), mapping tsv, captions txt")
print("OR count:", len(OR))
