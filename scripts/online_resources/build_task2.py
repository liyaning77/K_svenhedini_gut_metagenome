#!/usr/bin/env python3
"""
Task 2 - software versions & key command-line parameters for the classification/binning tools.
Every version was verified by directly querying the installed binary (2026-08-03) AND cross-checked
against the project logs/scripts cited in the `source` column. Values not recorded in any project log
(only obtainable from the binary) are flagged in the notes column. No values are invented.
"""
import csv

OUT = "/ifs1/User/liyaning/kuanfulong1/manuscript_final_support/task2_software"

# columns: tool, version, verified_from_binary, key_parameters, run_command_verbatim,
#          source_log_or_script, notes
ROWS = [
 ["Kraken2 (read-level QC scan, Step 4)",
  "2.1.3",
  "/share/Software/miniforge3/bin/kraken2 --version -> 'Kraken version 2.1.3'",
  "--paired; --report-minimizer-data; --output /dev/null (per-read stream discarded, classify+report only); default --confidence 0; --threads 32",
  "/share/Software/miniforge3/bin/kraken2 --db /ifs1/Database/k2_standard_20240904 --threads 32 --paired --report broad_contam_qc_report.tsv --report-minimizer-data --output /dev/null production/step3/reads.strict_decontam.R1.fq.gz production/step3/reads.strict_decontam.R2.fq.gz",
  "manifest/provenance_master.tsv (STEP4, 2026-07-10T13:07:40Z)",
  "read-level contamination QC scan; reporting only"],
 ["Kraken2 (contig screening, Step 8, two-pass Path B)",
  "2.1.3",
  "same binary as above",
  "single-end (contigs, no --paired); pass1 targeted DB; pass2 k2_standard with --memory-mapping; default --confidence 0; --threads 32",
  "pass1: kraken2 --db ref/k2_targeted_db --threads 32 --output tg.out --report tg.report production/step7/canonical_contigs_500bp.fa ; pass2: kraken2 --db /ifs1/Database/k2_standard_20240904 --memory-mapping --threads 32 --output ks.out --report ks.report production/step7/canonical_contigs_500bp.fa",
  "scripts/run_autonomous_8_29.sh (step_8, L117-120); logs/k2_targeted.log; logs/k2_standard.log",
  "734,281 contigs; targeted 127,275 classified (17.33%); standard 455,014 (61.97%). Merged by scripts/apply_precedence.py"],
 ["Kraken2 (read-level taxonomy, Step 19, supplementary)",
  "2.1.3",
  "same binary as above",
  "--paired; --memory-mapping; --report kraken2_read_report.tsv; --output /dev/null; --threads 32",
  "kraken2 --db /ifs1/Database/k2_standard_20240904 --memory-mapping --threads 32 --paired --report kraken2_read_report.tsv --output /dev/null $R1 $R2",
  "scripts/step_lib_9_29.sh (step_19, L270-271); production/step19/kraken2_step19.log",
  "60,518,373 read pairs; 37.35% classified. Feeds Bracken (below)"],
 ["Bracken",
  "2.9",
  "/share/Software/miniforge3/envs/kraken2/bin/bracken -v -> 'Bracken v2.9'",
  "-r 150 (read length; MEASURED, see notes); -l G (genus level); -t 10 (min reads before redistribution); -d k2_standard_20240904",
  "bracken -d /ifs1/Database/k2_standard_20240904 -i kraken2_read_report.tsv -o bracken_genus.tsv -r 150 -l G -t 10",
  "scripts/step_lib_9_29.sh (step_19, L267-274); production/step19/bracken_step19.log",
  "Bracken version NOT in provenance_master.tsv (binary-only). Read length measured at runtime via seqkit stats ($7 mean read length), fallback 150 if unmeasurable; measured value logged 'measured_mean_read_len 150' (ORCH_19, 2026-07-26T13:33:45Z). k-mer distrib file used: database150mers.kmer_distrib"],
 ["Bracken DB read-length parameter",
  "-r 150",
  "n/a (parameter value, not a tool)",
  "measured mean read length = 150 bp -> selects k2_standard database150mers.kmer_distrib",
  "rl=$($SEQKIT stats -T \"$R1\" | awk 'NR==2{printf \"%d\",$7}'); [ -n \"$rl\" ] && [ \"$rl\" -gt 0 ] || rl=150",
  "scripts/step_lib_9_29.sh (L267-268); manifest/provenance_master.tsv (ORCH_19 measured_mean_read_len 150)",
  "The Bracken DB ships kmer_distrib for multiple read lengths; the 150-mer file was auto-selected from the measured length"],
 ["Kaiju",
  "1.10.0",
  "/share/Software/miniforge3/envs/qiime2-shotgun-2024.2/bin/kaiju -> 'Kaiju 1.10.0'",
  "-z 32 (threads); -v (verbose); Greedy mode; min match length 11; seed length 7; BLOSUM62 >=65; E-value <=0.01; max 3 mismatches (Kaiju defaults)",
  "kaiju -t ref/kaiju_db/nodes.dmp -f ref/kaiju_db/kaiju_db_progenomes.fmi -i orfs_nucl_filtered.fna -o kaiju_orf.out -z 32 -v",
  "scripts/step_lib_9_29.sh (step_20, L295-296); production/step20/kaiju_step20.log",
  "Version NOT in provenance_master.tsv (tool_kaiju entry stores only the GPL license string; binary-only). ORF-level supplementary taxonomy"],
 ["Kaiju database (proGenomes)",
  "kaiju_db_progenomes_2023-05-25 (proGenomes v3)",
  "n/a (database)",
  "prebuilt index downloaded (NOT built from source); kaiju-makedb not run",
  "curl -fsSL --retry 4 --retry-delay 10 -C - -o kaiju_db.tgz https://kaiju-idx.s3.eu-central-1.amazonaws.com/2023/kaiju_db_progenomes_2023-05-25.tgz",
  "scripts/build_kaiju_db.sh; manifest/kaiju_db_paths.env; manifest/provenance_master.tsv (KAIJU_DB entries 2026-07-16T03:05:54Z..2026-07-17T07:48:03Z)",
  "downloaded 2026-07-17; tgz SHA256 486ad3ae3ebefd28517a1976cc38afcb07b906c0c5aa99010eff175778bc81a1 (70,522,628,487 bytes); extracted FMI 89G MD5 d26e1e980c7fc76fba13825b0658bb27; nodes/names from bundled dmp; self-test 70/200 ORFs classified"],
 ["MetaBAT2 (production binner)",
  "2.15 (Bioconda)",
  "/share/Software/miniforge3/envs/BASALT/bin/metabat2 -> 'MetaBAT ... version 2:2.15 (Bioconda); 2020-01-04'",
  "-m 1500 (min contig length); --seed 42; -t 16; defaults minCV 1.0, minCVSum 1.0, maxP 95%, minS 60, maxEdges 200, minClsSize 200000",
  "metabat2 -i production/step8/canonical_contigs_final.fa -a production/step18/coverage.txt -o bins/bin -m 1500 --seed 42 -t 16",
  "scripts/step_lib_9_29.sh (L248-249); logs/metabat2_prod.log; manifest/provenance_master.tsv (ORCH_21, 2026-07-25T05:32:59Z)",
  "PRODUCTION binner: 86 bins (137,280,507 bp). Sole binner behind the frozen 86-bin / 3-MAG production count"],
 ["MaxBin2 (post hoc exploratory only)",
  "2.2.7",
  "conda-meta: maxbin2-2.2.7-hdbdd923_5.json (BASALT env)",
  "-min_contig_length 1500; -thread 16",
  "run_MaxBin.pl -contig inputs/step8_bacterial_assembly.fa -abund inputs/maxbin_abund.txt -out binners/maxbin2/mb -min_contig_length 1500 -thread 16",
  "audit_v19.1/autonomous/v19.2_MAG_REFINEMENT_EXPLORATORY/binners/maxbin2/mb.log",
  "NOT in the production pipeline. v19.2 exploratory MAG-refinement branch only; 56 bins; NEVER merged into the frozen count. Run command reconstructed from mb.log header (no separate run script preserved)"],
 ["SemiBin2 (post hoc exploratory only)",
  "1.5.1",
  "/share/Software/miniforge3/envs/BASALT/bin/SemiBin2 --version -> '1.5.1'",
  "single_easy_bin mode; CPU (no GPU); single-sample; threads not recorded",
  "SemiBin2 single_easy_bin -i inputs/step8_bacterial_assembly.fa --input-bam production/step15/align_sorted.bam -o binners/semibin2/out --threads <N>   [exact flags MISSING - reconstructed from log]",
  "audit_v19.1/autonomous/v19.2_MAG_REFINEMENT_EXPLORATORY/logs/semibin2.log",
  "NOT in the production pipeline. v19.2 exploratory branch only; 156 bins after reclustering. No run script preserved; exact command-line flags MISSING (searched: the exploratory branch scripts/ - no run_semibin2.sh exists). Log confirms mode, CPU, single-sample, BAM input"],
 ["dbCAN3 CGC-Finder (CGC/PUL calling, Step 13)",
  "dbCAN3 3.0.6",
  "/ifs1/User/liyaning/.conda/envs/lyn_env/bin/python3.8 -c 'import importlib.metadata as m; print(m.version(\"dbcan\"))' -> '3.0.6'",
  ("CGC-Finder run via run_dbcan --cluster (gff). Signature-gene set = CAZyme + TC/transporter "
   "(--cgc_sig_genes default 'tp'); a CGC requires >=1 CAZyme AND >=1 TC. Null-gene / max consecutive "
   "non-signature genes: --cgc_dis default = 2, i.e. at most 2 consecutive 'null' (non-signature) genes "
   "are tolerated between signature genes (the 3rd consecutive null closes the cluster). "
   "2-kb internal/edge criterion (downstream, project-defined): a CGC is 'well_contained/internal' iff "
   "min_edge_distance = min(distance_to_left_contig_end, distance_to_right_contig_end) >= 2000 bp; "
   "otherwise 'contig-edge-associated'. Both flags at defaults (Step 13 passed neither flag)."),
  ("run_dbcan production/step10/orfs_protein_filtered_100nt.faa protein --db_dir /ifs1/User/liyaning/databases/cazy_db "
   "--out_dir production/step13/out --cluster production/step10/orfs.gff3 --dia_cpu 16 --hmm_cpu 16   "
   "[--cgc_dis and --cgc_sig_genes not passed -> dbCAN3 3.0.6 defaults cgc_dis=2, cgc_sig_genes='tp' apply]"),
  "scripts/step_lib_9_29.sh (step_13, L124-125); logs/dbcan_step13.log; manifest/provenance_master.tsv (STEP13 command_line); manifest/step12_dbcan_db_fingerprint.tsv",
  ("dbCAN3 defaults are AUTHORITATIVE here because Step 13 did not override them - verified from the "
   "installed driver source dbcan_cli/run_dbcan.py L667-668 (--cgc_dis default=2; --cgc_sig_genes "
   "default='tp', choices tp/tf/all) and the CGC logic in dbcan/utils/CGCFinder.py (isCluster: 'tp' "
   "needs CAZyme>0 AND TC>0; isImportant: signature = CAZyme, plus TC under 'tp'; startSearch breaks a "
   "cluster when consecutive null count 'between' exceeds 'dis'=2). Config/log path: logs/dbcan_step13.log. "
   "Input files: production/step10/orfs_protein_filtered_100nt.faa (>=100 nt ORF proteins, pre-CD-HIT) + "
   "production/step10/orfs.gff3 (gene locations for --cluster); dbCAN DB /ifs1/User/liyaning/databases/cazy_db "
   "(fingerprint in manifest/step12_dbcan_db_fingerprint.tsv). The 2-kb internal/edge containment threshold "
   "is a project-defined downstream filter (not a dbCAN parameter): verified as "
   "well_contained_ge2kb == (min_edge_distance >= 2000) across all 491 internal-candidate rows in "
   "figures_v5_1_final_audit_caption_fix/data/cgc_internal_candidate_table.tsv; drives the internal (491) vs "
   "contig-edge-associated (880) split of the 1,371 CGCs.")],
]

HDR = ["tool", "version", "verified_from_binary", "key_parameters",
       "run_command_verbatim", "source_log_or_script", "notes"]
with open(f"{OUT}/software_versions_and_commands.tsv", "w", newline="") as o:
    w = csv.writer(o, delimiter="\t"); w.writerow(HDR); w.writerows(ROWS)
print(f"wrote software_versions_and_commands.tsv ({len(ROWS)} rows)")
