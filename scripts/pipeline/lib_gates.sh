#!/usr/bin/env bash
# v19 shared gate library. Source this: . lib_gates.sh
# Provides: dq_gate, hard_stop, set_state, pass_exists, require_check, log_master
# All thresholds are v19-exact and never hardcoded to a mutable GB figure where a ratio is specified.

PROJ=/ifs1/User/liyaning/kuanfulong1
MAN=$PROJ/manifest/provenance_master.tsv
STATE=$PROJ/manifest/pipeline_state.tsv
DQLOG=$PROJ/manifest/disk_quota_monitor.tsv
HOME_D=/ifs1/User/liyaning

# v19 disk/quota HARD_STOP thresholds
PHYS_FREE_MIN_BYTES=1099511627776     # 1.0 TB
PHYS_UTIL_MAX_PCT=97                   # >=97%
INODE_FREE_MIN_PCT=5                    # <5% free
# quota: remaining < 10% of limit OR < 100GB, whichever is MORE restrictive (=stops earlier)
QUOTA_REMAIN_MIN_PCT=10
QUOTA_REMAIN_MIN_KB=104857600          # 100 GB in KB

mkdir -p "$PROJ/manifest" "$PROJ/logs"
[ -s "$MAN" ]   || printf 'utc_timestamp\tstep\tkey\tvalue\n' > "$MAN"
[ -s "$DQLOG" ] || printf 'utc_timestamp\tcontext\tquota_used_kb\tquota_limit_kb\tquota_remain_kb\tquota_remain_pct\tphys_free_bytes\tphys_used_pct\tinode_used_pct\tverdict\n' > "$DQLOG"

log_master(){ printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "${1:-GLOBAL}" "$2" "$3" >> "$MAN"; }

# ---- pipeline_state.tsv: step<TAB>name<TAB>status<TAB>started_utc<TAB>ended_utc<TAB>note
set_state(){
  local step="$1" status="$2" note="${3:-}" now; now=$(date -u +%FT%TZ)
  local tmp="$STATE.tmp.$$"
  awk -F'\t' -v s="$step" -v st="$status" -v nt="$note" -v now="$now" 'BEGIN{OFS="\t"}
    NR==1{print;next}
    $1==s{
      started=$4; ended=$5
      if(st=="RUNNING" && (started==""||started=="-")) started=now
      if(st=="PASS"||st=="FAIL"||st=="HARD_STOP"||st=="WAITING_FOR_USER_REVIEW") ended=now
      print $1,$2,st,started,ended,nt; found=1; next
    }
    {print}
    END{}' "$STATE" > "$tmp" && mv -f "$tmp" "$STATE"
  log_master "STATE" "step${step}" "$status${note:+ — $note}"
}

# ---- disk + quota gate. Returns 0 if safe; calls hard_stop (exits) if breached.
dq_gate(){
  local ctx="${1:-checkpoint}"
  local qline; qline=$(quota 2>/dev/null | awk '/\/dev\//{print $2, $4}')
  local qused_kb qlimit_kb; qused_kb=$(echo "$qline" | awk '{print $1}'); qlimit_kb=$(echo "$qline" | awk '{print $2}')
  [ -z "$qused_kb" ] && qused_kb=0; [ -z "$qlimit_kb" ] && qlimit_kb=0
  local qremain_kb=$(( qlimit_kb - qused_kb ))
  local qremain_pct=100; [ "$qlimit_kb" -gt 0 ] && qremain_pct=$(( qremain_kb * 100 / qlimit_kb ))
  local phys_free_b phys_used_pct inode_used_pct
  phys_free_b=$(df -B1 "$HOME_D" | tail -1 | awk '{print $4}')
  phys_used_pct=$(df "$HOME_D" | tail -1 | awk '{gsub("%","",$5); print $5}')
  inode_used_pct=$(df -i "$HOME_D" | tail -1 | awk '{gsub("%","",$5); print $5}')
  local inode_free_pct=$(( 100 - inode_used_pct ))

  local verdict="OK" reason=""
  # quota: more-restrictive of (10% of limit) and (100GB)
  local qpct_kb=$(( qlimit_kb / 10 ))
  local q_thresh_kb=$qpct_kb; [ "$QUOTA_REMAIN_MIN_KB" -gt "$q_thresh_kb" ] && q_thresh_kb=$QUOTA_REMAIN_MIN_KB
  if [ "$qremain_kb" -lt "$q_thresh_kb" ]; then verdict="HARD_STOP"; reason="quota remaining ${qremain_kb}KB < threshold ${q_thresh_kb}KB (10%-of-limit or 100GB, more restrictive)"; fi
  if [ "$phys_free_b" -lt "$PHYS_FREE_MIN_BYTES" ]; then verdict="HARD_STOP"; reason="physical free ${phys_free_b}B < 1.0TB"; fi
  if [ "$phys_used_pct" -ge "$PHYS_UTIL_MAX_PCT" ]; then verdict="HARD_STOP"; reason="physical utilization ${phys_used_pct}% >= 97%"; fi
  if [ "$inode_free_pct" -lt "$INODE_FREE_MIN_PCT" ]; then verdict="HARD_STOP"; reason="free inodes ${inode_free_pct}% < 5%"; fi

  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$ctx" \
    "$qused_kb" "$qlimit_kb" "$qremain_kb" "$qremain_pct" "$phys_free_b" "$phys_used_pct" "$inode_used_pct" "$verdict" >> "$DQLOG"

  if [ "$verdict" = "HARD_STOP" ]; then
    hard_stop "${DQ_STEP:-NA}" "disk_quota_gate:$ctx" "$reason" "dq_gate $ctx" "0" "" "" "" "NO"
  fi
  return 0
}

# ---- HARD_STOP: write full v19 incident file, mark state, freeze.
hard_stop(){
  local step="$1" subtask="$2" reason="$3" failed_cmd="${4:-}" exit_code="${5:-}" \
        input_files="${6:-}" expected_out="${7:-}" existing_out="${8:-}" resume_safe="${9:-NO}"
  local ts; ts=$(date -u +%Y%m%dT%H%M%SZ)
  local F="$PROJ/manifest/HARD_STOP_${ts}.tsv"
  local qline; qline=$(quota 2>/dev/null | awk '/\/dev\//{print $2" "$4}')
  { printf 'field\tvalue\n'
    printf 'timestamp_utc\t%s\n' "$(date -u +%FT%TZ)"
    printf 'current_step\t%s\n' "$step"
    printf 'current_subtask\t%s\n' "$subtask"
    printf 'reason\t%s\n' "$reason"
    printf 'failed_command\t%s\n' "$failed_cmd"
    printf 'exit_code\t%s\n' "$exit_code"
    printf 'working_directory\t%s\n' "$(pwd)"
    printf 'input_files\t%s\n' "$input_files"
    printf 'expected_outputs\t%s\n' "$expected_out"
    printf 'existing_outputs\t%s\n' "$existing_out"
    printf 'disk_free\t%s\n' "$(df -h "$HOME_D" | tail -1 | awk '{print $4}')"
    printf 'disk_usage\t%s\n' "$(df -h "$HOME_D" | tail -1 | awk '{print $5}')"
    printf 'inode_free_pct\t%s\n' "$(( 100 - $(df -i "$HOME_D" | tail -1 | awk '{gsub("%","",$5);print $5}') ))"
    printf 'quota_used_limit_kb\t%s\n' "$qline"
    printf 'last_successful_checkpoint\t%s\n' "$(awk -F'\t' '$3=="PASS"{last=$1" step"$1_x; l=$0} END{print l}' "$STATE" 2>/dev/null | cut -f1-2 | tr '\t' ' ')"
    printf 'resume_instruction\t%s\n' "Inspect this file; fix root cause; do NOT adjust thresholds, substitute tools, trim DBs, skip stages, or delete reanalysis intermediates. Re-run the failed step only after root cause resolved."
    printf 'log_path\t%s\n' "${LOG_PATH:-$PROJ/logs}"
    printf 'whether_resume_is_safe\t%s\n' "$resume_safe"
  } > "$F"
  set_state "$step" HARD_STOP "$subtask: $reason (see $(basename "$F"))"
  log_master "HARD_STOP" "step${step}" "$reason -> $(basename "$F")"
  echo "############ HARD_STOP ############" >&2
  echo "step=$step subtask=$subtask" >&2
  echo "reason: $reason" >&2
  echo "incident: $F" >&2
  echo "###################################" >&2
  touch "$PROJ/manifest/HARD_STOP_ACTIVE.flag"
  exit 1
}

# ---- manifest-record-based gate checks (v19: judge by manifest PASS, not SOP label)
pass_exists(){ # file, pattern
  grep -qP "$2" "$1" 2>/dev/null
}
# require a Check7 PASS row for a named tool in the check7 manifest
require_check7(){ # tool
  local f="$PROJ/manifest/check7_tool_verification.tsv"
  grep -P "\t$1\t" "$f" 2>/dev/null | grep -qP "\tPASS\t" \
    || hard_stop "${DQ_STEP:-NA}" "check7:$1" "no Check 7 PASS record in manifest for tool '$1' (SOP label is NOT sufficient)" "require_check7 $1" 1 "$f" "" "" "NO"
}
# require Check6 classifier completion
require_check6(){
  local f="$PROJ/manifest/check6_verdict.tsv"
  grep -qP '\tCHECK6\tverdict\tPASS' "$f" 2>/dev/null \
    || hard_stop "8" "check6_gate" "Check 6 has no PASS verdict in manifest ($f); production Step 8 is locked" "require_check6" 1 "$f" "" "" "NO"
}
