#!/usr/bin/env bash
# v17 driver — Steps 2 through 7 ONLY. Hard stop on any failure.
# Step 8 is LOCKED pending Check 6. Steps 9-29 are LOCKED. This driver cannot run them.
set -uo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
MAN=$PROJ/manifest/provenance_master.tsv
mlog(){ printf '%s\tDRIVER\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }

mlog driver_started "$(date -u +%FT%TZ)"
mlog authorised_scope "Steps 2-7 only (v17). Step 8 locked pending Check 6; Steps 9-29 locked."

# Check 7 must have passed before any production tool runs (v17 execution rule 5)
if ! grep -qP '^\S+\tCHECK7\tverdict\tPASS' "$PROJ/manifest/check7_tool_verification.tsv" 2>/dev/null; then
  echo "[driver] FATAL: Check 7 has not passed. Refusing to run Steps 2-7." >&2
  mlog ABORT "Check 7 not passed"; exit 1
fi
mlog check7_gate "PASS — verified before Steps 2-7"

run_step(){
  local n="$1" script="$2"
  echo "=========================================================="
  echo "[driver] STEP $n starting: $(date -u +%FT%TZ)"
  echo "=========================================================="
  mlog "step${n}_dispatch" "$script"
  bash "$PROJ/scripts/$script" > "$PROJ/logs/step${n}_run.log" 2>&1
  local rc=$?
  if [ $rc -ne 0 ]; then
    echo "[driver] ############ STEP $n FAILED (rc=$rc) ############" >&2
    echo "[driver] Root cause -- last 25 lines of $PROJ/logs/step${n}_run.log:" >&2
    tail -25 "$PROJ/logs/step${n}_run.log" >&2
    mlog "step${n}_result" "FAIL rc=$rc"
    mlog HARD_STOP "Step $n failed. No downstream step executed. No runtime patch applied."
    exit $rc
  fi
  mlog "step${n}_result" "PASS"
  echo "[driver] STEP $n complete: $(date -u +%FT%TZ)"
  tail -3 "$PROJ/logs/step${n}_run.log"
}

run_step 2 prod_step2_data_intake.sh
run_step 3 prod_step3_human_phix.sh
run_step 4 prod_step4_kraken2_qc.sh
run_step 5 prod_step5_host_depletion.sh
run_step 6 prod_step6_assembly.sh
run_step 7 prod_step7_assembly_qc.sh

mlog driver_finished "$(date -u +%FT%TZ)"
mlog step8_status "LOCKED — Check 6 open (production classifier still building)"
echo "[driver] ALL AUTHORISED STEPS (2-7) COMPLETE."
