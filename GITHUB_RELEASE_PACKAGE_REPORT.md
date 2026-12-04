# GitHub release package — readiness report

> Historical report. For the December 2026 revision, see the [current index or captions](online_resources/online_resource_index.md).

**Package:** `K_svenhedini_gut_metagenome/`
**Study:** *Kronopolites svenhedini* gut-content metagenome (one pooled library, ten non-fasted adults)
**BioProject:** PRJNA1473557 · **BioSample:** SAMN60564656 · **SRA run:** PENDING
**Built:** 2026-08-06 · **Approx. repository size:** **12 MB**, 296 files, largest file 472 KB (no file > 1 MB)

This report documents what was copied, what was excluded, the sensitive-information scan, and the
remaining pending items. **No git repository was initialised and nothing was pushed** (per instruction 11).

---

## 1. Compliance with critical rules

| Rule | Status |
|------|--------|
| No raw/clean FASTQ, BAM/SAM, large DBs, or env dirs copied | ✅ verified — none present (see §5) |
| No passwords/keys/tokens/cookies/private keys/sk-* keys | ✅ verified — scan clean (see §4) |
| Audited biological counts unchanged | ✅ all tables copied verbatim; nothing recomputed |
| No existing project folder overwritten | ✅ built only under new `github_release_package/` |
| Existing manuscript/figure files preserved | ✅ sources read-only; only copies made |
| Missing files reported as MISSING with search notes | ✅ see §9 and `docs/reproducibility_notes.md` |

---

## 2. Files copied (by section)

| Destination | Count | Source(s) |
|-------------|-------|-----------|
| `scripts/pipeline/` | 21 | `scripts/` (step 0–29 production scripts, step library, builders, utilities) |
| `scripts/figures/` | 10 | `manuscript_final_support/figure_build/` + `figures_v5_1_final_audit_caption_fix/scripts/` + `scripts/make_figures.py` |
| `scripts/online_resources/` | 7 | `manuscript_final_support/task{1,2,3,4}_*` + `online_resources_final/_build_*.py` |
| `scripts/audit/` | 19 | `scripts/` check6/7 + `step1d`, `figure_audit/b*.py`, `audit_v19.1/` integrity scripts |
| `config/` | 6 | software version table (tsv+md), database manifest, KEGG/CAZy rule notes, check7 verification |
| `provenance/` | 9 | `manifest/provenance_master.tsv`, disposition log, versions, OR index+mapping, sanitised command-log note |
| `data/figure_source_data/` | 37 | `figures_v5_1_final_audit_caption_fix/data/` + `figure_audit/` plot/reconciliation TSVs |
| `data/online_resource_tables/` | 9 | OR1/2/7/8/12/13 xlsx + KEGG/CAZy tsv sources |
| `data/small_summary_tables/` | 6 | `manifest/` frozen metrics + BGC + AMR headline tables |
| `figures/main_figures/` | 81 | `final_figures/composites/` (7×3) + `panels/` (60) |
| `figures/online_resource_figures/` | 42 | OR figures 3,4,5,6,9,10,11 + supplementary source panels |
| `online_resources/` | 33 | Online Resources 1–13 (all formats) + index + captions + mapping |
| `docs/` | 11 | captions, reviewer-defense notes, audit reports, method notes + 3 new policy docs |

Plus repository root: `README.md`, `LICENSE`, `CITATION.cff`, `.zenodo.json`, `.gitignore`.

---

## 3. Online Resources & main figures present

**All 13 Online Resources present (1–13):**

| OR | Content | OR | Content |
|----|---------|----|---------|
| 1 | Database manifest + contig disposition (xlsx) | 8 | CAZy family→substrate mapping (xlsx) |
| 2 | Software versions + commands (xlsx) | 9 | Full top-30 CAZy family ranking (fig) |
| 3 | Complementary taxonomic classification coverage (fig) | 10 | All-domain abundance, taxon CAZyme (fig) |
| 4 | All-domain phylum composition (fig) | 11 | Exploratory bin quality gates (fig) |
| 5 | Annotation overview + coverage (fig) | 12 | BGC candidate screening (xlsx) |
| 6 | Global-metabolism pathways not shown (fig) | 13 | AMR marker catalogue (xlsx) |
| 7 | Full KEGG pathway statistics (xlsx) | | |

**All 7 main figures present** (composite PDF+SVG+PNG, plus 60 individual panels):
Figure 1 study overview · Figure 2 taxonomy · Figure 3 ecological function · Figure 4 CAZyme ·
Figure 5 taxon-CAZyme · Figure 6 CGC · Figure 7 MAGs.

Old Supplementary S-number → Online Resource cross-reference is preserved in
`provenance/old_to_new_online_resource_mapping.tsv`.

---

## 4. Sensitive-information scan

Scanned the assembled package for: `sk-`, `API_KEY`, `AUTH_TOKEN`, `TOKEN`, `PASSWORD`, `SECRET`,
`passwd`, `cookie`, `.ssh`, `private_key`, `id_rsa`, `ANTHROPIC`, `OPENAI`, `teamorouter`.

**Result: NO real secrets found.** Every hit was inspected and is benign:

| Hit | File | Why benign |
|-----|------|-----------|
| `sk-` ×3 | deliverable report, software md, sanitised-log note | substring of "Ta**sk-**1/Ta**sk-**4" and the literal scan-term list |
| `API_KEY`,`AUTH_TOKEN`,`TOKEN`,`PASSWORD`,`SECRET`,`passwd`,`cookie`,`private_key`,`ANTHROPIC`,`OPENAI`,`teamorouter` | `provenance/command_log_sanitised.md` | the documented list of terms that were scanned for (no values) |
| `.ssh`,`id_rsa` | `.gitignore` | the ignore patterns themselves |
| `.ssh` | `figures/main_figures/Figure4_cazyme.png` | random byte substring inside a binary PNG, not text |

The upstream source scan additionally flagged a protein sequence containing `KMSECRETI...` in a
backup directory that was **not copied** into this package.

No API keys, OAuth tokens, cookies, private SSH keys, or `sk-*` credentials are present.
Absolute server paths and public database download URLs are retained deliberately (they are
provenance, not secrets) — see `docs/reproducibility_notes.md`.

---

## 5. Large-file check

| Check | Result |
|-------|--------|
| Total package size | **12 MB** |
| Total files | 296 |
| Largest file | 472 KB (`data/figure_source_data/cazyme_gene_family_assignment_audit.tsv`) |
| Files > 1 MB | **none** |
| FASTQ / FQ present | none |
| BAM / SAM / CRAM present | none |
| DB indexes (`.k2d`,`.dmnd`,`.bt2`,`.fmi`) present | none |
| Archives (`.tar`,`.zip`,`.7z`) present | none |
| Conda/mamba env dirs present | none |

Excluded large items and their deposition targets are documented in
`docs/large_files_not_included.md` (raw/clean FASTQ → NCBI SRA; assemblies/gene catalogues/full
annotations → regenerate or deposit at Zenodo/Figshare/OSF; third-party DBs → not redistributed).

---

## 6. Reproducibility sufficiency

| Question | Answer |
|----------|--------|
| Are scripts sufficient to reproduce the pipeline? | Yes, with local path adaptation (`docs/reproducibility_notes.md`) and databases from `config/database_manifest.tsv`. |
| Are scripts + source data sufficient to reproduce Figures 1–7? | **Yes** — `scripts/figures/render_final.py` reads the frozen TSVs shipped in `data/figure_source_data/`, `provenance/` and `config/`. |
| Are OR figures (3,4,5,6,9,10,11) reproducible? | Yes — `render_supp_final.py` + the same source data. |
| Are OR tables (1,2,7,8,12,13) reproducible? | Yes — the `build_*.py` / `_build_*.py` builders + shipped source TSVs/xlsx. |
| Environment captured? | Yes — `docs/environment_summary.md` (generated; no upstream YAML existed) + `config/software_versions_and_commands.tsv`. |

Note: full re-execution of the *upstream* pipeline additionally requires the raw reads (SRA) and
the third-party databases, which are not shipped (see §5). Figure/table regeneration from the
shipped curated source data requires only Python + matplotlib/numpy/openpyxl.

---

## 7. Repository metadata files

`README.md` (manuscript-ready), `LICENSE` (MIT for code; CC-BY-4.0 noted for data/figures),
`CITATION.cff`, `.zenodo.json`, `.gitignore` (excludes FASTQ/BAM/DB/archive/secret types; keeps
curated TSV/CSV/XLSX) — all present at the repository root.

---

## 8. Missing files

No **required** file was missing. Items reported upstream as non-recoverable metadata (NCBI
taxonomy dump date, SemiBin2 exact flags, MaxBin2 wrapper invocation, per-assembly accession
lists) are carried forward as `MISSING` with search locations in
`docs/reproducibility_notes.md` §"Known non-recoverable metadata". `manifest/arg_report.tsv`
referenced in one legacy figure-source mapping does not exist; the AMR data is instead shipped as
`data/small_summary_tables/amrfinder_hits.tsv` and Online Resource 13.

---

## 9. Remaining pending items (author action before public release)

1. **SRA run accession (SRR…)** — currently PENDING; add to README, CITATION.cff, .zenodo.json
   once NCBI releases the reads.
2. **Zenodo repository DOI** — reserve on Zenodo and insert into README §6, CITATION.cff,
   `.zenodo.json`.
3. **Corresponding-author metadata** — name, affiliation, email in README §7, CITATION.cff,
   `.zenodo.json` (all marked PENDING).
4. **Collection permit + voucher/specimen accession** — beetle collection-permit number and
   museum voucher are not yet in the package; add to README and manuscript methods.
5. **Manuscript title** — README uses a working title; replace with the final title.
6. Optional: deposit large derived products (assembly, gene catalogue, MAG FASTAs, full
   annotation tables) at Zenodo/Figshare/OSF and link the DOI.

---

## 10. Git status

**Not initialised. Not pushed.** The folder is ready for inspection. After review, initialise
with e.g. `git init && git add . && git commit` — the `.gitignore` will keep large/binary/secret
file types out.
