# Environment summary

No conda/mamba environment YAML or `requirements.txt` existed in the upstream project, so this
file is generated from the **verified software version table**
(`config/software_versions_and_commands.tsv`, Online Resource 2). Versions marked "verified from
binary" were queried directly from the installed executable on 2026-08-03.

## Core software stack

| Tool | Version | Role | Notes |
|------|---------|------|-------|
| Kraken2 | 2.1.3 | read QC scan (step 4), contig screening (step 8), read taxonomy (step 19) | verified from binary |
| Bracken | 2.9 | genus-level abundance estimation | version binary-only (not in logs); `-r 150` measured at runtime |
| Kaiju | 1.10.0 | ORF-level taxonomy (supplementary) | version binary-only |
| MetaBAT2 | 2.15 (Bioconda) | **production** binner (86 bins) | `--seed 42`, `-m 1500` |
| MaxBin2 | 2.2.7 | post-hoc exploratory binning only | **not** in frozen count |
| SemiBin2 | 1.5.1 | post-hoc exploratory binning only | **not** in frozen count |
| dbCAN3 | 3.0.6 | CAZyme + CGC-Finder (step 13) | `--cgc_dis=2`, `--cgc_sig_genes=tp` (defaults) |
| eggNOG-mapper | 2.0.1 (eggNOG 5.0) | functional annotation (step 14) | 773,034 annotated genes |
| AMRFinderPlus | 4.2.7 (DB 2026-03-24.1) | AMR markers (step 14) | protein-only search |
| GECCO + antiSMASH | see manifest | BGC candidate screening (step 22/25) | GECCO 'intact' = candidate region only |
| CheckM2 / GTDB-Tk | GTDB R220 | MAG quality + taxonomy | |
| CD-HIT | see manifest | non-redundant gene set (step 10) | |
| seqkit / QUAST | see manifest | assembly QC | |

## Supporting Python

Figure and Online Resource builders are plain Python 3 scripts. They use `matplotlib` (Agg
backend) and `numpy` for rendering and standard-library `csv`, `os`, `re`, `collections`;
`openpyxl` is used to write the `.xlsx` Online Resource workbooks. The upstream builds used
Python interpreters from the project conda envs (e.g. `bigscape`, `lyn_env` with Python 3.8 for
dbCAN). Any Python ≥ 3.8 with `matplotlib`, `numpy` and `openpyxl` installed will run the figure
and table builders.

## Suggested recreation

```bash
# minimal environment for the figure/table builders
conda create -n ksven_repro python=3.11 matplotlib numpy openpyxl
conda activate ksven_repro

# bioinformatics tools (versions above) — install from Bioconda, matching the pinned versions
conda create -n ksven_tools -c bioconda -c conda-forge \
  kraken2=2.1.3 bracken=2.9 kaiju=1.10.0 metabat2=2.15 \
  maxbin2=2.2.7 semibin=1.5.1 dbcan=3.0.6 eggnog-mapper=2.0.1 \
  ncbi-amrfinderplus=4.2.7 gtdbtk checkm2 cd-hit seqkit quast antismash gecco
```

Pin to the versions in the table above; newer database releases may shift counts. Database
sources and versions are in `config/database_manifest.tsv`.
