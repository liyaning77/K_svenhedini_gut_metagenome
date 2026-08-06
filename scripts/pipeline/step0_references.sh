#!/usr/bin/env bash
# STEP 0 — Reference & manifest init.  SOP: REANALYSIS_PIPELINE_PLAN_v16_FINAL.md
# Real-time provenance logging (Global rule 2): versions/checksums logged at build time.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
BWA=/share/Software/miniforge3/bin/bwa-mem2
SAMTOOLS=/share/Software/miniforge3/bin/samtools
SEQKIT=/share/Software/miniforge3/bin/seqkit
GRCH38=/ifs1/Database/human/Homo_sapiens.GRCh38.dna.primary_assembly.fa

MAN=$PROJ/manifest/step0_provenance.tsv
mkdir -p "$PROJ"/{ref/downloads,manifest,logs,scripts}

mlog() { printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "STEP0" "$1" "$2" >> "$MAN"; }

if [ ! -s "$MAN" ]; then
  printf 'utc_timestamp\tstep\tkey\tvalue\n' > "$MAN"
fi

mlog run_started "$(date -u +%FT%TZ)"
mlog sop_document "REANALYSIS_PIPELINE_PLAN_v16_FINAL.md"
mlog sop_md5 "$(md5sum "$PROJ/REANALYSIS_PIPELINE_PLAN_v16_FINAL.md" | cut -d' ' -f1)"
mlog host_node "$(hostname)"

# ---------------------------------------------------------------- tool versions
mlog tool_bwa-mem2_version "$($BWA version 2>&1 | tail -1)"
mlog tool_bwa-mem2_path "$BWA"
mlog tool_samtools_version "$($SAMTOOLS --version | head -1)"
mlog tool_seqkit_version "$($SEQKIT version 2>&1 | head -1)"

# ---------------------------------------------------------------- downloads
cd "$PROJ/ref/downloads"
H=https://ftp.ncbi.nlm.nih.gov/genomes/all/GCA/013/389/785/GCA_013389785.1_Chicago_HiC
P=https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/000/819/615/GCF_000819615.1_ViralProj14015

echo "[step0] downloading host GCA_013389785.1 ..."
curl -fsSL -O "$H/GCA_013389785.1_Chicago_HiC_genomic.fna.gz"
curl -fsSL -o host_md5checksums.txt "$H/md5checksums.txt"
curl -fsSL -o host_assembly_report.txt "$H/GCA_013389785.1_Chicago_HiC_assembly_report.txt"

echo "[step0] downloading PhiX GCF_000819615.1 ..."
curl -fsSL -O "$P/GCF_000819615.1_ViralProj14015_genomic.fna.gz"
curl -fsSL -o phix_md5checksums.txt "$P/md5checksums.txt"

echo "[step0] verifying vendor md5 checksums ..."
grep 'GCA_013389785.1_Chicago_HiC_genomic.fna.gz$' host_md5checksums.txt | md5sum -c -
grep 'GCF_000819615.1_ViralProj14015_genomic.fna.gz$' phix_md5checksums.txt | md5sum -c -
mlog host_ncbi_md5_verified "PASS"
mlog phix_ncbi_md5_verified "PASS"

# ---------------------------------------------------------------- assemble refs
cd "$PROJ/ref"
zcat downloads/GCF_000819615.1_ViralProj14015_genomic.fna.gz > phix_NC_001422.1.fa
zcat downloads/GCA_013389785.1_Chicago_HiC_genomic.fna.gz    > GCA_013389785.1.fna

# combined = local Ensembl GRCh38 primary assembly (user-selected) + PhiX
cat "$GRCH38" phix_NC_001422.1.fa > combined_grch38_phix.fa

# ---------------------------------------------------------------- provenance
mlog grch38_source "$GRCH38"
mlog grch38_md5 "$(md5sum "$GRCH38" | cut -d' ' -f1)"
mlog grch38_bytes "$(stat -c%s "$GRCH38")"
mlog grch38_provenance "Ensembl GRCh38 dna.primary_assembly (user-selected over NCBI)"

mlog phix_accession "NC_001422.1 (assembly GCF_000819615.1_ViralProj14015)"
mlog phix_md5 "$(md5sum phix_NC_001422.1.fa | cut -d' ' -f1)"
mlog phix_sha256 "$(sha256sum phix_NC_001422.1.fa | cut -d' ' -f1)"
mlog phix_bytes "$(stat -c%s phix_NC_001422.1.fa)"

mlog host_accession "GCA_013389785.1 (Chicago_HiC, Helicorthomorpha holstii)"
mlog host_md5 "$(md5sum GCA_013389785.1.fna | cut -d' ' -f1)"
mlog host_sha256 "$(sha256sum GCA_013389785.1.fna | cut -d' ' -f1)"
mlog host_bytes "$(stat -c%s GCA_013389785.1.fna)"
mlog host_note "proxy reference for Kronopolites svenhedini; SPIKE_HOST_ validates alignment mechanics only"

mlog combined_md5 "$(md5sum combined_grch38_phix.fa | cut -d' ' -f1)"
mlog combined_sha256 "$(sha256sum combined_grch38_phix.fa | cut -d' ' -f1)"
mlog combined_bytes "$(stat -c%s combined_grch38_phix.fa)"

$SEQKIT stats -T combined_grch38_phix.fa GCA_013389785.1.fna phix_NC_001422.1.fa \
  > "$PROJ/manifest/step0_reference_seqstats.tsv"

# ---------------------------------------------------------------- indexes (SOP verbatim)
mlog cmd_index_combined "$BWA index combined_grch38_phix.fa"
echo "[step0] indexing combined_grch38_phix.fa (long) ..."
$BWA index combined_grch38_phix.fa 2>&1 | tee "$PROJ/logs/bwa_index_combined.log"

mlog cmd_index_host "$BWA index GCA_013389785.1.fna"
echo "[step0] indexing GCA_013389785.1.fna ..."
$BWA index GCA_013389785.1.fna 2>&1 | tee "$PROJ/logs/bwa_index_host.log"

for f in combined_grch38_phix.fa GCA_013389785.1.fna; do
  for ext in 0123 amb ann bwt.2bit.64 pac; do
    [ -s "$f.$ext" ] || { echo "[step0] FATAL: missing index $f.$ext" >&2; mlog index_status "FAIL missing $f.$ext"; exit 1; }
    mlog "index_${f}_${ext}_md5" "$(md5sum "$f.$ext" | cut -d' ' -f1)"
  done
done

mlog index_status "PASS both indexes complete"
mlog run_finished "$(date -u +%FT%TZ)"
echo "[step0] DONE"
