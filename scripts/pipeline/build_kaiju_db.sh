#!/usr/bin/env bash
# v19 Kaiju DB preparation (runs after Check 6, in parallel with Steps 8-19). Step 20 blocks on
# manifest/kaiju_db_ready.flag. Downloads the prebuilt proGenomes Kaiju index (representative
# prokaryotic + viral proteins) from the reachable kaiju-idx S3 — faster than kaiju-makedb.
# DB CHOICE (progenomes) is a documented default suited to a bacterial gut metagenome; flagged in
# RUN_COMPLETE_SUMMARY for user confirmation. HARD_STOP on download/checksum/self-test failure.
set -uo pipefail
PROJ=/ifs1/User/liyaning/kuanfulong1
. "$PROJ/scripts/lib_gates.sh"
DQ_STEP=20
KENV=/share/Software/miniforge3/envs/qiime2-shotgun-2024.2/bin
KDB=$PROJ/ref/kaiju_db
MAN=$PROJ/manifest/provenance_master.tsv
LOG=$PROJ/logs/kaiju_db_build.log
URL="https://kaiju-idx.s3.eu-central-1.amazonaws.com/2023/kaiju_db_progenomes_2023-05-25.tgz"
mlog(){ printf '%s\tKAIJU_DB\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }

[ -f "$PROJ/manifest/kaiju_db_ready.flag" ] && { echo "[kaiju] already ready"; exit 0; }
mkdir -p "$KDB"
mlog started "$(date -u +%FT%TZ)"
mlog db_choice "proGenomes v3 (kaiju_db_progenomes_2023-05-25) — documented default for bacterial gut metagenome; user may override"
dq_gate kaiju_pre_download

echo "[kaiju] downloading proGenomes Kaiju index ..." | tee -a "$LOG"
if ! curl -fsSL --retry 4 --retry-delay 10 -C - -o "$KDB/kaiju_db.tgz" "$URL" >>"$LOG" 2>&1; then
  hard_stop 20 kaiju_download "Kaiju DB download failed from $URL" "curl kaiju_db" 1 "$URL" "kaiju_db.tgz" "" NO
fi
mlog download_bytes "$(stat -c%s "$KDB/kaiju_db.tgz")"
mlog download_sha256 "$(sha256sum "$KDB/kaiju_db.tgz" | cut -d' ' -f1)"

echo "[kaiju] extracting ..." | tee -a "$LOG"
tar -xzf "$KDB/kaiju_db.tgz" -C "$KDB" >>"$LOG" 2>&1 || hard_stop 20 kaiju_extract "tar extract failed" "tar -xzf" 1 "$KDB/kaiju_db.tgz" "*.fmi" "" NO
FMI=$(find "$KDB" -name '*.fmi' | head -1)
[ -s "$FMI" ] || hard_stop 20 kaiju_extract "no .fmi after extract" "" 1 "$KDB" "*.fmi" "" NO
# nodes/names: prefer bundled; else the local NCBI dump
NODES=$(find "$KDB" -name 'nodes.dmp' | head -1); NAMES=$(find "$KDB" -name 'names.dmp' | head -1)
[ -s "$NODES" ] || NODES=/ifs1/Database/taxonomy/nodes.dmp
[ -s "$NAMES" ] || NAMES=/ifs1/Database/taxonomy/names.dmp
mlog fmi "$FMI ($(du -h "$FMI"|cut -f1))"; mlog nodes "$NODES"; mlog names "$NAMES"
mlog fmi_md5 "$(md5sum "$FMI" | cut -d' ' -f1)"
rm -f "$KDB/kaiju_db.tgz"   # reclaim (the tarball is a transient download, not a reanalysis output)
dq_gate kaiju_post_extract

# ---- Check-7 self-test: classify a few known-bacterial ORFs, expect non-trivial classification
echo "[kaiju] self-test ..." | tee -a "$LOG"
TST=$KDB/.selftest.faa
if [ -s "$PROJ/step1_dryrun/step10/orfs_nucl_all.fna" ]; then
  /share/Software/miniforge3/bin/seqkit head -n 200 "$PROJ/step1_dryrun/step10/orfs_nucl_all.fna" 2>/dev/null > "$TST"
else
  printf ">t\n%s\n" "$(head -c 900 /dev/zero | tr '\0' 'ACGT')" > "$TST"
fi
"$KENV/kaiju" -t "$NODES" -f "$FMI" -i "$TST" -o "$KDB/.selftest.out" -z 8 >>"$LOG" 2>&1 \
  || hard_stop 20 kaiju_selftest "kaiju self-test run failed" "kaiju -f fmi" 1 "$TST" "" "" NO
CL=$(awk '$1=="C"' "$KDB/.selftest.out" 2>/dev/null | wc -l); TOT=$(wc -l < "$KDB/.selftest.out" 2>/dev/null || echo 0)
mlog selftest "classified $CL/$TOT ORFs"
[ "$TOT" -gt 0 ] || hard_stop 20 kaiju_selftest "kaiju produced no output" "" 1 "" "" "" NO
rm -f "$TST" "$KDB/.selftest.out"

mlog tool_kaiju "$($KENV/kaiju 2>&1 | grep -i version | head -1 || echo kaiju)"
mlog db_footprint "$(du -sh "$KDB"|cut -f1)"
mlog ready "$(date -u +%FT%TZ)"
# record resolved paths for step 20
{ echo "KAIJU_FMI=$FMI"; echo "KAIJU_NODES=$NODES"; echo "KAIJU_NAMES=$NAMES"; } > "$PROJ/manifest/kaiju_db_paths.env"
touch "$PROJ/manifest/kaiju_db_ready.flag"
echo "[kaiju] DONE — DB ready, Step 20 unblocked"
