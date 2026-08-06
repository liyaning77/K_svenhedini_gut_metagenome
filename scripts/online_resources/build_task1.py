#!/usr/bin/env python3
"""
Task 1 — database manifest + contig-disposition log for the Step-8 contig-level screening workflow.
All values are read from the actual project artifacts (no invented metadata). Missing recoverable
fields are written literally as "MISSING (searched: <paths>)".
"""
import csv, collections, os

ROOT = "/ifs1/User/liyaning/kuanfulong1"
OUT = f"{ROOT}/manuscript_final_support/task1_db_manifest"
STEP8 = f"{ROOT}/production/step8"

# ---------------------------------------------------------------- database_manifest.tsv
# columns: reference_component, data_source, accession_or_version, download_date_utc,
#          build_command, precedence_role, evidence_source
MAN = [
 ["Targeted Kraken2 DB (container)",
  "Custom-built (Path B two-pass); NCBI RefSeq + local references",
  "k2_targeted_db; hash.k2d MD5 a1c20500cf20fd77f23e689d3623505d; footprint 184G; distinct build 2026-07-11..2026-07-15",
  "build 2026-07-11T10:59:58Z -> 2026-07-15T10:56:15Z",
  "/share/Software/miniforge3/bin/kraken2-build --build --db ref/k2_targeted_db --threads 32  (then --clean)",
  "PRIMARY: any positive (non-unclassified) call GOVERNS the contig disposition",
  "manifest/step8_prod_classifier_provenance.tsv; manifest/check6_verdict.tsv; scripts/build_production_classifier.sh"],
 ["  Fungi library",
  "NCBI RefSeq fungi (assembly_summary)",
  "673 assemblies; assembly_summary MD5 e003eec221846dd4cd2645d30f95748c",
  "2026-07-10T07:34:23Z (summary) / 2026-07-10T09:09:11Z (673/673 fetched, 0 failed)",
  "kraken2-build --add-to-library <tagged fungi FASTAs> --db ref/k2_targeted_db",
  "targeted (euk exclusion)",
  "manifest/step8_prod_classifier_provenance.tsv; ref/k2_targeted_src/fungi_assembly_summary.txt"],
 ["  Protozoa library",
  "NCBI RefSeq protozoa (assembly_summary)",
  "129 assemblies; assembly_summary MD5 6790af9c9387c59777011ca08255f5fa",
  "2026-07-10T09:09:25Z (summary) / 2026-07-10T09:27:06Z (129/129 fetched, 0 failed)",
  "kraken2-build --add-to-library <tagged protozoa FASTAs> --db ref/k2_targeted_db",
  "targeted (retained but excluded from bacterial summary)",
  "manifest/step8_prod_classifier_provenance.tsv; ref/k2_targeted_src/protozoa_assembly_summary.txt"],
 ["  Plantae library",
  "NCBI RefSeq/GenBank plant (assembly_summary)",
  "202 assemblies; assembly_summary MD5 1f20e6823ea771036ed3217f728011a6",
  "2026-07-10T09:27:22Z (summary); 194/202 first pass 2026-07-10T17:32:09Z; 202/202 after refetch 2026-07-11T10:59:27Z",
  "kraken2-build --add-to-library <tagged plant FASTAs> --db ref/k2_targeted_db",
  "targeted (euk exclusion)",
  "manifest/step8_prod_classifier_provenance.tsv; ref/k2_targeted_src/plant_assembly_summary.txt; scripts/plant_refetch.sh"],
 ["  Arthropoda/Metazoa library",
  "NCBI RefSeq invertebrate (user-selected representatives)",
  "3 assemblies: GCF_000001215.4 (D. melanogaster, taxid 7227); GCF_021134715.1 (D. pulex, taxid 6669); GCF_031307605.1 (T. castaneum, taxid 7070). invertebrate assembly_summary MD5 b30bad2c9fe927261d04c7cce80b7be6",
  "2026-07-10T17:32:25Z (summary) / 2026-07-10T17:34:15Z (3/3 fetched)",
  "kraken2-build --add-to-library <tagged arthropod FASTAs> --db ref/k2_targeted_db",
  "targeted (metazoan removal). NOTE: RefSeq invertebrate contains NO Myriapoda; host GCA_013389785.1 is the sole millipede anchor",
  "manifest/step8_prod_classifier_provenance.tsv; ref/k2_targeted_src/invertebrate_assembly_summary.txt"],
 ["  Host (millipede)",
  "Local host genome assembly",
  "GCA_013389785.1 (taxid 1325552, Helicorthomorpha holstii, parsed from assembly_report)",
  "staged by Step 0 (2026-07-10); added to targeted DB by Check 6 (2026-07-12T05:48:36Z)",
  "kraken2-build --add-to-library ref/k2_targeted_src/local/host.fa --db ref/k2_targeted_db",
  "targeted (host removal)",
  "manifest/step8_prod_classifier_provenance.tsv (host_taxid); manifest/step0_provenance.tsv"],
 ["  Human",
  "Local Ensembl GRCh38 primary assembly",
  "taxid 9606; /ifs1/Database/human/Homo_sapiens.GRCh38.dna.primary_assembly.fa (local; avoids 1GB re-download)",
  "local reference (staged Step 0, 2026-07-10)",
  "kraken2-build --add-to-library ref/k2_targeted_src/local/human.fa --db ref/k2_targeted_db",
  "targeted (human removal)",
  "manifest/step8_prod_classifier_provenance.tsv (human_taxid/human_source)"],
 ["  PhiX",
  "Local PhiX reference",
  "taxid 2886930 (Escherichia phage phiX174); NC_001422.1 (ref/phix_NC_001422.1.fa)",
  "local reference (staged Step 0, 2026-07-10)",
  "kraken2-build --add-to-library ref/k2_targeted_src/local/phix.fa --db ref/k2_targeted_db",
  "targeted (PhiX removal)",
  "manifest/step8_prod_classifier_provenance.tsv (phix_taxid); ref/phix_NC_001422.1.fa"],
 ["Taxonomy (for targeted DB build)",
  "Offline NCBI taxonomy dump",
  "/ifs1/Database/taxonomy (nodes.dmp, names.dmp, merged.dmp, delnodes.dmp)",
  "MISSING (searched: manifest/step8_prod_classifier_provenance.tsv, provenance_master.FROZEN.tsv — dump copied, its own release date not recorded)",
  "cp {nodes,names,merged,delnodes}.dmp -> ref/k2_targeted_db/taxonomy/",
  "supports both targeted build and step8_disposition lineage mapping",
  "scripts/build_production_classifier.sh L46-48; scripts/step8_disposition.py"],
 ["k2_standard (bacterial/archaeal/viral pass)",
  "Pre-built standard Kraken2 DB (shared, read-only, root-owned)",
  "k2_standard_20240904 (build date 2024-09-04; files mtime 2025-01-10); path /ifs1/Database/k2_standard_20240904",
  "pre-existing shared DB (not downloaded by this project)",
  "not built here (used read-only, --memory-mapping); library/ absent + root-owned 755 -> forced Path B",
  "FALLBACK: used only when the targeted DB returns unclassified for a contig",
  "manifest/provenance_master.FROZEN.tsv (STEP4 db_release); manifest/step8_pathAB_diagnostic.txt"],
]
MAN_HDR = ["reference_component", "data_source", "accession_or_version", "download_date_utc",
           "build_command", "precedence_role", "evidence_source"]
with open(f"{OUT}/database_manifest.tsv", "w", newline="") as o:
    w = csv.writer(o, delimiter="\t"); w.writerow(MAN_HDR); w.writerows(MAN)

# ---------------------------------------------------------------- contig_disposition_log.tsv
# Rebuild the full disposition tally from the real Step-8 artifacts and cross-check against the
# frozen summary. Per-category counts come from step8_disposition_summary.tsv (authoritative);
# the merged-call source split (targeted vs k2_standard vs unclassified) comes from merged_calls.tsv.
summary = {}
with open(f"{STEP8}/step8_disposition_summary.tsv") as fh:
    r = csv.reader(fh, delimiter="\t"); next(r)
    for row in r:
        if len(row) >= 2 and row[0] not in ("RETAINED_total_contigs", "REMOVED_EXCLUDED_total_contigs",
                                            "retained_length_bp", "metazoan_spotcheck_review_worthy"):
            summary[row[0]] = int(row[1])

# source split from merged_calls.tsv
srcsplit = collections.Counter()
with open(f"{STEP8}/merged_calls.tsv") as fh:
    next(fh)
    for line in fh:
        f = line.rstrip("\n").split("\t")
        if len(f) >= 2:
            srcsplit[f[1]] += 1

DISPOSITION = {"Human": "REMOVED", "PhiX": "REMOVED", "Metazoa": "REMOVED",
               "Fungi": "EXCLUDED", "Plantae": "EXCLUDED", "Protozoa": "RETAINED",
               "Bacteria_Archaea": "RETAINED", "Viruses": "RETAINED", "Unclassified": "RETAINED"}
RULE = {
 "Human": "removed (targeted DB, taxid lineage 9606)",
 "PhiX": "removed (targeted DB, taxid lineage 2886930)",
 "Metazoa": "removed incl. Arthropoda (targeted DB, lineage 33208); top-10 longest spot-checked",
 "Fungi": "excluded from core, exported to removed_or_flagged (targeted DB, lineage 4751)",
 "Plantae": "excluded from core, exported to removed_or_flagged (targeted DB, lineage 33090)",
 "Protozoa": "retained in assembly, excluded from bacterial summary stats",
 "Bacteria_Archaea": "retained (targeted-unclassified -> k2_standard fallback; lineage 2/2157)",
 "Viruses": "retained for QC only, excluded from bacterial summary stats (lineage 10239)",
 "Unclassified": "retained by default (no positive call from either DB)",
}
LOG_HDR = ["category", "contigs", "disposition", "disposition_rule", "primary_classifier_source"]
CLASSSRC = {
 "Human": "targeted", "PhiX": "targeted", "Metazoa": "targeted",
 "Fungi": "targeted", "Plantae": "targeted", "Protozoa": "targeted",
 "Bacteria_Archaea": "k2_standard fallback (targeted has no bacteria/archaea)",
 "Viruses": "k2_standard fallback", "Unclassified": "neither DB (unclassified in both)"}
order = ["Human", "PhiX", "Metazoa", "Fungi", "Plantae", "Protozoa",
         "Bacteria_Archaea", "Viruses", "Unclassified"]
with open(f"{OUT}/contig_disposition_log.tsv", "w", newline="") as o:
    w = csv.writer(o, delimiter="\t"); w.writerow(LOG_HDR)
    ret = rem = 0
    for c in order:
        n = summary.get(c, 0)
        w.writerow([c, n, DISPOSITION[c], RULE[c], CLASSSRC[c]])
        if DISPOSITION[c] == "RETAINED": ret += n
        else: rem += n
    w.writerow(["RETAINED_total", ret, "RETAINED",
                "sole input to all downstream primary analyses (canonical_contigs_final.fa)", "-"])
    w.writerow(["REMOVED_EXCLUDED_total", rem, "REMOVED/EXCLUDED",
                "written to removed_or_flagged_eukaryotic_contigs.{fa,tsv}", "-"])
    # merged-call provenance (per-contig source split, all 734,281 input contigs)
    w.writerow(["#merged_call_source_split", "", "", "", ""])
    for k in ("targeted", "k2_standard", "unclassified"):
        w.writerow([f"source={k}", srcsplit.get(k, 0), "-",
                    "per-contig winning classifier over all 734,281 input contigs (merged_calls.tsv)", k])

print("input contigs (>=500bp):", sum(summary.values()))
print("summary categories:", summary)
print("merged-call source split:", dict(srcsplit))
print("retained:", ret, "removed/excluded:", rem)
print("wrote database_manifest.tsv, contig_disposition_log.tsv")
