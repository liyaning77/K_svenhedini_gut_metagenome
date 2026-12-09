# Large files intentionally excluded from this GitHub repository

To keep the repository lightweight and to respect data-hosting norms, the following categories
are **not** committed here. Each entry states where the data is (or should be) available.

## Raw and processed sequencing reads

| Item | Approx. scale | Where to obtain |
|------|---------------|-----------------|
| Raw FASTQ (vendor) | ~64.6 M read pairs | **NCBI SRA** — BioProject **PRJNA1473557**, BioSample **SAMN60564656** (SRA run accession **SRR38947159**) |
| Clean / host-depleted FASTQ | ~60.5 M read pairs | Regenerate from raw reads with `scripts/pipeline/prod_step3_human_phix.sh` and `prod_step5_host_depletion.sh` |

## Alignments and binary intermediates

| Item | Where / how |
|------|-------------|
| BAM/SAM coverage alignments (e.g. `production/step15/align_sorted.bam`) | Regenerate from clean reads + assembly (Bowtie2/BWA per `scripts/pipeline`) |
| Bowtie2 / BWA indexes (`*.bt2`, `*.bwt`) | Rebuilt at run time from reference FASTA |

## Assemblies and gene catalogues (large intermediates)

| Item | Approx. scale | Where / how |
|------|---------------|-------------|
| Metagenome assembly / canonical contigs (`canonical_contigs_500bp.fa`) | 734,281 contigs, ~0.94 Gbp | Regenerate via assembly steps 6–7; headline stats in `data/small_summary_tables/assembly_stats.tsv` |
| Non-redundant gene set (nucl/protein FASTA) | 988,084 genes | Regenerate via CD-HIT (step 10) |
| eggNOG annotations (`eggnog.emapper.annotations`, `eggnog_annotations.tsv`) | ~326 MB each | Regenerate via eggNOG-mapper (step 14); curated summaries shipped in `data/` and Online Resources 5–7 |

## Third-party reference databases (not redistributed)

These are public databases owned by third parties; they retain their original licenses and are
**not distributed here**. Rebuild/download per `config/database_manifest.tsv`.

| Database | Version / build | Source |
|----------|-----------------|--------|
| Kraken2 `k2_standard` | 2024-09-04 build | https://benlangmead.github.io/aws-indexes/k2 |
| Kaiju proGenomes DB | `kaiju_db_progenomes_2023-05-25` (proGenomes v3) | https://kaiju.binf.ku.dk / kaiju-idx S3 |
| NCBI taxonomy dump | release date not logged (see reproducibility notes) | https://ftp.ncbi.nlm.nih.gov/pub/taxonomy/ |
| GTDB-Tk reference | R220 | https://gtdb.ecogenomic.org/ |
| eggNOG-mapper DB | eggNOG 5.0 / mapper 2.0.1 | http://eggnog-mapper.embl.de/ |
| dbCAN / CAZy DB | dbCAN3 3.0.6 | https://bcb.unl.edu/dbCAN2/ |
| AMRFinderPlus DB | 2026-03-24.1 | https://www.ncbi.nlm.nih.gov/pathogens/antimicrobial-resistance/AMRFinder/ |
| Targeted host/eukaryote/plant libraries (fungi, protozoa, plant, arthropoda, host, human, PhiX) | see manifest | NCBI Assembly / RefSeq (accessions/MD5s in manifest and `ref/k2_targeted_src/`) |

## Recommended deposition for large derived products

If reviewers or readers need the large derived products (assembly, gene catalogue, MAG FASTAs,
full annotation tables), deposit them at **Zenodo**, **Figshare** or **OSF** and link the DOI
from the README. The MAG nucleotide FASTAs may also be submitted to NCBI under the same
BioProject.

## Conda / mamba environment directories

Not included. No environment YAML existed upstream; the exact software stack is documented in
`docs/environment_summary.md` and `config/software_versions_and_commands.tsv`.
