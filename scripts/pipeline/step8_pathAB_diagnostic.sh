#!/usr/bin/env bash
# v16 STEP 8 — FORMAL Path A / Path B diagnostic.
#
# v16: "Combine with bacterial/archaeal/viral coverage from the existing k2_standard_20240904
#       DB via one of two paths, decided by a single diagnostic check run first:
#         1. If k2_standard_20240904 retains its raw library/ sequence directory -> extend it.
#         2. If only the compiled index survives -> two passes + precedence rule."
#
# This script IS that check. It captures machine-generated evidence to a standalone artifact
# so the Path selection is auditable and not a subjective assumption.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
K2STD=/ifs1/Database/k2_standard_20240904
OUT=$PROJ/manifest/step8_pathAB_diagnostic.txt
MAN=$PROJ/manifest/step8_prod_classifier_provenance.tsv
mlog() { printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "STEP8_PROD_DB" "$1" "$2" >> "$MAN"; }

{
echo "=============================================================="
echo " v16 STEP 8 -- Path A / Path B DIAGNOSTIC (evidence record)"
echo " generated_utc : $(date -u +%FT%TZ)"
echo " host          : $(hostname)"
echo " operator_uid  : $(id -u) ($(id -un))"
echo " target_db     : $K2STD"
echo "=============================================================="
echo
echo "--- TEST 1: does the raw library/ sequence directory exist? -------------"
if [ -d "$K2STD/library" ]; then
  echo "RESULT: library/ EXISTS"
  echo "contents:"; ls -la "$K2STD/library"
  T1=PRESENT
else
  echo "RESULT: library/ DOES NOT EXIST"
  echo "stat output (expected: No such file or directory):"
  stat "$K2STD/library" 2>&1 || true
  T1=ABSENT
fi
echo
echo "--- TEST 2: complete top-level inventory of the DB directory ------------"
ls -la "$K2STD"
echo
echo "file count: $(find "$K2STD" -maxdepth 1 -type f | wc -l)"
echo "subdirectory count: $(find "$K2STD" -mindepth 1 -maxdepth 1 -type d | wc -l)"
echo "total size: $(du -sh "$K2STD" 2>/dev/null | cut -f1)"
echo
echo "--- TEST 3: is the directory writable by us (needed to extend in place)? -"
if [ -w "$K2STD" ]; then echo "RESULT: WRITABLE"; T3=WRITABLE
else echo "RESULT: NOT WRITABLE (owner=$(stat -c '%U' "$K2STD"), mode=$(stat -c '%a' "$K2STD"), we are $(id -un))"; T3=READONLY
fi
echo
echo "--- TEST 4: which Kraken2 artifacts survive? -----------------------------"
for f in hash.k2d opts.k2d taxo.k2d seqid2taxid.map inspect.txt library_report.tsv standard.md5; do
  if [ -e "$K2STD/$f" ]; then printf "  PRESENT  %-20s %10s  mtime=%s\n" "$f" "$(stat -c%s "$K2STD/$f")" "$(stat -c%y "$K2STD/$f" | cut -d. -f1)"
  else printf "  ABSENT   %s\n" "$f"; fi
done
echo
echo "  (compiled index = hash.k2d + opts.k2d + taxo.k2d; raw sequence = library/)"
echo
echo "--- TEST 5: vendor-supplied checksum manifest, verbatim ------------------"
if [ -f "$K2STD/standard.md5" ]; then cat "$K2STD/standard.md5"; else echo "(standard.md5 absent)"; fi
echo
echo "  NOTE: hash.k2d is 81GB; we record the vendor md5 above plus size/mtime rather"
echo "        than recomputing, and md5 the small artifacts directly:"
for f in opts.k2d taxo.k2d; do
  [ -e "$K2STD/$f" ] && echo "  md5  $f  $(md5sum "$K2STD/$f" | cut -d' ' -f1)"
done
echo
echo "--- TEST 6: taxonomy/ subdirectory (kraken2-build --add-to-library needs it)"
if [ -d "$K2STD/taxonomy" ]; then echo "RESULT: taxonomy/ EXISTS"; else echo "RESULT: taxonomy/ ABSENT (nodes.dmp/names.dmp sit at top level instead)"; fi
echo
echo "=============================================================="
echo " VERDICT"
echo "=============================================================="
echo " Test 1 (library/ raw sequences) : $T1"
echo " Test 3 (writable in place)      : $T3"
echo
if [ "$T1" = "PRESENT" ] && [ "$T3" = "WRITABLE" ]; then
  echo " -> PATH A selected: extend k2_standard's library and build ONE unified DB."
  VERDICT="PATH_A"
  REASON="library/ present and directory writable"
else
  echo " -> PATH B selected: only the compiled index survives (and/or the directory is"
  echo "    read-only), so k2_standard cannot be extended in place. Run two Kraken2"
  echo "    passes -- targeted DB + k2_standard -- and combine with the one-directional"
  echo "    precedence rule specified in v16 Step 8."
  VERDICT="PATH_B"
  if [ "$T1" = "ABSENT" ] && [ "$T3" = "READONLY" ]; then
    REASON="library/ absent AND directory root-owned read-only (both conditions independently force Path B)"
  elif [ "$T1" = "ABSENT" ]; then REASON="library/ absent"
  else REASON="directory not writable"; fi
fi
echo
echo " reason: $REASON"
echo "=============================================================="
} > "$OUT" 2>&1

VERDICT=$(grep -oP '^ -> \K(PATH_[AB]|PATH A|PATH B)' "$OUT" | head -1 || true)
V=$(grep -E "^ -> PATH [AB]" "$OUT" | grep -oE "PATH [AB]" | head -1)
R=$(grep -oP '^ reason: \K.*' "$OUT")

mlog pathAB_diagnostic_run_utc "$(date -u +%FT%TZ)"
mlog pathAB_diagnostic_artifact "$OUT"
mlog pathAB_diagnostic_artifact_md5 "$(md5sum "$OUT" | cut -d' ' -f1)"
mlog pathAB_test1_library_dir "$(grep -A0 'RESULT: library/' "$OUT" | head -1 | sed 's/^RESULT: //')"
mlog pathAB_test3_writable "$(sed -n '/TEST 3/,/^$/p' "$OUT" | grep '^RESULT:' | sed 's/^RESULT: //')"
mlog pathAB_verdict "$V"
mlog pathAB_verdict_reason "$R"
mlog pathAB_supersedes "earlier unevidenced 'path_decision' assertion logged 2026-07-10T07:33:46Z; this run is the formal, evidenced determination"

echo "[diag] verdict: $V"
echo "[diag] reason : $R"
echo "[diag] artifact: $OUT"
