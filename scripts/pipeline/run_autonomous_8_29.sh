#!/usr/bin/env bash
# v19 detached master orchestrator for Steps 8-29. Session-independent (nohup, PPID=1).
# Waits for Step 7 PASS + Check 6 PASS, then runs each step behind dq_gate + state-machine + HARD_STOP.
# Check 7 smoke-tests every new tool before its first production use; HARD_STOP (safe) if not ready.
set -uo pipefail
PROJ=/ifs1/User/liyaning/kuanfulong1
. "$PROJ/scripts/lib_gates.sh"

# --- single-instance lock: refuse to run if another orchestrator holds it (dual-supervisor safe)
LOCK="$PROJ/manifest/orchestrator.lock"
exec 9>"$LOCK"
if ! flock -n 9; then
  echo "[orch] another orchestrator instance holds $LOCK — exiting (no double-run)."; exit 0
fi
echo "pid=$$ host=$(hostname) started=$(date -u +%FT%TZ)" >&9 2>/dev/null || true
# --- readiness gate: never launch a half-built step library
[ -f "$PROJ/manifest/ORCHESTRATOR_READY.flag" ] || { echo "[orch] ORCHESTRATOR_READY.flag absent — step library not certified complete; exiting."; exit 0; }
PROD=$PROJ/production
MAN=$PROJ/manifest/provenance_master.tsv

# tool paths (all verified present earlier; Kaiju DB + barrnap are known-open and gated by Check 7)
KRAKEN2=/share/Software/miniforge3/bin/kraken2
SEQKIT=/share/Software/miniforge3/bin/seqkit
SAMTOOLS=/share/Software/miniforge3/bin/samtools
BOWTIE2=/share/Software/miniforge3/bin/bowtie2
BOWTIE2_BUILD=/share/Software/miniforge3/bin/bowtie2-build
PRODIGAL=/share/Software/miniforge3/bin/prodigal
CDHIT=/ifs1/User/liyaning/.conda/envs/lyn_env/bin/cd-hit
FC=/share/Software/miniforge3/envs/rnaseq/bin/featureCounts
JGI=/share/Software/miniforge3/envs/BASALT/bin/jgi_summarize_bam_contig_depths
METABAT2=/share/Software/miniforge3/envs/BASALT/bin/metabat2
K2TARGET=$PROJ/ref/k2_targeted_db
K2STD=/ifs1/Database/k2_standard_20240904
CANON=$PROD/step8/canonical_contigs_final.fa

sl(){ printf '%s\tORCH_%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" "$3" >> "$MAN"; }

# ---- generic step runner: name, step#, function
run_step(){
  local num="$1" fn="$2"
  # skip if already PASS (revalidate handled inside fn's guard), never recompute silently
  local cur; cur=$(awk -F'\t' -v s="$num" '$1==s{print $3}' "$PROJ/manifest/pipeline_state.tsv")
  if [ "$cur" = "PASS" ]; then echo "[orch] step $num already PASS, skipping"; return 0; fi
  [ -f "$PROJ/manifest/HARD_STOP_ACTIVE.flag" ] && { echo "[orch] HARD_STOP active, refusing to start step $num"; exit 1; }
  DQ_STEP=$num; dq_gate "pre_step_${num}"
  set_state "$num" RUNNING "orchestrator dispatch"
  echo "=========== STEP $num @ $(date -u +%FT%TZ) ==========="
  "$fn"; local rc=$?
  if [ "$rc" -eq 0 ]; then
    set_state "$num" PASS "completed + revalidated"
    DQ_STEP=$num; dq_gate "post_step_${num}"
  elif [ "$rc" -eq 99 ]; then
    # benign: step not yet authored by supervisor. Pause cleanly (RESUMABLE), NO HARD_STOP incident.
    set_state "$num" RESUMABLE "step not yet authored — paused; watcher re-launches when authored"
    echo "[orch] step $num pending authoring; pausing cleanly at $(date -u +%FT%TZ)"
    exit 0
  else
    hard_stop "$num" "orchestrator" "step function returned non-zero without explicit hard_stop" "$fn" "$rc" "" "" "" NO
  fi
}

# ---- Check 7 smoke helper: run a probe, require rc=0 + expected artifact, log PASS row
C7=$PROJ/manifest/check7_tool_verification.tsv
c7_smoke(){ # tool_label  probe_cmd  expected_file
  local tool="$1" probe="$2" expect="$3"
  if grep -P "\t$tool\t" "$C7" 2>/dev/null | grep -qP "\tPASS\t"; then return 0; fi
  echo "[c7] smoke-testing $tool ..."
  bash -c "$probe" > "$PROJ/logs/c7_${tool}.log" 2>&1
  local rc=$?
  if [ $rc -eq 0 ] && { [ -z "$expect" ] || [ -s "$expect" ]; }; then
    printf '%s\t%s\treal_smoke\tPASS\t%s\n' "$(date -u +%FT%TZ)" "$tool" "rc=0 artifact ok" >> "$C7"
    return 0
  fi
  printf '%s\t%s\treal_smoke\tFAIL\trc=%s\n' "$(date -u +%FT%TZ)" "$tool" "$rc" >> "$C7"
  hard_stop "${DQ_STEP:-NA}" "check7:$tool" "Check 7 smoke test FAILED for $tool (rc=$rc)" "$probe" "$rc" "" "$expect" "" NO
}

fastq_dual(){ local f="$1" lbl="$2"; local n; n=$(zcat -f "$f" | awk 'END{print NR/4}'); sl "$DQ_STEP" "count_${lbl}" "$n (records)"; echo "$n"; }

# =========================================================================
# GATE WAIT: Step 7 PASS + Check 6 PASS
# =========================================================================
sl INIT started "$(date -u +%FT%TZ)"
echo "[orch] waiting for Step 7 PASS ..."
while :; do
  s7=$(awk -F'\t' '$1==7{print $3}' "$PROJ/manifest/pipeline_state.tsv")
  [ "$s7" = "PASS" ] && [ -s "$PROD/step7/canonical_contigs_500bp.fa" ] && break
  [ "$s7" = "HARD_STOP" ] || [ "$s7" = "FAIL" ] && { echo "[orch] Step 7 not PASS ($s7); aborting"; exit 1; }
  sleep 60
done
echo "[orch] Step 7 PASS. Waiting for Check 6 PASS ..."
while :; do
  grep -qP '\tCHECK6\tverdict\tPASS' "$PROJ/manifest/check6_verdict.tsv" 2>/dev/null && break
  c6=$(awk -F'\t' '$1=="CHECK6"{print $3}' "$PROJ/manifest/pipeline_state.tsv")
  [ "$c6" = "HARD_STOP" ] || [ "$c6" = "FAIL" ] && { echo "[orch] Check 6 failed ($c6); Step 8 stays locked"; exit 1; }
  sleep 120
done
echo "[orch] Check 6 PASS. Beginning Steps 8-29."
require_check6

# Kick off Kaiju DB build in parallel (v19: after Check 6; Step 20 blocks until ready)
if [ ! -f "$PROJ/manifest/kaiju_db_ready.flag" ]; then
  nohup bash "$PROJ/scripts/build_kaiju_db.sh" > "$PROJ/logs/kaiju_db_build.log" 2>&1 &
  sl INIT kaiju_db_build_launched "pid $!"
fi

# =========================================================================
# STEP 8 — production two-pass screen + precedence + contig disposition
# =========================================================================
step_8(){
  local D=$PROD/step8; mkdir -p "$D"; cd "$D"
  local C500=$PROD/step7/canonical_contigs_500bp.fa
  [ -s "$C500" ] || hard_stop 8 input "missing canonical_contigs_500bp.fa" "" 1 "$C500" "" "" NO
  sl 8 tool_kraken2 "$($KRAKEN2 --version | head -1)"
  sl 8 targeted_db "$K2TARGET"; sl 8 standard_db "$K2STD"
  # two passes
  $KRAKEN2 --db "$K2TARGET" --threads 32 --output tg.out --report tg.report "$C500" 2> k2_targeted.log \
    || hard_stop 8 kraken2_targeted "targeted-DB pass failed" "kraken2 targeted" 1 "$C500" "tg.out" "" NO
  $KRAKEN2 --db "$K2STD" --memory-mapping --threads 32 --output ks.out --report ks.report "$C500" 2> k2_standard.log \
    || hard_stop 8 kraken2_standard "k2_standard pass failed" "kraken2 standard" 1 "$C500" "ks.out" "" NO
  # precedence merge (validated in Check 6)
  python3 "$PROJ/scripts/apply_precedence.py" tg.out ks.out > merged_calls.tsv \
    || hard_stop 8 precedence "apply_precedence failed" "" 1 "tg.out ks.out" "merged_calls.tsv" "" NO
  # disposition per v19 table -> classify each contig, build removal/flag lists
  python3 "$PROJ/scripts/step8_disposition.py" merged_calls.tsv /ifs1/Database/taxonomy/nodes.dmp /ifs1/Database/taxonomy/names.dmp "$C500" "$D" \
    > step8_disposition_summary.tsv 2> step8_disposition.log \
    || hard_stop 8 disposition "step8_disposition.py failed (see step8_disposition.log)" "" 1 "merged_calls.tsv" "canonical_contigs_final.fa" "" NO
  [ -s canonical_contigs_final.fa ] || hard_stop 8 disposition "canonical_contigs_final.fa empty/missing" "" 1 "" "canonical_contigs_final.fa" "" NO
  local nfin; nfin=$(grep -c '^>' canonical_contigs_final.fa)
  [ "$nfin" -gt 0 ] || hard_stop 8 disposition "0 contigs retained" "" 1 "" "" "" NO
  sl 8 canonical_final_contigs "$nfin"
  sl 8 outputs "canonical_contigs_final.fa, removed_or_flagged_eukaryotic_contigs.{fa,tsv}"
  cp step8_disposition_summary.tsv "$PROJ/manifest/step8_disposition_summary.tsv"
}

# Steps 9-29 are authored in step_lib_9_29.sh (sourced) to keep this file readable.
. "$PROJ/scripts/step_lib_9_29.sh"

run_step 8  step_8
run_step 9  step_9
run_step 10 step_10
run_step 11 step_11
run_step 12 step_12
run_step 13 step_13
run_step 14 step_14
run_step 15 step_15
run_step 16 step_16
run_step 17 step_17
# Main assembly->MAG->BGC chain first; supplementary read/contig taxonomy (19,20) deferred so a
# not-yet-ready Kaiju DB (step 20) never blocks binning/MAG/BGC (21-27). v19: Kaiju runs in parallel.
run_step 18 step_18
run_step 21 step_21
run_step 22 step_22
run_step 23 step_23
run_step 24 step_24
run_step 25 step_25
run_step 26 step_26
run_step 19 step_19
run_step 20 step_20
run_step 27 step_27
run_step 27b step_27b
run_step 28 step_28

# =========================================================================
# STEP 29 — manifest freeze + RUN_COMPLETE_SUMMARY, terminal PENDING_USER_REVIEW
# =========================================================================
DQ_STEP=29; dq_gate pre_step_29; set_state 29 RUNNING "manifest freeze"
bash "$PROJ/scripts/step29_freeze_and_summary.sh" || hard_stop 29 freeze "summary generation failed" "" 1 "" "" "" NO
set_state 29 WAITING_FOR_USER_REVIEW "RUN_COMPLETE_PENDING_USER_REVIEW"
sl DONE terminal_state "RUN_COMPLETE_PENDING_USER_REVIEW"
echo "[orch] RUN_COMPLETE_PENDING_USER_REVIEW"
