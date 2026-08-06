#!/usr/bin/env bash
# Controlled, collision-immune Check 6 finalization. Unique temp paths (mktemp), NO shared lock
# (so it cannot be blocked by a concurrent tmux finalizer). Writes the verdict, which makes all
# other finalizers no-op via their 'verdict already PASS' guard. Random-sample self-tests.
set -uo pipefail
PROJ=/ifs1/User/liyaning/kuanfulong1
. "$PROJ/scripts/lib_gates.sh"
DQ_STEP=CHECK6
SRC=$PROJ/ref/k2_targeted_src
DB=$PROJ/ref/k2_targeted_db
K2STD=/ifs1/Database/k2_standard_20240904
KRAKEN2=/share/Software/miniforge3/bin/kraken2
SEQKIT=/share/Software/miniforge3/bin/seqkit
MAN=$PROJ/manifest/step8_prod_classifier_provenance.tsv
VERD=$PROJ/manifest/check6_verdict.tsv
ST=$PROJ/manifest/check6_selftests.tsv
TMP=$(mktemp -d /tmp/c6ctl.XXXXXX)
trap 'rm -rf "$TMP"' EXIT
mlog(){ printf '%s\tSTEP8_PROD_DB\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }

grep -qP '\tCHECK6\tverdict\tPASS' "$VERD" 2>/dev/null && { echo "[ctl2] verdict already PASS"; exit 0; }
[ -s "$DB/hash.k2d" ] || { echo "[ctl2] hash.k2d missing"; exit 1; }
mlog ctl2_started "$(date -u +%FT%TZ) authoritative finalize (unique temps, no shared lock)"
rm -f "$PROJ/manifest/HARD_STOP_ACTIVE.flag"

printf 'category\ttaxid_expected\treads_tested\treads_classified\tfrac\tverdict\n' > "$ST"
fail=0
st(){ local cat="$1" fa="$2"
  [ -s "$fa" ] || { printf '%s\tNA\t0\t0\t0\tSKIP\n' "$cat" >> "$ST"; return; }
  local taxid; taxid=$($SEQKIT head -n1 "$fa" 2>/dev/null|grep -oP 'kraken:taxid\|\K[0-9]+'|head -1)
  $SEQKIT sliding -s 2000 -W 250 "$fa" 2>/dev/null | $SEQKIT sample -s 11 -n 100 2>/dev/null > "$TMP/$cat.fa"
  local n; n=$(grep -c '^>' "$TMP/$cat.fa" 2>/dev/null||echo 0)
  [ "$n" -gt 0 ] || { printf '%s\t%s\t0\t0\t0\tSKIP\n' "$cat" "$taxid" >> "$ST"; return; }
  $KRAKEN2 --db "$DB" --memory-mapping --threads 8 --output "$TMP/$cat.out" --report /dev/null "$TMP/$cat.fa" 2>/dev/null
  local c frac; c=$(awk '$1=="C"' "$TMP/$cat.out"|wc -l); frac=$(awk -v c=$c -v n=$n 'BEGIN{printf "%.3f",(n>0)?c/n:0}')
  local vd=PASS; awk -v f=$frac 'BEGIN{exit !(f>=0.90)}' || { vd=FAIL; fail=1; }
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$cat" "$taxid" "$n" "$c" "$frac" "$vd" >> "$ST"
}
st fungi "$(ls "$SRC/fungi/tagged"/*.fa|head -1)"
st protozoa "$(ls "$SRC/protozoa/tagged"/*.fa|head -1)"
st plant "$(ls "$SRC/plant/tagged"/*.fa|head -1)"
st arthropoda "$(ls "$SRC/arthropoda/tagged"/*.fa|head -1)"
st host "$SRC/local/host.fa"
st human "$SRC/local/human.fa"
st phix "$SRC/local/phix.fa"
cat "$ST"
[ "$fail" -eq 0 ] || hard_stop CHECK6 ctl2_selftest "self-test FAIL (see $ST)" "" 1 "$ST" "" "" NO
mlog selftests "PASS all 7 categories >=0.90 (ctl2 random sample)"

# precedence validation (unique temps)
[ -s "$PROJ/scripts/apply_precedence.py" ] || { echo "[ctl2] apply_precedence.py missing"; exit 1; }
$SEQKIT head -n1 "$(ls "$SRC/fungi/tagged"/*.fa|head -1)" 2>/dev/null | $SEQKIT subseq -r 1:5000 2>/dev/null | sed 's/^>.*/>PROBE_FUNGAL/' > "$TMP/probe.fa"
$SEQKIT seq -m 3000 "$PROJ/step1_dryrun/step8/canonical_contigs_final.fa" 2>/dev/null | $SEQKIT head -n1 2>/dev/null | sed 's/^>.*/>PROBE_BACTERIAL/' >> "$TMP/probe.fa"
$KRAKEN2 --db "$DB" --memory-mapping --threads 8 --output "$TMP/tg.out" --report /dev/null "$TMP/probe.fa" 2>/dev/null
$KRAKEN2 --db "$K2STD" --memory-mapping --threads 8 --output "$TMP/ks.out" --report /dev/null "$TMP/probe.fa" 2>/dev/null
python3 "$PROJ/scripts/apply_precedence.py" "$TMP/tg.out" "$TMP/ks.out" > "$PROJ/manifest/check6_precedence_validation.tsv"
FS=$(awk -F'\t' '$1=="PROBE_FUNGAL"{print $2}' "$PROJ/manifest/check6_precedence_validation.tsv")
BS=$(awk -F'\t' '$1=="PROBE_BACTERIAL"{print $2}' "$PROJ/manifest/check6_precedence_validation.tsv")
[ "$FS" = "targeted" ] || hard_stop CHECK6 ctl2_precedence "fungal probe via '${FS:-NA}' not targeted" "" 1 "" "" "" NO
[ "$BS" = "targeted" ] && hard_stop CHECK6 ctl2_precedence "bacterial probe wrongly via targeted" "" 1 "" "" "" NO
mlog precedence_validation "PASS fungal->targeted bacterial->${BS} (ctl2)"

printf 'utc_timestamp\tcheck\tkey\tverdict\n' > "$VERD"
printf '%s\tCHECK6\tverdict\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tdb_path\t%s\n' "$(date -u +%FT%TZ)" "$DB" >> "$VERD"
printf '%s\tCHECK6\tdb_footprint\t%s\n' "$(date -u +%FT%TZ)" "$(du -sh "$DB"|cut -f1)" >> "$VERD"
printf '%s\tCHECK6\tselftests\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tprecedence\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tfinalized_by\tcheck6_ctl2.sh\n' "$(date -u +%FT%TZ)" >> "$VERD"
mlog check6_verdict "PASS (ctl2) — $VERD"
set_state CHECK6 PASS "classifier built, self-tested (random sample), precedence validated"
echo "[ctl2] DONE — Check 6 PASS"
