#!/usr/bin/env bash
# v17 STEP 7 — Assembly QC (structural metrics only) + canonical_contigs_500bp.fa.
# Uses the VALIDATED QUAST invocation (env interpreter + env bin on PATH) per v17 req.7.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
SEQKIT=/share/Software/miniforge3/bin/seqkit
QUAST_ENV=/share/Software/miniforge3/envs/quast
QUAST_PY=$QUAST_ENV/bin/python
QUAST_SCRIPT=$QUAST_ENV/opt/quast-5.2.0/quast.py
D=$PROJ/production/step7
S6=$PROJ/production/step6
MAN=$PROJ/manifest/provenance_master.tsv
mkdir -p "$D"
export PATH="$QUAST_ENV/bin:$PATH"   # Check 7

mlog(){ printf '%s\tSTEP7\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }
die(){ echo "[step7] FATAL: $*" >&2; mlog FAILURE "$*"; exit 1; }

CONTIGS=$S6/final.contigs.fa
[ -s "$CONTIGS" ] || die "missing Step 6 final.contigs.fa"

mlog run_started "$(date -u +%FT%TZ)"
mlog tool_quast_version "$($QUAST_PY $QUAST_SCRIPT --version 2>&1 | grep -i quast | head -1)"
mlog tool_quast_invocation "$QUAST_PY $QUAST_SCRIPT (env interpreter; bin/quast shebang resolves to base py3.13 lacking joblib)"
mlog tool_seqkit_version "$($SEQKIT version | head -1)"
mlog input_contigs "$CONTIGS"
mlog input_contigs_md5 "$(md5sum "$CONTIGS" | cut -d' ' -f1)"
mlog log_path "$PROJ/logs/step7_run.log"

cd "$D"
rm -rf quast_out
CMD="$QUAST_PY $QUAST_SCRIPT -o quast_out --threads 16 $CONTIGS"
mlog cmd_quast "$CMD"
echo "[step7] QUAST ..."
$QUAST_PY $QUAST_SCRIPT -o quast_out --threads 16 "$CONTIGS" \
  > "$PROJ/logs/quast_step7.log" 2>&1 || die "QUAST exited non-zero"

# v17 req.7 — guarantee non-empty report.tsv
[ -s quast_out/report.tsv ] || die "QUAST produced no report.tsv (or it is empty)"
NROWS=$(wc -l < quast_out/report.tsv)
[ "$NROWS" -gt 1 ] || die "QUAST report.tsv has $NROWS row(s)"
cp quast_out/report.tsv "$PROJ/manifest/step7_quast_report.tsv"
mlog quast_report "$D/quast_out/report.tsv"
mlog quast_report_md5 "$(md5sum quast_out/report.tsv | cut -d' ' -f1)"
mlog quast_report_rows "$NROWS"

# per-contig length distribution
$SEQKIT fx2tab -nl "$CONTIGS" 2>/dev/null | awk -F'\t' '{print $1"\t"$2}' > contig_length_distribution.tsv
mlog contig_length_distribution "$D/contig_length_distribution.tsv"

# ---------------------------------------------------------------- >=500bp filter
$SEQKIT seq -m 500 "$CONTIGS" 2>/dev/null > canonical_contigs_500bp.fa
[ -s canonical_contigs_500bp.fa ] || die "canonical_contigs_500bp.fa empty"
mlog output_canonical_500bp "$D/canonical_contigs_500bp.fa"
mlog output_canonical_500bp_md5 "$(md5sum canonical_contigs_500bp.fa | cut -d' ' -f1)"

# ---------------------------------------------------------------- v17 req.8 assembly statistics
q(){ awk -F'\t' -v k="$1" '$1==k{print $2}' quast_out/report.tsv | head -1; }
$SEQKIT stats -a -T "$CONTIGS"                > all_contigs_stats.tsv
$SEQKIT stats -a -T canonical_contigs_500bp.fa > canonical_500bp_stats.tsv

TOTAL_CTG=$(grep -c '^>' "$CONTIGS")
CTG_500=$(grep -c '^>' canonical_contigs_500bp.fa)
TOTAL_LEN=$(awk 'NR==2{print $5}' all_contigs_stats.tsv)
N50=$(awk 'NR==2{print $13}' all_contigs_stats.tsv)
MAXLEN=$(awk 'NR==2{print $8}' all_contigs_stats.tsv)
GC=$(awk 'NR==2{print $NF}' all_contigs_stats.tsv)
LEN500=$(awk 'NR==2{print $5}' canonical_500bp_stats.tsv)
N50_500=$(awk 'NR==2{print $13}' canonical_500bp_stats.tsv)
GC_500=$(awk 'NR==2{print $NF}' canonical_500bp_stats.tsv)

# cross-check the headline numbers against QUAST rather than trusting one source
Q_CTG=$(q "# contigs (>= 0 bp)"); Q_LEN=$(q "Total length (>= 0 bp)"); Q_N50=$(q "N50"); Q_GC=$(q "GC (%)"); Q_MAX=$(q "Largest contig")
[ -n "$Q_CTG" ] && [ "$Q_CTG" -eq "$TOTAL_CTG" ] || die "contig count mismatch: seqkit=$TOTAL_CTG quast=$Q_CTG"
[ -n "$Q_LEN" ] && [ "$Q_LEN" -eq "$TOTAL_LEN" ] || die "total length mismatch: seqkit=$TOTAL_LEN quast=$Q_LEN"
mlog crosscheck_quast_vs_seqkit "PASS contigs=$TOTAL_CTG length=$TOTAL_LEN agree"

mlog assembly_total_contigs "$TOTAL_CTG"
mlog assembly_contigs_ge500bp "$CTG_500"
mlog assembly_total_length_bp "$TOTAL_LEN"
mlog assembly_N50 "$N50 (seqkit) / $Q_N50 (quast)"
mlog assembly_GC_percent "$GC (seqkit) / $Q_GC (quast)"
mlog assembly_max_contig_length "$MAXLEN (seqkit) / $Q_MAX (quast)"
mlog canonical500_total_length_bp "$LEN500"
mlog canonical500_N50 "$N50_500"
mlog canonical500_GC_percent "$GC_500"

{ echo -e "metric\tvalue\tsource"
  echo -e "total_contigs\t$TOTAL_CTG\tseqkit+quast(agree)"
  echo -e "contigs_ge_500bp\t$CTG_500\tseqkit"
  echo -e "total_assembly_length_bp\t$TOTAL_LEN\tseqkit+quast(agree)"
  echo -e "N50\t$Q_N50\tquast"
  echo -e "GC_percent\t$Q_GC\tquast"
  echo -e "max_contig_length_bp\t$Q_MAX\tquast"
  echo -e "canonical_500bp_total_length_bp\t$LEN500\tseqkit"
  echo -e "canonical_500bp_N50\t$N50_500\tseqkit"
  echo -e "canonical_500bp_GC_percent\t$GC_500\tseqkit"
} > "$PROJ/manifest/step7_assembly_statistics.tsv"

echo "[step7] assembly statistics:"; cat "$PROJ/manifest/step7_assembly_statistics.tsv"
mlog assembly_statistics_table "$PROJ/manifest/step7_assembly_statistics.tsv"
mlog run_finished "$(date -u +%FT%TZ)"
echo "[step7] DONE"
echo
echo "=========================================================="
echo " STEPS 2-7 COMPLETE. STEP 8 IS LOCKED PENDING CHECK 6."
echo " Steps 9-29 are locked. No further execution authorised."
echo "=========================================================="
