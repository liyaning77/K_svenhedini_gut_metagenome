#!/usr/bin/env bash
# CHECK 7 (v17) — Tool dependency-resolution verification for every tool used by Steps 2-7.
# "An absolute-path invocation does not guarantee correct internal dependency resolution --
#  a bare rc=0 from a tool that never actually ran its real workload is not a pass."
# Therefore each tool is given a REAL, output-producing workload and its output is asserted.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
MAN=$PROJ/manifest/check7_tool_verification.tsv
OUT=$PROJ/manifest/check7_report.txt
W=$PROJ/production/check7_workdir
rm -rf "$W"; mkdir -p "$W" "$PROJ/manifest" "$PROJ/production"

BWA=/share/Software/miniforge3/bin/bwa-mem2
SAMTOOLS=/share/Software/miniforge3/bin/samtools
SEQKIT=/share/Software/miniforge3/bin/seqkit
SEQTK=/share/Software/miniforge3/bin/seqtk
PIGZ=/share/Software/miniforge3/bin/pigz
KRAKEN2=/share/Software/miniforge3/bin/kraken2
MEGAHIT_ENV=/ifs1/User/liyaning/.conda/envs/lyn_env
MEGAHIT=$MEGAHIT_ENV/bin/megahit
QUAST_ENV=/share/Software/miniforge3/envs/quast
QUAST_PY=$QUAST_ENV/bin/python
QUAST_SCRIPT=$QUAST_ENV/opt/quast-5.2.0/quast.py
K2STD=/ifs1/Database/k2_standard_20240904

printf 'utc_timestamp\ttool\tcheck\tresult\tdetail\n' > "$MAN"
tlog(){ printf '%s\t%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" "$3" "$4" >> "$MAN"; }
FAILED=0
fail(){ echo "  -> FAIL: $*"; tlog "$1" "$2" FAIL "$3"; FAILED=1; }
pass(){ echo "  -> PASS: $3"; tlog "$1" "$2" PASS "$3"; }

exec > >(tee "$OUT") 2>&1
echo "=== CHECK 7 (v17) — tool dependency-resolution verification, Steps 2-7 ==="
echo "generated_utc: $(date -u +%FT%TZ)   host: $(hostname)"
echo

# ---------------------------------------------------------------- tiny real inputs
cd "$W"
$SEQTK sample -s7 "$PROJ/step1_dryrun/step5/reads.host_depleted.R1.fq.gz" 2000 | $PIGZ > t.R1.fq.gz
$SEQTK sample -s7 "$PROJ/step1_dryrun/step5/reads.host_depleted.R2.fq.gz" 2000 | $PIGZ > t.R2.fq.gz
$SEQKIT head -n 200 "$PROJ/step1_dryrun/step7/canonical_contigs_500bp.fa" > tiny_ref.fa 2>/dev/null
[ -s t.R1.fq.gz ] && [ -s tiny_ref.fa ] || { echo "FATAL: could not build smoke inputs"; exit 1; }

echo "--- [1] seqtk / pigz / seqkit (ELF, no PATH deps) ---"
N=$(zcat t.R1.fq.gz | awk 'END{print NR/4}')
[ "$N" -eq 2000 ] && pass seqtk_pigz real_subsample "2000 records round-tripped" || fail seqtk_pigz real_subsample "got $N records"
$SEQKIT stats -T tiny_ref.fa > seqkit_stats.tsv
[ -s seqkit_stats.tsv ] && pass seqkit real_stats "$(awk 'NR==2{print $4" seqs"}' seqkit_stats.tsv)" || fail seqkit real_stats "no output"
tlog seqkit version INFO "$($SEQKIT version | head -1)"

echo
echo "--- [2] bwa-mem2: real index + real alignment producing SAM records ---"
$BWA index tiny_ref.fa > bwa_index.log 2>&1
$BWA mem -t 4 tiny_ref.fa t.R1.fq.gz t.R2.fq.gz > smoke.sam 2> bwa_mem.log
SAMREC=$(grep -vc '^@' smoke.sam || true)
[ "$SAMREC" -gt 0 ] && pass bwa-mem2 real_alignment "$SAMREC SAM records emitted" || fail bwa-mem2 real_alignment "0 SAM records"
tlog bwa-mem2 version INFO "$($BWA version 2>&1 | tail -1)"

echo
echo "--- [3] samtools: the exact Step3/Step5 chain (sort,index,flagstat,view -f12,collate,fastq) ---"
$SAMTOOLS sort -@ 4 -o s.sorted.bam smoke.sam
$SAMTOOLS index s.sorted.bam
$SAMTOOLS flagstat s.sorted.bam > s.flagstat.txt
$SAMTOOLS view -@ 4 -b -f 12 -F 2304 s.sorted.bam > s.both_unmapped.bam
$SAMTOOLS collate -@ 4 -o s.namecollated.bam s.both_unmapped.bam
$SAMTOOLS fastq -@ 4 -1 s.R1.fq.gz -2 s.R2.fq.gz -0 /dev/null -s /dev/null -n s.namecollated.bam 2> s.fastq.log
for f in s.sorted.bam s.sorted.bam.bai s.flagstat.txt s.both_unmapped.bam s.namecollated.bam s.R1.fq.gz s.R2.fq.gz; do
  [ -e "$f" ] || fail samtools full_chain "missing $f"
done
A=$(zcat s.R1.fq.gz | awk 'END{print NR/4}'); B=$(zcat s.R2.fq.gz | awk 'END{print NR/4}')
[ "$A" -eq "$B" ] && pass samtools full_chain "all 7 artifacts produced; R1==R2 ($A pairs)" || fail samtools full_chain "R1=$A R2=$B"
tlog samtools version INFO "$($SAMTOOLS --version | head -1)"

echo
echo "--- [4] kraken2 against the PRODUCTION Step-4 DB (k2_standard_20240904, real classification) ---"
$SEQTK sample -s9 t.R1.fq.gz 500 > k2_in.fq
$KRAKEN2 --db "$K2STD" --memory-mapping --threads 8 \
  --report k2_smoke.report --output k2_smoke.out k2_in.fq > k2_smoke.log 2>&1
CLASSIFIED=$(awk '$1=="C"' k2_smoke.out | wc -l)
TOTAL=$(awk 'END{print NR}' k2_smoke.out)
[ -s k2_smoke.report ] && [ "$TOTAL" -gt 0 ] \
  && pass kraken2 real_classification "$CLASSIFIED/$TOTAL reads classified against k2_standard (report non-empty)" \
  || fail kraken2 real_classification "empty report or zero reads processed"
tlog kraken2 version INFO "$($KRAKEN2 --version | head -1)"
tlog kraken2 db_path INFO "$K2STD"
tlog kraken2 db_opts_md5 INFO "$(md5sum $K2STD/opts.k2d | cut -d' ' -f1)"

echo
echo "--- [5] MEGAHIT: real assembly producing contigs (env bin prepended per Check 7) ---"
( export PATH="$MEGAHIT_ENV/bin:$PATH"
  rm -rf mh_out
  $MEGAHIT -1 t.R1.fq.gz -2 t.R2.fq.gz -o mh_out --k-min 27 --k-max 77 --k-step 10 -t 8 > megahit_smoke.log 2>&1 ) || true
if [ -s mh_out/final.contigs.fa ]; then
  NC=$(grep -c '^>' mh_out/final.contigs.fa || echo 0)
  pass megahit real_assembly "final.contigs.fa written, $NC contigs"
else
  fail megahit real_assembly "no final.contigs.fa produced"
fi
tlog megahit version INFO "$(PATH=$MEGAHIT_ENV/bin:$PATH $MEGAHIT --version 2>&1 | head -1)"

echo
echo "--- [6] QUAST: env-interpreter invocation must yield NON-EMPTY report.tsv (v17 req. 7) ---"
rm -rf q_out
( export PATH="$QUAST_ENV/bin:$PATH"
  $QUAST_PY $QUAST_SCRIPT -o q_out --threads 4 tiny_ref.fa > quast_smoke.log 2>&1 ) || true
if [ -s q_out/report.tsv ]; then
  NROWS=$(wc -l < q_out/report.tsv)
  pass quast real_report "report.tsv non-empty ($NROWS rows); N50=$(awk -F'\t' '$1=="N50"{print $2}' q_out/report.tsv)"
else
  fail quast real_report "report.tsv missing or empty"
fi
tlog quast version INFO "$(PATH=$QUAST_ENV/bin:$PATH $QUAST_PY $QUAST_SCRIPT --version 2>&1 | grep -i quast | head -1)"
tlog quast invocation INFO "env interpreter $QUAST_PY + env bin on PATH (bin/quast shebang resolves to base py3.13 lacking joblib)"

echo
echo "=============================================================="
if [ "$FAILED" -eq 0 ]; then
  echo " CHECK 7 VERDICT: PASS — all Steps 2-7 tools verified on real workloads"
  tlog CHECK7 verdict PASS "all Steps 2-7 tools produced real output"
else
  echo " CHECK 7 VERDICT: FAIL — see rows above. Steps 2-7 must not run."
  tlog CHECK7 verdict FAIL "one or more tools failed real-workload verification"
fi
echo "=============================================================="
exit "$FAILED"
