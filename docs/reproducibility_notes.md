# Reproducibility notes — paths needing local adaptation

The pipeline was developed and run on an HPC system. Several scripts contain **hard-coded
absolute paths**. These were kept verbatim so the repository is an accurate record of what was
actually executed. **The scientific logic (parameters, thresholds, precedence rules, denominators)
was not changed.** To re-run on another machine, edit the path prefixes below to match your
environment.

## Path prefixes to adapt

| Prefix in scripts | What it points to | Replace with |
|-------------------|-------------------|--------------|
| `/ifs1/User/liyaning/kuanfulong1` | project root | your local clone / working directory |
| `/ifs1/User/liyaning/.conda/envs/...` | conda envs (python3.8 `lyn_env`, `bigscape`, `BASALT`) | your conda env paths |
| `/share/Software/miniforge3/...` | miniforge / tool binaries (kraken2, bracken, kaiju, metabat2) | your tool install prefix |
| `/ifs1/Database/k2_standard_20240904` | Kraken2 standard DB (2024-09-04 build) | your Kraken2 standard DB path |
| `/ifs1/Database/taxonomy` | NCBI taxonomy dump (release date not logged — see below) | your NCBI taxonomy dump |
| `/ifs1/Database/human` | human decontamination reference | your host/human reference |
| `/ifs1/Database/gtdbtk_r220_data` | GTDB-Tk R220 reference data | your GTDB-Tk data |
| `/ifs1/Database/eggnog` | eggNOG-mapper database | your eggNOG DB |
| `/ifs1/User/liyaning/databases/cazy_db` | dbCAN3 CAZy database | your dbCAN DB |
| `/share/amrfinderplus/data` | AMRFinderPlus DB (2026-03-24.1) | your AMRFinderPlus DB |
| `ref/kaiju_db`, `ref/k2_targeted_db` | project-local reference builds | rebuild via `scripts/pipeline/build_*.sh` |

The exact software versions and verbatim commands are in
`config/software_versions_and_commands.tsv` (and Online Resource 2). The database sources,
accessions/versions and build commands are in `config/database_manifest.tsv` (and Online
Resource 1).

The current Online Resource workbooks use portable prefixes. `$PROJECT_ROOT` denotes the project
working directory, `$SOFTWARE_ROOT` the shared tool installations, `$DATABASE_ROOT` the reference
database directory, `$CONDA_ENVS_DIR` the directory containing Conda environments, and
`$DBCAN_DB_DIR` the dbCAN database directory.
Substitute paths from your environment when adapting the recorded commands.

## Known non-recoverable metadata (do not back-fill)

Carried over from the upstream deliverable report; these were searched for and not found in the
logs, so they are reported as `MISSING` rather than invented:

- **NCBI taxonomy dump release date** for `/ifs1/Database/taxonomy` — not logged.
- **SemiBin2 exact command-line flags** — the exploratory run was interactive; mode
  (`single_easy_bin`), CPU, single-sample layout and BAM input recovered from the log, thread
  count not recorded. (Exploratory branch only; not in the frozen count.)
- **MaxBin2 top-level wrapper invocation** — reconstructed from the internal `MaxBin` call in
  `mb.log`. (Exploratory branch only.)
- **Per-assembly accession lists** for the targeted fungi/protozoa/plant libraries — not
  individually enumerated in the log, but reproducible from the `assembly_summary.txt` files
  (MD5s logged) under `ref/k2_targeted_src/`.

## Production vs exploratory scope

MetaBAT2 (v2.15) is the **sole production binner** behind the frozen 86-bin / 3-MAG count.
MaxBin2 (2.2.7) and SemiBin2 (1.5.1) belong to the **v19.2 post-hoc exploratory** MAG-refinement
branch and must not be read as production tools. This distinction is preserved in the provenance
tables, `scripts/audit/` and Online Resource 11.
