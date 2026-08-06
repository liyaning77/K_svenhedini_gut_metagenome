# *Kronopolites svenhedini* gut metagenome — reproducibility repository

**Manuscript (working title):** Gut-content metagenomics of the leaf-chafer beetle
*Kronopolites svenhedini*: taxonomic composition, carbohydrate-active enzyme repertoire,
carbohydrate-gene clusters and metagenome-assembled genomes.

This repository holds the code, curated provenance tables, small figure source-data tables,
final figures and Online Resources needed to reproduce and audit the bioinformatic analysis
reported in the manuscript. It deliberately does **not** contain raw sequencing reads, large
intermediate files, or third-party reference databases (see
[`docs/large_files_not_included.md`](docs/large_files_not_included.md)).

---

## 1. Study at a glance

| Item | Value |
|------|-------|
| Study organism | *Kronopolites svenhedini* (Coleoptera: Scarabaeidae, Rutelinae) |
| Sample material | Gut-content metagenome |
| Sample design | **One pooled gut-content library** from **ten non-fasted adults** |
| Sequencing | Illumina paired-end shotgun metagenomics (150 bp) |
| BioProject | **PRJNA1473557** |
| BioSample | **SAMN60564656** |
| SRA run accession | **PENDING** — to be added on public release (see §8) |
| Pipeline SOP | v19.1 (production), with a v19.2 post-hoc exploratory MAG-refinement branch |

Headline frozen metrics (from `data/small_summary_tables/final_metrics.tsv`):

- 64,617,942 vendor clean read pairs → 60,518,373 read pairs after full host depletion
- 1,566,817 total contigs; 734,281 contigs ≥ 500 bp (canonical set)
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
5. **Steps 6–7** — metaSPAdes/MEGAHIT assembly and QUAST/seqkit assembly QC; canonical
   contigs filtered to ≥ 500 bp (734,281 contigs).
6. **Step 8** — two-pass ("Path B") contig-level taxonomic screening: pass 1 against a
   targeted database, pass 2 against `k2_standard`, merged by a documented precedence rule
   (`scripts/pipeline/apply_precedence.py`). Disposition reconciles to 734,281 contigs.
7. **Steps 10–14** — gene prediction, CD-HIT non-redundant gene set (988,084 genes),
   dbCAN3 CAZyme/CGC calling, eggNOG-mapper functional annotation, AMRFinderPlus.
8. **Steps 15–21** — coverage, MetaBAT2 production binning (86 bins), CheckM2/GTDB-Tk,
   Bracken read-level taxonomy, Kaiju ORF-level taxonomy.
9. **Steps 22–29** — BGC screening (GECCO + antiSMASH), reconciliation, freeze and summary.

A **v19.2 post-hoc exploratory branch** re-ran multi-binner refinement (MaxBin2, SemiBin2)
purely for exploration; it does **not** contribute to the frozen 86-bin / 3-MAG production
count. This distinction is preserved throughout the provenance tables and Online Resources.

Every tool version and verbatim command line is recorded in
`config/software_versions_and_commands.tsv` (and Online Resource 2).

---

## 3. Directory structure

```
K_svenhedini_gut_metagenome/
├── README.md                      # this file
├── LICENSE                        # MIT (code) — see notes on data licensing below
├── CITATION.cff                   # how to cite this repository
├── .gitignore                     # excludes large/binary/secret file types
├── .zenodo.json                   # Zenodo deposition metadata
├── docs/                          # captions, method notes, audit reports, policies
│   ├── figure_captions.md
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
│   ├── figure_source_data/        # small TSVs behind Figures 1–7 and OR figures
│   ├── online_resource_tables/    # OR table sources (xlsx + tsv)
│   └── small_summary_tables/      # frozen headline metrics
├── figures/
│   ├── main_figures/              # Figures 1–7 (composites + panels; PDF/SVG/PNG)
│   └── online_resource_figures/   # OR figures 3,4,5,6,9,10,11 + supplementary panels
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

## 5. How to reproduce figures and Online Resources

```bash
# Main figures 1–7 and supplementary/OR figures (reads data/figure_source_data + provenance)
cd scripts/figures && python3 render_final.py && python3 render_supp_final.py

# Online Resource tables 1, 2, 7, 8, 12, 13
python3 scripts/online_resources/build_task1.py        # OR1 database manifest + disposition
python3 scripts/online_resources/build_task2.py        # OR2 software versions + commands
python3 scripts/online_resources/build_kegg_table.py   # OR7 KEGG pathway statistics
python3 scripts/online_resources/build_cazy_mapping.py # OR8 CAZy family–substrate mapping
python3 scripts/online_resources/_build_or12_or13.py   # OR12 BGC + OR13 AMR
python3 scripts/online_resources/_build_index.py        # OR index + old→new mapping
```

Figure renderers read the frozen source tables in `data/figure_source_data/`, `provenance/`
and `config/`. Values are read-only; no counts are recomputed.

---

## 6. Citation

If you use this repository, please cite both the manuscript and this repository/Zenodo
archive. See [`CITATION.cff`](CITATION.cff) and [`.zenodo.json`](.zenodo.json). The repository
DOI (Zenodo) is **PENDING** and will be added on release.

Sequencing data: NCBI BioProject **PRJNA1473557**, BioSample **SAMN60564656**
(SRA run accession **PENDING**).

## 7. Contact

- **Corresponding author(s):** *PENDING* — name, affiliation and email to be completed by the
  authors before public release.
- Repository/technical issues: please open a GitHub issue once the repository is public.

## 8. Pending items before public release

- SRA run accession (SRR…) once the reads are released from NCBI hold.
- Zenodo repository DOI.
- Corresponding-author name, affiliation and email.
- Collection-permit number and museum voucher/specimen accession for the beetles.

## 9. Licensing

Code in `scripts/` is released under the MIT License (`LICENSE`). Curated data tables,
figures and Online Resources are intended for reuse under **CC-BY-4.0** with attribution to
the manuscript. Third-party reference databases referenced in `config/database_manifest.tsv`
retain their original licenses and are not redistributed here.
