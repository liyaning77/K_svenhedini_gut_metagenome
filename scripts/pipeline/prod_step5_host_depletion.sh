#!/usr/bin/env bash
# v17 STEP 5 — Millipede host depletion (full chain). Commands verbatim from v17.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
BWA=/share/Software/miniforge3/bin/bwa-mem2
SAMTOOLS=/share/Software/miniforge3/bin/samtools
PIGZ=/share/Software/miniforge3/bin/pigz
REF=$PROJ/ref/GCA_013389785.1.fna
D=$PROJ/production/step5
S3=$PROJ/production/step3
MAN=$PROJ/manifest/provenance_master.tsv
mkdir -p "$D"
mlog(){ printf '%s\tSTEP5\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }
die(){ echo "[step5] FATAL: $*" >&2; mlog FAILURE "$*"; exit 1; }

mlog run_started "$(date -u +%FT%TZ)"
mlog tool_bwa-mem2_version "$($BWA version 2>&1 | tail -1)"
mlog tool_samtools_version "$($SAMTOOLS --version | head -1)"
mlog reference "$REF"
mlog reference_md5 "$(md5sum "$REF" | cut -d' ' -f1)"
mlog reference_accession "GCA_013389785.1 (Helicorthomorpha holstii) -- proxy host reference"
mlog input_R1 "$S3/reads.strict_decontam.R1.fq.gz"
mlog input_R2 "$S3/reads.strict_decontam.R2.fq.gz"
mlog log_path "$PROJ/logs/step5_run.log"
mlog output_dir "$D"

for f in "$S3/reads.strict_decontam.R1.fq.gz" "$S3/reads.strict_decontam.R2.fq.gz"; do
  [ -s "$f" ] || die "missing Step 3 output: $f"
done

cd "$D"
mlog cmd_bwa "bwa-mem2 mem -t 16 $REF reads.strict_decontam.R1.fq.gz reads.strict_decontam.R2.fq.gz 2> bwa_host_depletion.log | samtools sort -@ 8 -o host_depletion.sorted.bam -"
echo "[step5] bwa-mem2 mem -> sort ..."
$BWA mem -t 16 "$REF" \
  "$S3/reads.strict_decontam.R1.fq.gz" "$S3/reads.strict_decontam.R2.fq.gz" \
  2> bwa_host_depletion.log \
  | $SAMTOOLS sort -@ 8 -o host_depletion.sorted.bam -

mlog cmd_index "samtools index host_depletion.sorted.bam"
$SAMTOOLS index host_depletion.sorted.bam
mlog cmd_flagstat "samtools flagstat host_depletion.sorted.bam > host_depletion.sorted.flagstat.txt"
$SAMTOOLS flagstat host_depletion.sorted.bam > host_depletion.sorted.flagstat.txt

mlog cmd_view "samtools view -@ 8 -b -f 12 -F 2304 host_depletion.sorted.bam > both_unmapped.bam"
$SAMTOOLS view -@ 8 -b -f 12 -F 2304 host_depletion.sorted.bam > both_unmapped.bam
mlog cmd_collate "samtools collate -@ 8 -o both_unmapped.namecollated.bam both_unmapped.bam"
$SAMTOOLS collate -@ 8 -o both_unmapped.namecollated.bam both_unmapped.bam
mlog cmd_fastq "samtools fastq -@ 8 -1 reads.host_depleted.R1.fq.gz -2 reads.host_depleted.R2.fq.gz -0 /dev/null -s /dev/null -n both_unmapped.namecollated.bam"
$SAMTOOLS fastq -@ 8 -1 reads.host_depleted.R1.fq.gz -2 reads.host_depleted.R2.fq.gz \
  -0 /dev/null -s /dev/null -n both_unmapped.namecollated.bam 2> samtools_fastq_step5.log

for f in host_depletion.sorted.bam host_depletion.sorted.bam.bai host_depletion.sorted.flagstat.txt \
         both_unmapped.bam both_unmapped.namecollated.bam \
         reads.host_depleted.R1.fq.gz reads.host_depleted.R2.fq.gz; do
  [ -s "$f" ] || die "required output missing/empty: $f"
  mlog "artifact_${f}_bytes" "$(stat -c%s "$f")"
done
grep -qiE 'error|truncat' samtools_fastq_step5.log && die "samtools fastq reported errors"

echo "[step5] counting outputs (dual units) ..."
L1=$($PIGZ -dc reads.host_depleted.R1.fq.gz | wc -l)
L2=$($PIGZ -dc reads.host_depleted.R2.fq.gz | wc -l)
[ "$L1" -eq "$L2" ] || die "R1/R2 LINE counts differ: $L1 vs $L2"
P1=$((L1 / 4)); P2=$((L2 / 4))
mlog validation_R1R2_line_counts "PASS identical ($L1 == $L2 lines)"
mlog step5_out_read_pairs "$P1 (pairs)"
mlog step5_out_total_mates "$((P1 + P2)) (individual reads/mates)"
mlog flagstat_properly_paired "$(grep 'properly paired' host_depletion.sorted.flagstat.txt | head -1)"
mlog flagstat_mapped "$(grep -m1 ' mapped (' host_depletion.sorted.flagstat.txt || true)"

# v17 req.6 — record exact paths and read-pair counts of host-depleted reads BEFORE Step 6
mlog step6_input_R1_path "$D/reads.host_depleted.R1.fq.gz"
mlog step6_input_R2_path "$D/reads.host_depleted.R2.fq.gz"
mlog step6_input_read_pairs "$P1 (pairs)"
mlog step6_input_total_mates "$((P1 + P2)) (individual reads/mates)"
mlog step6_input_R1_md5 "$(md5sum reads.host_depleted.R1.fq.gz | cut -d' ' -f1)"
mlog step6_input_R2_md5 "$(md5sum reads.host_depleted.R2.fq.gz | cut -d' ' -f1)"

# Step 0 manifest table, completed
S3P=$(awk -F'\t' 'NR==2{print $2}' "$S3/step3_counts.tsv")
S3M=$(awk -F'\t' 'NR==2{print $3}' "$S3/step3_counts.tsv")
{ echo -e "Stage\tRead pairs\tTotal reads/mates"
  echo -e "Raw Clean Reads (vendor)\t64617942\t129235884"
  echo -e "Post strict human/PhiX decontamination\t$S3P\t$S3M"
  echo -e "Post full host depletion\t$P1\t$((P1 + P2))"
} > "$PROJ/manifest/step0_manifest_table_completed.tsv"
mlog step0_table_completed "$PROJ/manifest/step0_manifest_table_completed.tsv"

mlog run_finished "$(date -u +%FT%TZ)"
echo "[step5] DONE — $P1 (pairs) / $((P1 + P2)) (mates) host-depleted"
