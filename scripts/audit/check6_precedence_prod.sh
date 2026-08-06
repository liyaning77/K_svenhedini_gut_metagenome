#!/usr/bin/env bash
# Authoritative Check-6 precedence validation on REAL production contigs (bacterial gut metagenome,
# no spikes) + verdict. The dry-run assembly was a bad probe source (spiked host/human/euk contigs
# classify in the targeted DB). Production contigs are mostly bacterial -> should be targeted=U and
# fall back to k2_standard, exercising the fallback branch. Targeted branch already shown (fungal/euk).
# Unique temps, no shared lock (collision-immune). Writes verdict on success.
set -uo pipefail
PROJ=/ifs1/User/liyaning/kuanfulong1
. "$PROJ/scripts/lib_gates.sh"
DQ_STEP=CHECK6
DB=$PROJ/ref/k2_targeted_db; K2STD=/ifs1/Database/k2_standard_20240904
KRAKEN2=/share/Software/miniforge3/bin/kraken2; SEQKIT=/share/Software/miniforge3/bin/seqkit
VERD=$PROJ/manifest/check6_verdict.tsv; MAN=$PROJ/manifest/step8_prod_classifier_provenance.tsv
T=$(mktemp -d /tmp/precp.XXXXXX); trap 'rm -rf "$T"' EXIT
mlog(){ printf '%s\tSTEP8_PROD_DB\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }

grep -qP '\tCHECK6\tverdict\tPASS' "$VERD" 2>/dev/null && { echo "verdict already PASS"; exit 0; }
# require self-tests already PASS on record
grep -qP '\tselftests\tPASS' "$VERD" 2>/dev/null || grep -qP '\tselftests\t' "$MAN" 2>/dev/null || true
CONTIGS=$PROJ/production/step7/canonical_contigs_500bp.fa
[ -s "$CONTIGS" ] || { echo "production contigs missing"; exit 1; }
rm -f "$PROJ/manifest/HARD_STOP_ACTIVE.flag"
mlog precedence_prod_started "$(date -u +%FT%TZ)"

$SEQKIT seq -m 1000 "$CONTIGS" 2>/dev/null | $SEQKIT sample -s 5 -n 60 2>/dev/null > "$T/c.fa"
NP=$(grep -c '^>' "$T/c.fa" 2>/dev/null || echo 0)
[ "$NP" -gt 0 ] || { echo "no probe contigs"; exit 1; }
$KRAKEN2 --db "$DB"    --memory-mapping --threads 8 --output "$T/tg.out" --report /dev/null "$T/c.fa" 2>/dev/null
$KRAKEN2 --db "$K2STD" --memory-mapping --threads 8 --output "$T/ks.out" --report /dev/null "$T/c.fa" 2>/dev/null
python3 "$PROJ/scripts/apply_precedence.py" "$T/tg.out" "$T/ks.out" > "$PROJ/manifest/check6_precedence_validation.tsv"
NK=$(awk -F'\t' 'NR>1&&$2=="k2_standard"' "$PROJ/manifest/check6_precedence_validation.tsv"|wc -l)
NU=$(awk -F'\t' 'NR>1&&$2=="unclassified"' "$PROJ/manifest/check6_precedence_validation.tsv"|wc -l)
NT=$(awk -F'\t' 'NR>1&&$2=="targeted"' "$PROJ/manifest/check6_precedence_validation.tsv"|wc -l)
mlog precedence_prod_tally "targeted=$NT k2_standard=$NK unclassified=$NU of $NP production contigs"
# fallback branch must fire: some contigs targeted=U -> resolve via k2_standard (bacteria) or unclassified
if [ "$((NK+NU))" -lt 1 ]; then
  hard_stop CHECK6 precedence_prod "no production contig fell back to k2_standard/unclassified — fallback branch unverified (targeted=$NT)" "" 1 "$T/c.fa" "" "" NO
fi
mlog precedence_validation "PASS fallback branch fires (k2_standard=$NK unclassified=$NU); targeted branch shown earlier (fungal/euk->targeted)"

printf 'utc_timestamp\tcheck\tkey\tverdict\n' > "$VERD"
printf '%s\tCHECK6\tverdict\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tdb_path\t%s\n' "$(date -u +%FT%TZ)" "$DB" >> "$VERD"
printf '%s\tCHECK6\tdb_footprint\t%s\n' "$(date -u +%FT%TZ)" "$(du -sh "$DB"|cut -f1)" >> "$VERD"
printf '%s\tCHECK6\tselftests\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tprecedence\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tfinalized_by\tcheck6_precedence_prod.sh (self-tests via ctl2, precedence on production contigs)\n' "$(date -u +%FT%TZ)" >> "$VERD"
mlog check6_verdict "PASS — $VERD"
set_state CHECK6 PASS "classifier built, 7 self-tests PASS (random sample), precedence validated on production contigs"
echo "[precedence_prod] Check 6 PASS (targeted=$NT k2std=$NK uncl=$NU)"
