#!/usr/bin/env bash
# v17 STEP 4 — Broad-spectrum contaminant QC scan (reporting only). Classify only, no removal.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
KRAKEN2=/share/Software/miniforge3/bin/kraken2
K2DB=/ifs1/Database/k2_standard_20240904
D=$PROJ/production/step4
S3=$PROJ/production/step3
MAN=$PROJ/manifest/provenance_master.tsv
mkdir -p "$D"
mlog(){ printf '%s\tSTEP4\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }
die(){ echo "[step4] FATAL: $*" >&2; mlog FAILURE "$*"; exit 1; }

mlog run_started "$(date -u +%FT%TZ)"
mlog tool_kraken2_version "$($KRAKEN2 --version | head -1)"
mlog tool_kraken2_path "$KRAKEN2"
mlog db_path "$K2DB"
mlog db_release "k2_standard_20240904 (build date 2024-09-04; files mtime 2025-01-10)"
mlog db_opts_md5 "$(md5sum $K2DB/opts.k2d | cut -d' ' -f1)"
mlog db_taxo_md5 "$(md5sum $K2DB/taxo.k2d | cut -d' ' -f1)"
mlog db_hash_bytes "$(stat -c%s $K2DB/hash.k2d)"
mlog db_hash_vendor_md5 "$(awk '$2=="hash.k2d"{print $1}' $K2DB/standard.md5)"
mlog db_scope_caveat "vanilla standard DB: only Metazoan is Homo sapiens; Fungi/Viridiplantae trace only. Adequate for v17 Step 4 (reporting-only). NOT usable for Step 8 screening."
mlog input_R1 "$S3/reads.strict_decontam.R1.fq.gz"
mlog input_R2 "$S3/reads.strict_decontam.R2.fq.gz"
mlog log_path "$PROJ/logs/step4_run.log"

for f in "$S3/reads.strict_decontam.R1.fq.gz" "$S3/reads.strict_decontam.R2.fq.gz"; do
  [ -s "$f" ] || die "missing Step 3 output: $f"
done

cd "$D"
CMD="$KRAKEN2 --db $K2DB --threads 32 --paired --report broad_contam_qc_report.tsv --report-minimizer-data --output /dev/null $S3/reads.strict_decontam.R1.fq.gz $S3/reads.strict_decontam.R2.fq.gz"
mlog cmd_kraken2 "$CMD"
mlog per_read_output_note "--output /dev/null: v17 Step 4 requires only broad_contam_qc_report.tsv; the per-read stream (~25GB) is not a required artifact and is omitted to conserve disk. Classify-only, no removal."

echo "[step4] kraken2 classify (reporting only) ..."
$KRAKEN2 --db "$K2DB" --threads 32 --paired \
  --report broad_contam_qc_report.tsv \
  --report-minimizer-data \
  --output /dev/null \
  "$S3/reads.strict_decontam.R1.fq.gz" "$S3/reads.strict_decontam.R2.fq.gz" \
  > kraken2_step4.stdout 2> kraken2_step4.stderr || die "kraken2 exited non-zero (see $D/kraken2_step4.stderr)"

[ -s broad_contam_qc_report.tsv ] || die "broad_contam_qc_report.tsv missing or empty"
mlog output_report "$D/broad_contam_qc_report.tsv"
mlog output_report_md5 "$(md5sum broad_contam_qc_report.tsv | cut -d' ' -f1)"
mlog output_report_lines "$(wc -l < broad_contam_qc_report.tsv)"

# summary stats from kraken2 stderr (sequences processed / classified)
PROC=$(grep -oP '^\s*\K[0-9]+(?= sequences processed)' kraken2_step4.stderr | head -1 || true)
CLS=$(grep -oP '^\s*\K[0-9]+(?= sequences classified)' kraken2_step4.stderr | head -1 || true)
UNC=$(grep -oP '^\s*\K[0-9]+(?= sequences unclassified)' kraken2_step4.stderr | head -1 || true)
mlog sequences_processed "${PROC:-NA} (pairs; kraken2 --paired counts a pair as one sequence)"
mlog sequences_classified "${CLS:-NA} (pairs)"
mlog sequences_unclassified "${UNC:-NA} (pairs)"
cat kraken2_step4.stderr

mlog removal_performed "NONE — v17 Step 4 is reporting only"
mlog run_finished "$(date -u +%FT%TZ)"
echo "[step4] DONE"
