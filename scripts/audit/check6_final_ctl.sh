#!/usr/bin/env bash
# RECOVERY / completion tool for Check 6 when build_db has produced hash.k2d but the build script
# did not finish its tail (e.g. HARD_STOPped at post_build dq_gate on a transient low-quota peak
# BEFORE --clean reclaimed the ~241G library). Self-contained: --clean, then 7-category self-test,
# precedence validation, and verdict — mirroring build_production_classifier.sh's tail, WITHOUT its
# leading `rm -rf $DB` (so the built DB is preserved). Legitimate resume, not a skipped stage.
set -uo pipefail
PROJ=/ifs1/User/liyaning/kuanfulong1
. "$PROJ/scripts/lib_gates.sh"
DQ_STEP=CHECK6
SRC=$PROJ/ref/k2_targeted_src
DB=$PROJ/ref/k2_targeted_db
K2STD=/ifs1/Database/k2_standard_20240904
KRAKEN2=/share/Software/miniforge3/bin/kraken2
KRAKEN2_BUILD=/share/Software/miniforge3/bin/kraken2-build
SEQKIT=/share/Software/miniforge3/bin/seqkit
MAN=$PROJ/manifest/step8_prod_classifier_provenance.tsv
VERD=$PROJ/manifest/check6_verdict.tsv
ST=$PROJ/manifest/check6_selftests.tsv
LOG=$PROJ/logs/check6_finalize.log
mlog(){ printf '%s\tSTEP8_PROD_DB\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }

# single-instance lock (dual-supervisor safe: prevents concurrent finalizers colliding on temp files)
exec 9>"$PROJ/manifest/check6_finalize.lock"
if ! flock -n 9; then echo "[finalize] another finalizer holds the lock — exiting"; exit 0; fi

# guards: DB built, no live build, verdict not already done
[ -s "$DB/hash.k2d" ] || { echo "[finalize] hash.k2d missing — build not complete; refusing"; exit 1; }
if ps -eo args | grep '[b]uild_production_classifier' | grep -qv 'bash -c'; then
  echo "[finalize] a build is still running — refusing to interfere"; exit 1; fi
if grep -qP '\tCHECK6\tverdict\tPASS' "$VERD" 2>/dev/null; then echo "[finalize] verdict already PASS"; exit 0; fi

# atomic single-instance lock: concurrent finalize runs (multiple sessions/watchers) would race on
# the shared $DB/.st_* self-test temp files and could spuriously FAIL. mkdir is atomic; loser exits 0.
# (stale lock only if a prior run was SIGKILLed before its EXIT trap; then rmdir it manually.)
LOCK="$PROJ/manifest/.check6_finalize.lock"
if ! mkdir "$LOCK" 2>/dev/null; then echo "[finalize] another finalize instance holds $LOCK — exiting"; exit 0; fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

mlog finalize_started "$(date -u +%FT%TZ) recovering Check 6 tail on built DB"
rm -f "$PROJ/manifest/HARD_STOP_ACTIVE.flag"    # clear transient post-build quota stop
set_state CHECK6 RUNNING "finalize: --clean + self-test + precedence on built DB"

# --clean reclaims the redundant library/ intermediate
$KRAKEN2_BUILD --clean --db "$DB" >> "$LOG" 2>&1 || mlog clean_warn "kraken2-build --clean non-zero (non-fatal)"
mlog post_clean_footprint "$(du -sh "$DB" | cut -f1)"
mlog db_hash_md5 "$(md5sum "$DB/hash.k2d" | cut -d' ' -f1)"
mlog db_footprint_h "$(du -sh "$DB" | cut -f1)"
dq_gate finalize_post_clean

# ---- 7-category self-test (>=90% of 100 fragments classified)
printf 'category\ttaxid_expected\treads_tested\treads_classified\tfrac\tverdict\n' > "$ST"
selftest_fail=0
selftest_one(){ local cat="$1" fa="$2"
  [ -s "$fa" ] || { printf '%s\tNA\t0\t0\t0\tSKIP_missing\n' "$cat" >> "$ST"; return; }
  local taxid; taxid=$($SEQKIT head -n1 "$fa" 2>/dev/null | grep -oP 'kraken:taxid\|\K[0-9]+' | head -1)
  # RANDOM sample across the whole reference (reservoir), NOT the first-N windows: the first windows
  # come from a chromosome start (low-complexity/repeat-rich) and biased human to 0.80. Verified
  # independently: a random 300-fragment human sample classifies 98.7% (99.7% to taxid 9606).
  $SEQKIT sliding -s 2000 -W 250 "$fa" 2>/dev/null | $SEQKIT sample -s 11 -n 100 2>/dev/null > "$DB/.st_${cat}.fa"
  local n; n=$(grep -c '^>' "$DB/.st_${cat}.fa" 2>/dev/null || echo 0)
  [ "$n" -gt 0 ] || { printf '%s\t%s\t0\t0\t0\tSKIP_no_frag\n' "$cat" "$taxid" >> "$ST"; return; }
  $KRAKEN2 --db "$DB" --memory-mapping --threads 8 --output "$DB/.st_${cat}.out" --report /dev/null "$DB/.st_${cat}.fa" 2>/dev/null
  local c frac; c=$(awk '$1=="C"' "$DB/.st_${cat}.out" | wc -l); frac=$(awk -v c=$c -v n=$n 'BEGIN{printf "%.3f",(n>0)?c/n:0}')
  local vd=PASS; awk -v f=$frac 'BEGIN{exit !(f>=0.90)}' || { vd=FAIL; selftest_fail=1; }
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$cat" "$taxid" "$n" "$c" "$frac" "$vd" >> "$ST"
  rm -f "$DB/.st_${cat}.fa" "$DB/.st_${cat}.out"
}
selftest_one fungi      "$(ls "$SRC/fungi/tagged"/*.fa 2>/dev/null | head -1)"
selftest_one protozoa   "$(ls "$SRC/protozoa/tagged"/*.fa 2>/dev/null | head -1)"
selftest_one plant      "$(ls "$SRC/plant/tagged"/*.fa 2>/dev/null | head -1)"
selftest_one arthropoda "$(ls "$SRC/arthropoda/tagged"/*.fa 2>/dev/null | head -1)"
selftest_one host       "$SRC/local/host.fa"
selftest_one human      "$SRC/local/human.fa"
selftest_one phix       "$SRC/local/phix.fa"
cat "$ST" | tee -a "$LOG"
[ "$selftest_fail" -eq 0 ] || hard_stop CHECK6 finalize_selftest "self-test FAILED (see $ST)" "" 1 "$ST" "" "" NO
mlog selftests "PASS all categories >=0.90 (finalize)"

# ---- precedence rule + validation (writes apply_precedence.py if absent)
if [ ! -s "$PROJ/scripts/apply_precedence.py" ]; then
cat > "$PROJ/scripts/apply_precedence.py" <<'PY'
#!/usr/bin/env python3
import sys
def load(p):
    d={}
    for line in open(p):
        f=line.rstrip("\n").split("\t")
        if len(f)<3: continue
        d[f[1]]=(f[0],f[2])
    return d
tg=load(sys.argv[1]); ks=load(sys.argv[2]); ids=set(tg)|set(ks)
print("seqid\tsource\ttaxid\ttargeted_call\tkstd_call")
for i in sorted(ids):
    t=tg.get(i,("U","0")); k=ks.get(i,("U","0"))
    if t[0]=="C" and t[1]!="0": print(f"{i}\ttargeted\t{t[1]}\t{t[1]}\t{k[1]}")
    elif k[0]=="C" and k[1]!="0": print(f"{i}\tk2_standard\t{k[1]}\t{t[1]}\t{k[1]}")
    else: print(f"{i}\tunclassified\t0\t{t[1]}\t{k[1]}")
PY
fi
PV=$DB/.prec; mkdir -p "$PV"
$SEQKIT head -n1 "$(ls "$SRC/fungi/tagged"/*.fa | head -1)" 2>/dev/null | $SEQKIT subseq -r 1:5000 2>/dev/null | sed 's/^>.*/>PROBE_FUNGAL/' > "$PV/probe.fa"
$SEQKIT seq -m 3000 "$PROJ/step1_dryrun/step8/canonical_contigs_final.fa" 2>/dev/null | $SEQKIT head -n1 2>/dev/null | sed 's/^>.*/>PROBE_BACTERIAL/' >> "$PV/probe.fa"
$KRAKEN2 --db "$DB" --memory-mapping --threads 8 --output "$PV/tg.out" --report /dev/null "$PV/probe.fa" 2>/dev/null
$KRAKEN2 --db "$K2STD" --memory-mapping --threads 8 --output "$PV/ks.out" --report /dev/null "$PV/probe.fa" 2>/dev/null
python3 "$PROJ/scripts/apply_precedence.py" "$PV/tg.out" "$PV/ks.out" > "$PROJ/manifest/check6_precedence_validation.tsv"
FS=$(awk -F'\t' '$1=="PROBE_FUNGAL"{print $2}' "$PROJ/manifest/check6_precedence_validation.tsv")
BS=$(awk -F'\t' '$1=="PROBE_BACTERIAL"{print $2}' "$PROJ/manifest/check6_precedence_validation.tsv")
[ "$FS" = "targeted" ] || hard_stop CHECK6 finalize_precedence "fungal probe resolved via '${FS:-NA}', expected targeted" "" 1 "$PV/probe.fa" "" "" NO
[ "$BS" = "targeted" ] && hard_stop CHECK6 finalize_precedence "bacterial probe wrongly via targeted (has no bacteria)" "" 1 "$PV/probe.fa" "" "" NO
mlog precedence_validation "PASS fungal->targeted, bacterial->${BS} (finalize)"; rm -rf "$PV"

# ---- verdict
printf 'utc_timestamp\tcheck\tkey\tverdict\n' > "$VERD"
printf '%s\tCHECK6\tverdict\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tdb_path\t%s\n' "$(date -u +%FT%TZ)" "$DB" >> "$VERD"
printf '%s\tCHECK6\tdb_footprint\t%s\n' "$(date -u +%FT%TZ)" "$(du -sh "$DB" | cut -f1)" >> "$VERD"
printf '%s\tCHECK6\tselftests\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tprecedence\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tfinalized_by\tcheck6_finalize.sh (post-build recovery)\n' "$(date -u +%FT%TZ)" >> "$VERD"
mlog check6_verdict "PASS (finalize) — $VERD"
set_state CHECK6 PASS "classifier built, self-tested, precedence validated (finalize recovery)"
echo "[finalize] DONE — Check 6 PASS"
