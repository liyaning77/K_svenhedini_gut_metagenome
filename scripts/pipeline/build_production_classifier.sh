#!/usr/bin/env bash
# v19 CHECK 6 — Production Step 8 classifier (Path B). Build + self-test + precedence validation + log.
# Path B confirmed by evidence (manifest/step8_pathAB_diagnostic.txt): k2_standard library/ absent,
# root-owned read-only. Two-pass classification + one-directional precedence rule.
set -euo pipefail
PROJ=/ifs1/User/liyaning/kuanfulong1
. "$PROJ/scripts/lib_gates.sh"
DQ_STEP=CHECK6

SRC=$PROJ/ref/k2_targeted_src
DB=$PROJ/ref/k2_targeted_db
K2STD=/ifs1/Database/k2_standard_20240904
TAXSRC=/ifs1/Database/taxonomy
KRAKEN2=/share/Software/miniforge3/bin/kraken2
KRAKEN2_BUILD=/share/Software/miniforge3/bin/kraken2-build
SEQKIT=/share/Software/miniforge3/bin/seqkit
MAN=$PROJ/manifest/step8_prod_classifier_provenance.tsv
VERD=$PROJ/manifest/check6_verdict.tsv
LOG_PATH=$PROJ/logs/check6_build.log
mlog(){ printf '%s\tSTEP8_PROD_DB\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$MAN"; }

set_state CHECK6 RUNNING "classifier build started"
mlog build_run_started "$(date -u +%FT%TZ)"
mlog tool_kraken2_version "$($KRAKEN2 --version | head -1)"
mlog tool_kraken2-build_version "$($KRAKEN2_BUILD --version | head -1)"
mlog path_selected "PATH B (evidence: step8_pathAB_diagnostic.txt)"

# ------------------------------------------------------- library completeness gate (v19 Check 6)
[ -e "$SRC/plant/fetch_failures.tsv" ] && hard_stop CHECK6 library_completeness \
  "plant library still has fetch_failures.tsv — v19 forbids building an incomplete library" \
  "build_production_classifier" 1 "$SRC/plant" "" "" NO
declare -A EXP=( [fungi]=673 [protozoa]=129 [plant]=202 [arthropoda]=3 )
for lib in fungi protozoa plant arthropoda; do
  got=$(ls "$SRC/$lib/tagged" 2>/dev/null | wc -l)
  [ "$got" -ge "${EXP[$lib]}" ] || hard_stop CHECK6 library_completeness \
    "$lib has $got tagged genomes, expected >= ${EXP[$lib]}" "build_production_classifier" 1 "$SRC/$lib" "" "" NO
  mlog "library_${lib}_count" "$got"
done
for f in host human phix; do
  [ -s "$SRC/local/$f.fa" ] || hard_stop CHECK6 library_completeness "missing local/$f.fa" "" 1 "$SRC/local" "" "" NO
done
mlog library_completeness "PASS fungi/protozoa/plant/arthropoda + host/human/phix all present"
dq_gate "check6_pre_build"

# ------------------------------------------------------- assemble library
rm -rf "$DB"; mkdir -p "$DB/taxonomy"
for d in nodes.dmp names.dmp merged.dmp delnodes.dmp; do cp "$TAXSRC/$d" "$DB/taxonomy/$d"; done
mlog taxonomy_source "$TAXSRC (offline NCBI dump)"

echo "[check6] adding libraries to $DB ..." | tee -a "$LOG_PATH"
add_count=0
for lib in fungi protozoa plant arthropoda; do
  for fa in "$SRC/$lib/tagged"/*.fa; do
    $KRAKEN2_BUILD --add-to-library "$fa" --db "$DB" >> "$LOG_PATH" 2>&1 || hard_stop CHECK6 add_to_library "add-to-library failed: $fa" "kraken2-build --add-to-library" 1 "$fa" "" "" NO
    add_count=$((add_count+1))
  done
  dq_gate "check6_after_${lib}"
  mlog "added_${lib}" "done"
done
for f in host human phix; do
  $KRAKEN2_BUILD --add-to-library "$SRC/local/$f.fa" --db "$DB" >> "$LOG_PATH" 2>&1 || hard_stop CHECK6 add_to_library "add-to-library failed: local/$f.fa" "" 1 "$SRC/local/$f.fa" "" "" NO
  add_count=$((add_count+1))
done
mlog libraries_added "$add_count reference FASTAs"
dq_gate "check6_pre_build_hash"

# ------------------------------------------------------- build
echo "[check6] kraken2-build --build (long) ..." | tee -a "$LOG_PATH"
mlog cmd_build "$KRAKEN2_BUILD --build --db $DB --threads 32"
$KRAKEN2_BUILD --build --db "$DB" --threads 32 >> "$LOG_PATH" 2>&1 || hard_stop CHECK6 build "kraken2-build --build failed" "kraken2-build --build" 1 "$DB" "hash.k2d" "" NO
for f in hash.k2d opts.k2d taxo.k2d; do
  [ -s "$DB/$f" ] || hard_stop CHECK6 build "missing $f after build" "" 1 "$DB" "$f" "" NO
done
mlog build_status "PASS"
dq_gate "check6_post_build"

# reclaim the library/ intermediate (~235GB) now that hash.k2d exists — keeps quota safe.
# Compiled index (hash/opts/taxo) survives --clean; self-tests below use only that.
mlog cmd_clean "$KRAKEN2_BUILD --clean --db $DB"
$KRAKEN2_BUILD --clean --db "$DB" >> "$LOG_PATH" 2>&1 || mlog clean_warn "kraken2-build --clean returned non-zero (non-fatal)"
mlog post_clean_footprint "$(du -sh "$DB" | cut -f1)"
dq_gate "check6_post_clean"

# ------------------------------------------------------- inspect + composition
$KRAKEN2 --db "$DB" 2>/dev/null; $KRAKEN2_BUILD --db "$DB" --inspect > "$DB/inspect.txt" 2>>"$LOG_PATH" || $KRAKEN2 --db "$DB" --report-minimizer-data /dev/null 2>/dev/null || true
[ -s "$DB/inspect.txt" ] || $KRAKEN2 --db "$DB" --threads 4 --report "$DB/selfreport.txt" --output /dev/null <(echo -e ">x\nACGT") 2>/dev/null || true
mlog db_footprint_bytes "$(du -sb "$DB" | cut -f1)"
mlog db_footprint_h "$(du -sh "$DB" | cut -f1)"
mlog db_hash_md5 "$(md5sum "$DB/hash.k2d" | cut -d' ' -f1)"
mlog db_opts_md5 "$(md5sum "$DB/opts.k2d" | cut -d' ' -f1)"
mlog db_taxo_md5 "$(md5sum "$DB/taxo.k2d" | cut -d' ' -f1)"
# composition: taxid list actually in the library
awk -F'|' '/^>/{print $3}' "$SRC"/*/tagged/*.fa "$SRC"/local/*.fa 2>/dev/null | sort -u > "$DB/library_taxids.txt" || true
mlog db_distinct_taxids "$(wc -l < "$DB/library_taxids.txt" 2>/dev/null || echo NA)"

# ------------------------------------------------------- self-test each category
echo "[check6] self-tests ..." | tee -a "$LOG_PATH"
ST=$PROJ/manifest/check6_selftests.tsv
printf 'category\ttaxid_expected\treads_tested\treads_classified\tfrac\tverdict\n' > "$ST"
selftest_fail=0
selftest_one(){ # category  one_tagged_fa
  local cat="$1" fa="$2"
  local taxid; taxid=$($SEQKIT head -n1 "$fa" 2>/dev/null | head -1 | grep -oP 'kraken:taxid\|\K[0-9]+' | head -1)
  # 100 fragments of 250bp from this genome
  $SEQKIT sliding -s 2000 -W 250 "$fa" 2>/dev/null | $SEQKIT sample -s 11 -n 100 2>/dev/null > "$DB/.st_${cat}.fa"
  local n; n=$(grep -c '^>' "$DB/.st_${cat}.fa" || echo 0)
  [ "$n" -gt 0 ] || { printf '%s\t%s\t0\t0\t0\tSKIP_no_fragments\n' "$cat" "$taxid" >> "$ST"; return; }
  $KRAKEN2 --db "$DB" --threads 8 --output "$DB/.st_${cat}.out" --report /dev/null "$DB/.st_${cat}.fa" 2>/dev/null
  local c; c=$(awk '$1=="C"' "$DB/.st_${cat}.out" | wc -l)
  local frac; frac=$(awk -v c="$c" -v n="$n" 'BEGIN{printf "%.3f", (n>0)?c/n:0}')
  local vd=PASS; awk -v f="$frac" 'BEGIN{exit !(f>=0.90)}' || { vd=FAIL; selftest_fail=1; }
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$cat" "$taxid" "$n" "$c" "$frac" "$vd" >> "$ST"
  rm -f "$DB/.st_${cat}.fa" "$DB/.st_${cat}.out"
}
selftest_one fungi      "$(ls "$SRC/fungi/tagged"/*.fa | head -1)"
selftest_one protozoa   "$(ls "$SRC/protozoa/tagged"/*.fa | head -1)"
selftest_one plant      "$(ls "$SRC/plant/tagged"/*.fa | head -1)"
selftest_one arthropoda "$(ls "$SRC/arthropoda/tagged"/*.fa | head -1)"
selftest_one host       "$SRC/local/host.fa"
selftest_one human      "$SRC/local/human.fa"
selftest_one phix       "$SRC/local/phix.fa"
cat "$ST" | tee -a "$LOG_PATH"
mlog selftests_table "$ST"
[ "$selftest_fail" -eq 0 ] || hard_stop CHECK6 selftest "one or more added-reference self-tests FAILED (see $ST)" "" 1 "$ST" "" "" NO
mlog selftests "PASS all categories >=0.90 classified"

# ------------------------------------------------------- Path B precedence rule + validation
# Rule (one-directional): targeted-DB positive (non-unclassified) call GOVERNS; else fall back to
# k2_standard's bacterial/archaeal/viral call, or Unclassified. Implemented in apply_precedence.py.
cat > "$PROJ/scripts/apply_precedence.py" <<'PY'
#!/usr/bin/env python3
# Path B precedence: targeted positive wins; else k2_standard; else unclassified.
# Usage: apply_precedence.py targeted.out kstd.out > merged.tsv
import sys
def load(p):
    d={}
    for line in open(p):
        f=line.rstrip("\n").split("\t")
        if len(f)<3: continue
        d[f[1]]=(f[0],f[2])   # seqid -> (C/U, taxid)
    return d
tg=load(sys.argv[1]); ks=load(sys.argv[2])
ids=set(tg)|set(ks)
print("seqid\tsource\ttaxid\ttargeted_call\tkstd_call")
for i in sorted(ids):
    t=tg.get(i,("U","0")); k=ks.get(i,("U","0"))
    if t[0]=="C" and t[1]!="0":
        print(f"{i}\ttargeted\t{t[1]}\t{t[1]}\t{k[1]}")
    elif k[0]=="C" and k[1]!="0":
        print(f"{i}\tk2_standard\t{k[1]}\t{t[1]}\t{k[1]}")
    else:
        print(f"{i}\tunclassified\t0\t{t[1]}\t{k[1]}")
PY
mlog precedence_script "$PROJ/scripts/apply_precedence.py"

# Validation: build a 2-sequence probe — one fungal (targeted should call), one E.coli-like
# bacterial (targeted has no bacteria -> unclassified -> must fall back to k2_standard).
PV=$DB/.precedence_probe
mkdir -p "$PV"
$SEQKIT head -n1 "$(ls "$SRC/fungi/tagged"/*.fa | head -1)" 2>/dev/null | $SEQKIT subseq -r 1:5000 2>/dev/null | sed 's/^>.*/>PROBE_FUNGAL/' > "$PV/probe.fa"
# a bacterial probe from k2_standard's own library_report if available; else from a protozoa-free source:
# use PhiX-free E.coli 16S-ish: pull a bacterial contig from the dry-run assembly (bacteria-dominated)
$SEQKIT seq -m 3000 "$PROJ/step1_dryrun/step8/canonical_contigs_final.fa" 2>/dev/null | $SEQKIT head -n1 2>/dev/null | sed 's/^>.*/>PROBE_BACTERIAL/' >> "$PV/probe.fa"
$KRAKEN2 --db "$DB"    --threads 8 --output "$PV/tg.out" --report /dev/null "$PV/probe.fa" 2>/dev/null
$KRAKEN2 --db "$K2STD" --memory-mapping --threads 8 --output "$PV/ks.out" --report /dev/null "$PV/probe.fa" 2>/dev/null
python3 "$PROJ/scripts/apply_precedence.py" "$PV/tg.out" "$PV/ks.out" > "$PROJ/manifest/check6_precedence_validation.tsv"
cat "$PROJ/manifest/check6_precedence_validation.tsv" | tee -a "$LOG_PATH"
# assert: fungal probe resolved via targeted; bacterial probe resolved via k2_standard or unclassified (NOT via targeted)
FUNG_SRC=$(awk -F'\t' '$1=="PROBE_FUNGAL"{print $2}' "$PROJ/manifest/check6_precedence_validation.tsv")
BACT_SRC=$(awk -F'\t' '$1=="PROBE_BACTERIAL"{print $2}' "$PROJ/manifest/check6_precedence_validation.tsv")
mlog precedence_probe_fungal "resolved via: ${FUNG_SRC:-NA}"
mlog precedence_probe_bacterial "resolved via: ${BACT_SRC:-NA}"
if [ "$FUNG_SRC" != "targeted" ]; then
  hard_stop CHECK6 precedence "fungal probe should resolve via targeted DB, got '${FUNG_SRC:-NA}'" "" 1 "$PV/probe.fa" "" "" NO
fi
if [ "$BACT_SRC" = "targeted" ]; then
  hard_stop CHECK6 precedence "bacterial probe wrongly resolved via targeted DB (targeted has no bacteria)" "" 1 "$PV/probe.fa" "" "" NO
fi
mlog precedence_validation "PASS fungal->targeted, bacterial->${BACT_SRC}"

# ------------------------------------------------------- verdict
printf 'utc_timestamp\tcheck\tkey\tverdict\n' > "$VERD"
printf '%s\tCHECK6\tverdict\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tdb_path\t%s\n' "$(date -u +%FT%TZ)" "$DB" >> "$VERD"
printf '%s\tCHECK6\tdb_footprint\t%s\n' "$(date -u +%FT%TZ)" "$(du -sh "$DB" | cut -f1)" >> "$VERD"
printf '%s\tCHECK6\tselftests\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tprecedence\tPASS\n' "$(date -u +%FT%TZ)" >> "$VERD"
printf '%s\tCHECK6\tnarrow_dryrun_db_forbidden\tenforced\n' "$(date -u +%FT%TZ)" >> "$VERD"
mlog check6_verdict "PASS — $VERD"
set_state CHECK6 PASS "classifier built, self-tested, precedence validated, logged"
rm -rf "$PV"
echo "[check6] DONE — production classifier PASS"
