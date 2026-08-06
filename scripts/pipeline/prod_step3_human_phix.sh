#!/usr/bin/env bash
# v17 STEP 3 — Strict human/PhiX removal (full chain). Commands verbatim from v17.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
BWA=/share/Software/miniforge3/bin/bwa-mem2
SAMTOOLS=/share/Software/miniforge3/bin/samtools
PIGZ=/share/Software/miniforge3/bin/pigz
SHUJU=/ifs1/User/liyaning/shuju/Cleandata/Dms_01
REF=$PROJ/ref/combined_grch38_phix.fa
D=$PROJ/production/step3
MAN=$PROJ/manifest/provenance_master.tsv
mkdir -p "$D"
mlog(){ printf '%s\tSTEP3\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }
die(){ echo "[step3] FATAL: $*" >&2; mlog FAILURE "$*"; exit 1; }

mlog run_started "$(date -u +%FT%TZ)"
mlog tool_bwa-mem2_version "$($BWA version 2>&1 | tail -1)"
mlog tool_bwa-mem2_path "$BWA"
mlog tool_samtools_version "$($SAMTOOLS --version | head -1)"
mlog reference "$REF"
mlog reference_md5 "$(md5sum "$REF" | cut -d' ' -f1)"
mlog input_R1 "$SHUJU/Dms_01_R1.fq.gz"
mlog input_R2 "$SHUJU/Dms_01_R2.fq.gz"
mlog log_path "$PROJ/logs/step3_run.log"
mlog output_dir "$D"

cd "$D"
mlog cmd_bwa "bwa-mem2 mem -t 16 $REF $SHUJU/Dms_01_R1.fq.gz $SHUJU/Dms_01_R2.fq.gz 2> bwa_human_phix.log | samtools sort -@ 8 -o human_phix.sorted.bam -"
echo "[step3] bwa-mem2 mem -> sort (long) ..."
$BWA mem -t 16 "$REF" \
  "$SHUJU/Dms_01_R1.fq.gz" "$SHUJU/Dms_01_R2.fq.gz" \
  2> bwa_human_phix.log \
  | $SAMTOOLS sort -@ 8 -o human_phix.sorted.bam -

mlog cmd_index "samtools index human_phix.sorted.bam"
$SAMTOOLS index human_phix.sorted.bam
mlog cmd_flagstat "samtools flagstat human_phix.sorted.bam > human_phix.sorted.flagstat.txt"
$SAMTOOLS flagstat human_phix.sorted.bam > human_phix.sorted.flagstat.txt

mlog cmd_view "samtools view -@ 8 -b -f 12 -F 2304 human_phix.sorted.bam > strict_decontam.both_unmapped.bam"
$SAMTOOLS view -@ 8 -b -f 12 -F 2304 human_phix.sorted.bam > strict_decontam.both_unmapped.bam
mlog cmd_collate "samtools collate -@ 8 -o strict_decontam.namecollated.bam strict_decontam.both_unmapped.bam"
$SAMTOOLS collate -@ 8 -o strict_decontam.namecollated.bam strict_decontam.both_unmapped.bam
mlog cmd_fastq "samtools fastq -@ 8 -1 reads.strict_decontam.R1.fq.gz -2 reads.strict_decontam.R2.fq.gz -0 /dev/null -s /dev/null -n strict_decontam.namecollated.bam"
$SAMTOOLS fastq -@ 8 -1 reads.strict_decontam.R1.fq.gz -2 reads.strict_decontam.R2.fq.gz \
  -0 /dev/null -s /dev/null -n strict_decontam.namecollated.bam 2> samtools_fastq_step3.log

# ---------------------------------------------------------------- required artifacts (v17 req.3)
for f in human_phix.sorted.bam human_phix.sorted.bam.bai human_phix.sorted.flagstat.txt \
         strict_decontam.both_unmapped.bam strict_decontam.namecollated.bam \
         reads.strict_decontam.R1.fq.gz reads.strict_decontam.R2.fq.gz; do
  [ -s "$f" ] || die "required output missing/empty: $f"
  mlog "artifact_${f}_bytes" "$(stat -c%s "$f")"
done
grep -qiE 'error|truncat' samtools_fastq_step3.log && die "samtools fastq reported errors"

# ---------------------------------------------------------------- validation (v17 req.4) + Check 1
echo "[step3] counting outputs (dual units) ..."
L1=$($PIGZ -dc reads.strict_decontam.R1.fq.gz | wc -l)
L2=$($PIGZ -dc reads.strict_decontam.R2.fq.gz | wc -l)
[ "$L1" -eq "$L2" ] || die "R1/R2 LINE counts differ: $L1 vs $L2"
P1=$((L1 / 4)); P2=$((L2 / 4))
mlog validation_R1R2_line_counts "PASS identical ($L1 == $L2 lines)"
mlog step3_out_read_pairs "$P1 (pairs)"
mlog step3_out_total_mates "$((P1 + P2)) (individual reads/mates)"

TOTREC=$($SAMTOOLS view -c -F 0x900 human_phix.sorted.bam)
mlog bam_primary_records "$TOTREC"
PP=$(grep 'properly paired' human_phix.sorted.flagstat.txt | head -1)
mlog flagstat_properly_paired "$PP"
MAPPED=$(grep -m1 ' mapped (' human_phix.sorted.flagstat.txt || true)
mlog flagstat_mapped "$MAPPED"

# vendor 124,357,508 is sanity reference only (v17 req.5) -- never a gate
mlog vendor_nonhost_reference "124357508 (individual reads/mates) -- sanity reference only, NOT a reproduction target"
mlog vendor_reference_delta "step3 retained $((P1 + P2)) (mates) vs vendor non-host reference 124357508"

{ echo -e "stage\tread_pairs\ttotal_reads_mates"
  echo -e "Post strict human/PhiX decontamination\t$P1\t$((P1 + P2))"
} > "$D/step3_counts.tsv"

mlog run_finished "$(date -u +%FT%TZ)"
echo "[step3] DONE — $P1 (pairs) / $((P1 + P2)) (mates) retained"
