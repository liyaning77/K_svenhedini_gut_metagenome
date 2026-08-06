#!/usr/bin/env bash
# v17 STEP 2 — Data intake. Checksum Rawdata + Cleandata FASTQs; log vendor QC values.
# Reuse existing Cleandata (64,617,942 pairs / 129,235,884 reads); do not re-trim.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
SHUJU=/ifs1/User/liyaning/shuju
PIGZ=/share/Software/miniforge3/bin/pigz
D=$PROJ/production/step2
MAN=$PROJ/manifest/provenance_master.tsv
mkdir -p "$D"
mlog(){ printf '%s\tSTEP2\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }
die(){ echo "[step2] FATAL: $*" >&2; mlog FAILURE "$*"; exit 1; }

mlog run_started "$(date -u +%FT%TZ)"
mlog sop "v17 STEP 2"

CLEAN_R1=$SHUJU/Cleandata/Dms_01/Dms_01_R1.fq.gz
CLEAN_R2=$SHUJU/Cleandata/Dms_01/Dms_01_R2.fq.gz
RAW_R1=$SHUJU/Rawdata/Dms_01/Dms_01_R1.fq.gz
RAW_R2=$SHUJU/Rawdata/Dms_01/Dms_01_R2.fq.gz
for f in "$CLEAN_R1" "$CLEAN_R2" "$RAW_R1" "$RAW_R2" "$SHUJU/md5.txt" "$SHUJU/STAT_result.xls"; do
  [ -s "$f" ] || die "missing input: $f"
done
mlog input_cleandata_R1 "$CLEAN_R1"
mlog input_cleandata_R2 "$CLEAN_R2"
mlog input_rawdata_R1 "$RAW_R1"
mlog input_rawdata_R2 "$RAW_R2"
mlog log_path "$PROJ/logs/step2_run.log"

# ---------------------------------------------------------------- checksums vs vendor md5.txt
echo "[step2] verifying vendor md5 for all four FASTQs ..."
cd "$SHUJU"
grep -E 'Dms_01_R[12]\.fq\.gz$' md5.txt > "$D/vendor_fastq.md5"
md5sum -c "$D/vendor_fastq.md5" > "$D/md5_verify.txt" 2>&1 || die "vendor md5 verification FAILED (see $D/md5_verify.txt)"
grep -c ': OK$' "$D/md5_verify.txt" > /dev/null || die "md5 check produced no OK lines"
NOK=$(grep -c ': OK$' "$D/md5_verify.txt")
[ "$NOK" -eq 4 ] || die "expected 4 OK md5 lines, got $NOK"
mlog vendor_md5_verified "PASS 4/4 (Rawdata R1/R2, Cleandata R1/R2)"
cat "$D/md5_verify.txt"

for kv in "cleandata_R1:$CLEAN_R1" "cleandata_R2:$CLEAN_R2" "rawdata_R1:$RAW_R1" "rawdata_R2:$RAW_R2"; do
  k=${kv%%:*}; f=${kv#*:}
  mlog "${k}_md5"    "$(md5sum "$f" | cut -d' ' -f1)"
  mlog "${k}_bytes"  "$(stat -c%s "$f")"
  mlog "${k}_mtime"  "$(stat -c '%y' "$f" | cut -d. -f1)"
done
mlog md5_manifest_source "$SHUJU/md5.txt"
mlog md5_manifest_md5 "$(md5sum "$SHUJU/md5.txt" | cut -d' ' -f1)"

# ---------------------------------------------------------------- vendor QC
cp "$SHUJU/STAT_result.xls" "$D/vendor_STAT_result.tsv"
mlog vendor_qc_file "$D/vendor_STAT_result.tsv"
mlog vendor_qc_md5 "$(md5sum "$SHUJU/STAT_result.xls" | cut -d' ' -f1)"
while IFS=$'\t' read -r k v; do
  [ -n "${k:-}" ] && mlog "vendor_qc__$(echo "$k" | tr ' ()%' '_')" "$v"
done < "$SHUJU/STAT_result.xls"

# ---------------------------------------------------------------- Check 1: dual counting
echo "[step2] counting Cleandata records (dual units) ..."
C1=$($PIGZ -dc "$CLEAN_R1" | awk 'END{print NR/4}')
C2=$($PIGZ -dc "$CLEAN_R2" | awk 'END{print NR/4}')
[ "$C1" -eq "$C2" ] || die "Cleandata R1/R2 record mismatch: $C1 vs $C2"
mlog cleandata_R1_records "$C1"
mlog cleandata_R2_records "$C2"
mlog cleandata_read_pairs "$C1 (pairs)"
mlog cleandata_total_mates "$((C1 + C2)) (individual reads/mates)"

echo "[step2] counting Rawdata records (dual units) ..."
R1=$($PIGZ -dc "$RAW_R1" | awk 'END{print NR/4}')
R2=$($PIGZ -dc "$RAW_R2" | awk 'END{print NR/4}')
[ "$R1" -eq "$R2" ] || die "Rawdata R1/R2 record mismatch: $R1 vs $R2"
mlog rawdata_R1_records "$R1"
mlog rawdata_R2_records "$R2"
mlog rawdata_read_pairs "$R1 (pairs)"
mlog rawdata_total_mates "$((R1 + R2)) (individual reads/mates)"

# ---------------------------------------------------------------- reconcile with SOP table
EXP_PAIRS=64617942
EXP_MATES=129235884
if [ "$C1" -eq "$EXP_PAIRS" ] && [ "$((C1 + C2))" -eq "$EXP_MATES" ]; then
  mlog sop_table_reconciliation "PASS Cleandata == $EXP_PAIRS (pairs) / $EXP_MATES (mates), matches v17 Step 0 table"
else
  die "Cleandata counts ($C1 pairs / $((C1+C2)) mates) do not match v17 Step 0 table ($EXP_PAIRS / $EXP_MATES)"
fi

{ echo -e "stage\tread_pairs\ttotal_reads_mates"
  echo -e "Rawdata (vendor)\t$R1\t$((R1 + R2))"
  echo -e "Raw Clean Reads (vendor)\t$C1\t$((C1 + C2))"
} > "$D/step2_intake_counts.tsv"

mlog no_retrim "Cleandata reused as-is; no trimming performed (v17 Step 2)"
mlog run_finished "$(date -u +%FT%TZ)"
echo "[step2] DONE"
