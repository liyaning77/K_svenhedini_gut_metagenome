# Programmer-Claude deliverable report

**Project:** *Kronopolites svenhedini* gut metagenome (`kuanfulong1`), SOP v19.1.
**Scope:** prepare the missing reproducibility materials and final submission-ready figures for an
almost-finished manuscript. The analysis was **not** re-run, re-designed, or re-counted.
**All deliverables live in a new folder:** `~/kuanfulong1/manuscript_final_support/` — no existing
result folder was overwritten.
**Report date:** 2026-08-03.

## 0. Compliance with the four project rules

1. **No audited biological count was changed.** Every count in these deliverables is read from the
   frozen Step-8/Step-11/Step-14 artifacts and matched exactly against the frozen audit tables (e.g.
   contig disposition reconciles to 734,281; KEGG ko00500 = 10,782 matches the Fig-3 audit). No
   documented error was found, so nothing was altered.
2. **No existing folder was overwritten.** Figures were re-rendered into the *new*
   `manuscript_final_support/final_figures/`; the frozen source set
   `figures_v5_1_final_audit_caption_fix/` is untouched.
3. **No metadata was invented.** Non-recoverable fields are written literally as MISSING with the
   search locations (see §5).
4. **Everything is traceable.** Each deliverable ships a builder script and a notes file citing the
   source logs/scripts/commands.

## 1. Files generated

### Task 1 — DB manifest & contig-disposition provenance (`task1_db_manifest/`)
- `database_manifest.tsv` — 10 rows: targeted-DB container + 7 sub-libraries (fungi/protozoa/plant/
  arthropoda/host/human/phix), taxonomy dump, k2_standard. Columns: reference_component, data_source,
  accession_or_version, download_date_utc, build_command, precedence_role, evidence_source.
- `contig_disposition_log.tsv` — per-category counts + disposition + rule + classifier source, with
  reconciling totals and the per-contig winning-classifier split.
- `contig_screening_reproducibility_notes.md` — workflow summary, Path-B rationale, verbatim two-pass
  command sequence, precedence-rule logic, disposition table, DB fingerprints, missing-metadata list.
- `build_task1.py` — regenerates both TSVs from the live Step-8 artifacts.

### Task 2 — software versions & commands (`task2_software/`)
- `software_versions_and_commands.tsv` — 10 rows (Kraken2 ×3 roles, Bracken, Bracken read-length param,
  Kaiju, Kaiju DB, MetaBAT2, MaxBin2, SemiBin2). Columns include verified_from_binary,
  key_parameters, run_command_verbatim, source_log_or_script, notes.
- `software_versions_and_commands.md` — narrative with per-tool version source, commands, and the
  production-vs-exploratory scope note.
- `build_task2.py` — regenerates the TSV.

### Task 3 — CAZyme family-to-substrate mapping (`task3_cazy/`)
- `Online_Resource_CAZy_family_substrate_mapping.xlsx` / `.tsv` — 60 families × 14 columns: CAZy
  family, class, gene count, functional category, mapped substrate module, inclusion decision,
  high-confidence flag, reason, evidence source, ambiguity notes.
- `cazy_substrate_mapping_notes.md` — the operational "high-confidence" definition, sources, and
  substrate-ambiguity notes (e.g. GH18 chitin).
- `build_cazy_mapping.py` — regenerates both.

### Task 4 — KEGG pathway selection rule & full table (`task4_kegg/`)
- `Online_Resource_full_KEGG_pathway_statistics.xlsx` / `.tsv` — all 399 pathways × 10 columns.
- `KEGG_pathway_selection_rule.md` — the pre-defined, ecology-oriented descriptive grouping rule
  (explicitly not a post-hoc enrichment/cherry-pick), the 11 main-figure + 4 supplementary pathways,
  denominators, and cautions.
- `_kegg_pathway_counts_raw.tsv` — the raw ko-deduped counts underlying the table.
- `build_kegg_table.py` — regenerates the table.

### Task 5 — final submission-ready figures (`final_figures/`)
- `panels/` — 60 files (20 panels × PDF+SVG+PNG).
- `composites/` — 21 files (7 composite figures × PDF+SVG+PNG).
- `supplementary/` — 21 files (7 supplementary figures × PDF+SVG+PNG).
- Render scripts: `figure_build/render_final.py`, `figure_build/render_supp_final.py`,
  `figure_build/figlib_final.py`.

### Task 6 — this report
- `PROGRAMMER_CLAUDE_DELIVERABLE_REPORT.md`.

## 2. Source paths and commands run

**Primary source artifacts consulted (read-only):**
`manifest/step8_disposition_summary.tsv`, `manifest/step8_prod_classifier_provenance.tsv`,
`manifest/provenance_master.tsv`, `manifest/check6_*.tsv`, `manifest/step8_pathAB_diagnostic.txt`,
`scripts/run_autonomous_8_29.sh`, `scripts/apply_precedence.py`, `scripts/step8_disposition.py`,
`scripts/step_lib_9_29.sh`, `scripts/build_production_classifier.sh`, `scripts/build_kaiju_db.sh`,
`production/step8/{merged_calls.tsv,step8_disposition_summary.tsv}`,
`production/step14/eggnog.emapper.annotations`,
`figures_v5_1_final_audit_caption_fix/data/fig3_ecological_modules_audit.tsv`,
`figures_v5_1_final_audit_caption_fix/render_v5_1.py` (+ `render_supp_v5_1.py`, `figlib_v5_1.py`).

**Commands run to build deliverables (all via `/ifs1/User/liyaning/.conda/envs/bigscape/bin/python3`):**
```
python3 task1_db_manifest/build_task1.py
python3 task2_software/build_task2.py
python3 task3_cazy/build_cazy_mapping.py
python3 task4_kegg/build_kegg_table.py
cd figure_build && python3 render_final.py && python3 render_supp_final.py
```
**Tool versions verified by direct binary query (2026-08-03):** Kraken2 2.1.3, Bracken 2.9,
Kaiju 1.10.0, MetaBAT2 2.15 (Bioconda), MaxBin2 2.2.7, SemiBin2 1.5.1.

## 3. Checks performed

- **Disposition reconciliation:** RETAINED 627,970 + REMOVED/EXCLUDED 106,311 = 734,281 input contigs ✓.
- **Precedence-rule validation:** re-read Check-6 result (60 production contigs: targeted 26,
  k2_standard 19, unclassified 15; PASS) — not re-computed, just cited.
- **KEGG aggregation validation:** ko00500 = 10,782 and ko01230 = 29,649 match the frozen Fig-3 audit
  table exactly, confirming the ko-deduped aggregation reproduces the published counts.
- **CAZyme high-confidence rule:** applied the operational definition (evidence_strength=high AND
  catalytic AND plant/fungal-substrate category AND main-text-eligible); 19 of 60 families qualify.
- **Tool versions:** each queried from its own binary and cross-checked against the cited log/script.
- **Figure forbidden-label scan (Task 5):** see §4.
- **XLSX integrity:** both Online-Resource workbooks open cleanly (CAZy 61×14, KEGG 400×10 incl.
  header).

## 4. Forbidden-label check — PASS

Task 5 required that no review labels ("PNG review copy", "final-candidate", "DRAFT") and no numbered
main-figure titles ("Figure 1"–"Figure 7", "Fig. 1"–"Fig. 7") appear inside the artwork. A scan of
**every SVG (text runs joined across tspans) and every PDF (via `pdftotext`)** in `final_figures/`
returned **no forbidden labels**. Result: **PASS.**

Two in-artwork figure cross-references present in the source v5.1 set were reworded during rendering
so they do not reproduce a forbidden token:
- FigS2B legend "…excluded from main-text Fig 2B" → "…excluded from the main-text phylum panel".
- Figure-5 and Figure-6 composite captions that referenced "Figure 4A" / "Fig 4C" were reworded to
  describe the panel by content rather than number (done in `render_final.py`).
- Supplementary suptitles that named the main figure by number were reworded to descriptive phrases.

Supplementary labels of the form "Figure S2"/"Figure S3B" are **retained intentionally** — they are
supplementary identifiers, not the forbidden main-figure numbering, and the scan explicitly allows the
`S`-prefixed form. Composite main figures carry only descriptive titles + panel letters (A/B/C); the
"Figure N" strings that remain in the scripts are output *filename stems* only, never rendered text.

## 5. Missing / non-recoverable metadata (searched)

- **NCBI taxonomy dump release date** (for `/ifs1/Database/taxonomy`, used in the targeted-DB build and
  Step-8 lineage mapping): **MISSING.** Searched `manifest/step8_prod_classifier_provenance.tsv`,
  `manifest/provenance_master.FROZEN.tsv`, `scripts/build_production_classifier.sh`. The dump was
  copied into the build but its own version/date was never logged; described only as "offline NCBI
  dump".
- **Bracken version** — not in any project log (no `tool_bracken` line in `provenance_master.tsv`);
  recovered from the binary (`bracken -v` → v2.9).
- **Kaiju version** — not in any project log (the `tool_kaiju` entry stores only the GPL license
  string); recovered from the binary banner (v1.10.0).
- **SemiBin2 exact command-line flags** — **MISSING.** No `run_semibin2.sh` exists in the v19.2
  exploratory branch; the run appears to have been interactive. Mode (`single_easy_bin`), device (CPU),
  sample layout (single), and BAM input were recovered from `logs/semibin2.log`; the thread count was
  not recorded.
- **MaxBin2 top-level wrapper command** — the internal `MaxBin` binary call is logged verbatim in
  `mb.log`; the `run_MaxBin.pl` wrapper invocation is reconstructed (consistent with the logged
  internal call), not stored.
- **Per-assembly accession lists** for the 673 fungi / 129 protozoa / 202 plant genomes — not
  individually enumerated in the provenance log, but reproducible: the `assembly_summary.txt` files
  (with logged MD5s) are present under `ref/k2_targeted_src/`. Only the 3 arthropod GCF accessions are
  individually named in the log.
- **KEGG pathway names for uncurated pathways** — no local KEGG pathway-name map exists on this
  offline system (only KO-number names under `humann3_databases/utility_mapping/map_ko_name.txt.gz`).
  Uncurated rows therefore retain the KEGG pathway **ID** as the authoritative identifier rather than
  inventing names; the 15 curated pathways use the verbatim names from the Fig-3 audit table.

## 6. Does the manuscript text need updating?

**No count or result requires a text change.** Recommended (non-count) wording/consistency actions:

1. **Software-methods completeness.** Add the binary-only versions the Methods cannot cite from the
   logs: **Bracken v2.9** and **Kaiju v1.10.0** (both verified from the binaries; see Task 2). Also
   state MetaBAT2 v2.15 as the sole production binner and Kraken2 as v2.1.3.
2. **Production-vs-exploratory scope.** Ensure the Methods/Results clearly mark **MaxBin2 (2.2.7) and
   SemiBin2 (1.5.1) as post-hoc exploratory** binners not contributing to the frozen 86-bin / 3-MAG
   count, to avoid implying they are production tools.
3. **KEGG-figure framing.** Adopt the Task-4 language: Figure 3 is a **pre-defined, ecology-oriented
   descriptive grouping**, not an enrichment test — no fold-change/significance is computed. Keep the
   caution that counts are annotation-based potential, not expression.
4. **Bracken read length.** If the Methods state a fixed read length, note it was **measured (150 bp)**
   at runtime, not assumed.
5. **Missing taxonomy-dump date.** If the Methods must cite the NCBI taxonomy version, flag it as not
   recorded (see §5) — do not back-fill a date.

All figure files are submission-ready (PDF/SVG/PNG) with clean, descriptive in-artwork titles;
manuscript captions supply the figure numbering.
