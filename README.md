# *Kronopolites svenhedini* gut metagenome — reproducibility repository

**Manuscript:** A shotgun metagenomic gene catalogue of *Kronopolites svenhedini* gut contents from a single pooled library.

This repository holds the code, curated provenance tables, small figure source-data tables,
final figures and Online Resources needed to reproduce and audit the bioinformatic analysis
reported in the manuscript. It deliberately does **not** contain raw sequencing reads, large
intermediate files, or third-party reference databases (see
[`docs/large_files_not_included.md`](docs/large_files_not_included.md)).

---

## 1. Study at a glance

| Item | Value |
|------|-------|
| Study organism | *Kronopolites svenhedini* (millipede) |
| Sample material | Gut-content metagenome |
| Sample design | **One pooled gut-content library** from **ten non-fasted adults** |
| Sequencing | Illumina paired-end shotgun metagenomics (150 bp) |
| BioProject | **PRJNA1473557** |
| BioSample | **SAMN60564656** |
| SRA run accession | **SRR38947159** |
| Pipeline SOP | v19.1 (production), with a v19.2 post-hoc exploratory MAG-refinement branch |

Headline frozen metrics (from `data/small_summary_tables/final_metrics.tsv`):

- 64,617,942 vendor clean read pairs → 60,518,373 read pairs after full host depletion
- 1,566,817 raw contigs; 734,281 contigs ≥ 500 bp before screening; 627,970 screened canonical contigs
- 1,009,133 ORFs (≥ 100 nt) → 988,084 non-redundant genes
- 15,593 canonical CAZyme genes; 1,371 carbohydrate-gene clusters (CGCs)
- 86 production bins → 3 medium-or-better production MAGs (+ 2 post-hoc exploratory MAGs)

> Biological counts in this repository are taken verbatim from the frozen audit artifacts and
> were **not** recomputed or altered while building this package.

---

## 2. Workflow summary

The production pipeline (SOP v19.1) proceeds in numbered steps:

1. **Step 0** — reference acquisition (host, human, PhiX, targeted eukaryote/plant libraries).
2. **Steps 2–3** — data intake and strict human/PhiX decontamination.
3. **Step 4** — Kraken2 read-level contamination QC scan (reporting only).
4. **Step 5** — full host depletion → 60,518,373 clean read pairs.
5. **Steps 6–7** — MEGAHIT production assembly and QUAST/seqkit assembly QC; the ≥ 500 bp input to screening contains 734,281 contigs.
6. **Step 8** — two-pass ("Path B") contig-level taxonomic screening: pass 1 against a
   targeted database, pass 2 against `k2_standard`, merged by a documented precedence rule
   (`scripts/pipeline/apply_precedence.py`). The screened canonical set contains 627,970 contigs, including 1,581 virus-classified contigs.
7. **Steps 10–14** — gene prediction, CD-HIT non-redundant gene set (988,084 genes),
   dbCAN3 CAZyme/CGC calling, eggNOG-mapper functional annotation, AMRFinderPlus.
8. **Steps 15–21** — coverage, MetaBAT2 production binning (86 bins), CheckM2/GTDB-Tk,
   Bracken read-level taxonomy, Kaiju ORF-level taxonomy.
9. **Steps 22–29** — BGC screening (GECCO + antiSMASH), reconciliation, freeze and summary.

A **v19.2 post-hoc exploratory branch** re-ran multi-binner refinement (MaxBin2, SemiBin2)
purely for exploration; it does **not** contribute to the frozen 86-bin / 3-MAG production
count. This distinction is preserved throughout the provenance tables and Online Resources.

Recorded software versions and command lines are summarized in
`config/software_versions_and_commands.tsv`. [Online Resource 2](online_resources/Online_Resource_02_software_versions_and_commands.xlsx) documents the revised evidence and remaining gaps.

---

## 3. Directory structure

```
K_svenhedini_gut_metagenome/
├── README.md                      # this file
├── LICENSE                        # MIT (code) — see notes on data licensing below
├── CITATION.cff                   # how to cite this repository
├── .gitignore                     # excludes large/binary/secret file types
├── .zenodo.json                   # Zenodo deposition metadata
├── docs/                          # captions, methods, and audit reports
│   ├── submission_figure_captions.md
│   ├── reproducibility_notes.md   # paths needing local adaptation
│   ├── large_files_not_included.md
│   ├── environment_summary.md     # software stack (no conda YAML existed upstream)
│   └── *_REPORT.md / *_notes.md
├── scripts/
│   ├── pipeline/                  # Step 0–29 production pipeline + step library
│   ├── figures/                   # final figure renderers + frozen v5.1 source
│   ├── online_resources/          # Online Resource / table builders
│   └── audit/                     # mechanical-check & reconciliation scripts
├── config/                        # software versions, command params, DB manifest
├── provenance/                    # provenance_master, disposition log, OR index/mapping
├── data/
│   ├── figure_source_data/        # frozen TSVs used in figures and figure audits
│   ├── online_resource_tables/    # historical table inputs and working copies
│   └── small_summary_tables/      # frozen headline metrics
├── figures/
│   ├── main_figures/              # revised Figures 1–7 and historical panels
│   ├── supplementary_figures/     # revised Supplementary Figures S1–S3
│   └── online_resource_figures/   # historical exports and source panels
└── online_resources/              # canonical Online Resources 1–13 + index + captions
```

---

## 4. How to reproduce the main steps

The pipeline was developed on an HPC system and several scripts contain hard-coded absolute
paths (e.g. `/ifs1/Database/...`, `/share/Software/...`). These are preserved as an accurate
record of what was run. To re-run on another system, adapt the paths as described in
[`docs/reproducibility_notes.md`](docs/reproducibility_notes.md). The scientific logic
(parameters, thresholds, precedence rules) is unchanged.

1. Install the software stack listed in [`docs/environment_summary.md`](docs/environment_summary.md)
   (no conda environment YAML existed upstream; the file lists exact versions).
2. Acquire the reference/databases described in `config/database_manifest.tsv` (not shipped —
   see `docs/large_files_not_included.md`).
3. Run the production steps in order:
   ```bash
   bash scripts/pipeline/step0_references.sh
   bash scripts/pipeline/run_prod_steps2_7.sh
   bash scripts/pipeline/run_autonomous_8_29.sh     # uses scripts/pipeline/step_lib_9_29.sh
   ```
4. Verify with the mechanical checks in `scripts/audit/` (e.g. `step1d_mechanical_checks.sh`,
   the `figure_audit/b*.py` reconciliation scripts).

## 5. Revised figures and Online Resources

The December 2026 revision contains [13 Online Resources](online_resources/online_resource_index.md),
including six companion files, and [ten submission figures](docs/submission_figure_captions.md).
Use the [resource checksums](online_resources/online_resource_checksums.tsv) and
[figure checksums](figures/submission_figure_checksums.tsv) to identify the files used for the revision.

Current figure composites are in [main figures](figures/main_figures) and
[supplementary figures](figures/supplementary_figures). The earlier panel exports under
`figures/main_figures/panels/`, the older Online Resource exports under
`figures/online_resource_figures/`, and the working tables under `data/online_resource_tables/`
remain available for historical audit. Earlier BGC and AMR tables use different Online Resource
numbering. The revised index is the entry point for the current files.

The production pipeline and its audit scripts document the original analysis.
See the [revision rendering instructions](scripts/figures/revision_20261203/) for
Figures 1, 3 and 7, Supplementary Figure S1, and the Figure 6 SVG export.
Earlier figure and resource builders in `scripts/figures/` and `scripts/online_resources/`
reproduce earlier outputs and should be run in a separate workspace. They can overwrite
files or recreate superseded Online Resource numbers.

---

## 6. Citation

If you use these resources, please cite the manuscript and the repository or dataset
you used. See [`CITATION.cff`](CITATION.cff) for the repository citation.

**Data availability.** Raw reads are deposited in the NCBI Sequence Read Archive under
BioProject **PRJNA1473557**, BioSample **SAMN60564656**, and SRA run **SRR38947159**.
The complete gene catalogue and genome sequence data are archived as
`Gene_Catalogue_and_Genomes.rar`. The archive includes the representative nucleotide and
protein catalogues, CD-HIT cluster mapping, complete eggNOG-mapper annotations, screened
canonical contigs, and FASTA files for the three production bins.
[Zenodo dataset DOI 10.5281/zenodo.24819133](https://doi.org/10.5281/zenodo.24819133).

**Code availability.** The reproducibility repository includes analysis scripts, environment
specifications, database provenance records, checksums, figure source data, and Online
Resources 1–13. [GitHub repository](https://github.com/liyaning77/K_svenhedini_gut_metagenome).

The [earlier Zenodo archive](https://doi.org/10.5281/zenodo.21883713) is retained for
historical reference.

## 7. Contact

- **Corresponding authors:** Yan Dong (dongyan_bio@126.com) and Jiajia Wang (wjchuzhou@163.com), School of Modern Agriculture and Food Engineering, Chuzhou University, Chuzhou, Anhui, China.
- For repository or technical issues, please open a GitHub issue.

## 8. Pending documentation

- Collection-permit number and museum voucher/specimen accession for the millipedes.

## 9. Licensing

Code in `scripts/` is released under the MIT License (`LICENSE`). Curated data tables,
figures and Online Resources are intended for reuse under **CC-BY-4.0** with attribution to
the manuscript. Third-party reference databases referenced in `config/database_manifest.tsv`
retain their original licenses and are not redistributed here.
