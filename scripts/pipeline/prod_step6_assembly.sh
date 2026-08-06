#!/usr/bin/env bash
# v17 STEP 6 — Assembly. MEGAHIT on reads.host_depleted.*, k-mer 27-127.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
MEGAHIT_ENV=/ifs1/User/liyaning/.conda/envs/lyn_env
MEGAHIT=$MEGAHIT_ENV/bin/megahit
PIGZ=/share/Software/miniforge3/bin/pigz
D=$PROJ/production/step6
S5=$PROJ/production/step5
MAN=$PROJ/manifest/provenance_master.tsv
mkdir -p "$D"
# Check 7: prepend env bin so MEGAHIT resolves megahit_core / helpers from its own env
export PATH="$MEGAHIT_ENV/bin:$PATH"

mlog(){ printf '%s\tSTEP6\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }
die(){ echo "[step6] FATAL: $*" >&2; mlog FAILURE "$*"; exit 1; }

R1=$S5/reads.host_depleted.R1.fq.gz
R2=$S5/reads.host_depleted.R2.fq.gz
[ -s "$R1" ] && [ -s "$R2" ] || die "missing Step 5 output"

mlog run_started "$(date -u +%FT%TZ)"
mlog tool_megahit_version "$($MEGAHIT --version 2>&1 | head -1)"
mlog tool_megahit_path "$MEGAHIT"
mlog check7_path_prepend "$MEGAHIT_ENV/bin prepended to PATH"
mlog log_path "$PROJ/logs/step6_run.log"

# v17 req.6 — exact paths and read-pair counts recorded BEFORE submission
P1=$($PIGZ -dc "$R1" | awk 'END{print NR/4}')
P2=$($PIGZ -dc "$R2" | awk 'END{print NR/4}')
[ "$P1" -eq "$P2" ] || die "Step 5 R1/R2 pair mismatch: $P1 vs $P2"
mlog input_R1_path "$R1"
mlog input_R2_path "$R2"
mlog input_R1_md5 "$(md5sum "$R1" | cut -d' ' -f1)"
mlog input_R2_md5 "$(md5sum "$R2" | cut -d' ' -f1)"
mlog input_read_pairs "$P1 (pairs)"
mlog input_total_mates "$((P1 + P2)) (individual reads/mates)"

# MEGAHIT exposes no RNG seed option; determinism derives from fixed inputs + fixed params.
mlog seed_note "MEGAHIT provides no --seed option; determinism from fixed inputs and fixed k-mer parameters only"

cd "$D"
rm -rf megahit_out
CMD="$MEGAHIT -1 $R1 -2 $R2 -o megahit_out --k-min 27 --k-max 127 --k-step 10 -t 32"
mlog cmd_megahit "$CMD"
echo "[step6] MEGAHIT assembling (long) ..."
$MEGAHIT -1 "$R1" -2 "$R2" -o megahit_out \
  --k-min 27 --k-max 127 --k-step 10 -t 32 \
  > "$PROJ/logs/megahit_step6.log" 2>&1 || die "MEGAHIT exited non-zero (see logs/megahit_step6.log)"

[ -s megahit_out/final.contigs.fa ] || die "final.contigs.fa missing or empty"
cp megahit_out/final.contigs.fa final.contigs.fa

# v17 requires: final.contigs.fa + full log + opts.txt + checkpoints.txt
cp megahit_out/log "$PROJ/logs/megahit_step6_full.log" 2>/dev/null || true
for f in opts.txt options.json checkpoints.txt; do
  [ -f "megahit_out/$f" ] && { cp "megahit_out/$f" "$D/$f"; mlog "artifact_$f" "$D/$f"; }
done
[ -f "$D/opts.txt" ] || [ -f "$D/options.json" ] || mlog opts_note "MEGAHIT v1.2.9 writes options.json (not opts.txt); captured whichever exists"
[ -f "$D/checkpoints.txt" ] || mlog checkpoints_note "checkpoints.txt not emitted by this MEGAHIT build; megahit_out/log retained as full log"

NCTG=$(grep -c '^>' final.contigs.fa)
mlog output_final_contigs "$D/final.contigs.fa"
mlog output_final_contigs_md5 "$(md5sum final.contigs.fa | cut -d' ' -f1)"
mlog output_contig_count "$NCTG"
mlog run_finished "$(date -u +%FT%TZ)"
echo "[step6] DONE — $NCTG contigs"
