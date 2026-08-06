#!/usr/bin/env bash
# v19 STEP 29 — manifest freeze + RUN_COMPLETE_SUMMARY. Consolidates what was logged incrementally.
# Terminal state RUN_COMPLETE_PENDING_USER_REVIEW — never auto-labeled manuscript-ready.
set -uo pipefail
PROJ=/ifs1/User/liyaning/kuanfulong1
. "$PROJ/scripts/lib_gates.sh"
M=$PROJ/manifest
SUMMARY_TSV=$M/RUN_COMPLETE_SUMMARY.tsv
SUMMARY_MD=$M/RUN_COMPLETE_SUMMARY.md
gv(){ grep -P "\t$1\t" "$M/provenance_master.tsv" 2>/dev/null | tail -1 | cut -f4; }

cp "$M/provenance_master.tsv" "$M/provenance_master.FROZEN.tsv"
cp "$M/pipeline_state.tsv" "$M/pipeline_state.FROZEN.tsv"
FREEZE_MD5=$(md5sum "$M/provenance_master.FROZEN.tsv" | cut -d' ' -f1)

{ echo -e "field\tvalue"
  echo -e "generated_utc\t$(date -u +%FT%TZ)"
  echo -e "sop\tREANALYSIS_PIPELINE_PLAN_v19_FINAL.md"
  echo -e "terminal_state\tRUN_COMPLETE_PENDING_USER_REVIEW"
  echo -e "manifest_frozen_md5\t$FREEZE_MD5"
  awk -F'\t' 'NR>1{print "step_"$1"_status\t"$3}' "$M/pipeline_state.tsv"
  if [ -s "$M/step0_manifest_table_completed.tsv" ]; then
    awk -F'\t' 'NR>1{gsub(/ /,"_",$1); print "reads_"$1"_pairs\t"$2"\nreads_"$1"_mates\t"$3}' "$M/step0_manifest_table_completed.tsv"
  fi
  echo -e "assembly_total_contigs\t$(gv assembly_total_contigs)"
  echo -e "assembly_contigs_ge500bp\t$(gv assembly_contigs_ge500bp)"
  echo -e "assembly_total_length_bp\t$(gv assembly_total_length_bp)"
  echo -e "canonical_contigs_final\t$(gv step8_canonical_final_contigs)"
  echo -e "orfs_ge100nt\t$(gv step10_orfs_ge100nt)"
  echo -e "nr_gene_set\t$(gv step11_nr_genes)"
  echo -e "check6_verdict\t$(grep -qP '\tCHECK6\tverdict\tPASS' "$M/check6_verdict.tsv" 2>/dev/null && echo PASS || echo NOT_PASSED)"
  echo -e "classifier_db_footprint\t$(gv db_footprint_h)"
  echo -e "recovered_MAGs\t$(gv recovered_MAGs)"
  echo -e "MAGs_medium_or_better\t$(gv tier_medium_or_better)"
  echo -e "bgc_intact\t$(gv bgc_intact)"
  echo -e "hard_stop_incidents\t$(ls "$M"/HARD_STOP_*.tsv 2>/dev/null | grep -v RESOLVED | wc -l)"
  echo -e "hard_stop_resolved\t$(ls "$M"/HARD_STOP_*.RESOLVED.tsv 2>/dev/null | wc -l)"
  echo -e "final_quota\t$(quota 2>/dev/null | awk '/\/dev\//{printf "%dG/%dG used",$2/1048576,$3/1048576}')"
} > "$SUMMARY_TSV"

{ echo "# Kronopolites svenhedini Metagenome Reanalysis — RUN COMPLETE SUMMARY"
  echo
  echo "**Terminal state: RUN_COMPLETE_PENDING_USER_REVIEW** — NOT auto-labeled manuscript-ready; awaits your review."
  echo "Generated $(date -u +%FT%TZ). SOP: v19. Frozen manifest md5: \`$FREEZE_MD5\`."
  echo
  echo "## Per-stage status"
  echo '| step | name | status |'; echo '|---|---|---|'
  awk -F'\t' 'NR>1{print "| "$1" | "$2" | "$3" |"}' "$M/pipeline_state.tsv"
  echo
  echo "## Read-pair reconciliation"
  [ -s "$M/step0_manifest_table_completed.tsv" ] && { echo '| stage | pairs | reads/mates |'; echo '|---|---|---|'; awk -F'\t' 'NR>1{print "| "$1" | "$2" | "$3" |"}' "$M/step0_manifest_table_completed.tsv"; }
  echo
  echo "## Key metrics"
  echo "- Assembly: $(gv assembly_total_contigs) contigs, $(gv assembly_total_length_bp) bp, $(gv assembly_contigs_ge500bp) >=500bp"
  echo "- Core contigs (canonical_contigs_final): $(gv step8_canonical_final_contigs)"
  echo "- Gene catalogue: $(gv step10_orfs_ge100nt) ORFs -> $(gv step11_nr_genes) non-redundant"
  echo "- Production classifier (Check 6): $(grep -qP '\tCHECK6\tverdict\tPASS' "$M/check6_verdict.tsv" 2>/dev/null && echo PASS || echo 'NOT PASSED'), footprint $(gv db_footprint_h)"
  echo "- MAGs: $(gv recovered_MAGs); medium-or-better $(gv tier_medium_or_better)"
  echo "- Intact BGCs: $(gv bgc_intact)"
  echo
  echo "## HARD_STOP incident history"
  for f in "$M"/HARD_STOP_*.tsv; do [ -e "$f" ] || continue; case "$f" in *RESOLVED*) continue;; esac; echo "- **$(basename "$f")** — $(awk -F'\t' '$1=="reason"{print $2}' "$f")"; done
  if ls "$M"/HARD_STOP_*.RESOLVED.tsv >/dev/null 2>&1; then echo; echo "Resolved:"; for f in "$M"/HARD_STOP_*.RESOLVED.tsv; do echo "- $(basename "$f") — $(awk -F'\t' '$1=="root_cause"{print $2}' "$f")"; done; fi
  echo
  echo "## Outstanding caveats (for your review)"
  echo "- Step 8 metazoan/arthropod spot-check deferred: see \`production/step8/step8_metazoan_spotcheck.tsv\`."
  echo "- Step 28 figures are DRAFTS from frozen tables — final aesthetic/caption polish is yours."
  echo "- merge_bgc.py parser authored pre-output; verify BGC coordinates against raw antiSMASH/GECCO output."
  echo "- Kaiju DB choice (Step 20) logged; confirm it suits the intended contig-taxonomy scope."
} > "$SUMMARY_MD"

set_state 29 WAITING_FOR_USER_REVIEW "RUN_COMPLETE_PENDING_USER_REVIEW; manifest frozen (md5 $FREEZE_MD5)"
log_master STEP29 freeze "manifest frozen; RUN_COMPLETE_SUMMARY written; terminal RUN_COMPLETE_PENDING_USER_REVIEW"
echo "[step29] RUN_COMPLETE_PENDING_USER_REVIEW — summary at $SUMMARY_MD"
