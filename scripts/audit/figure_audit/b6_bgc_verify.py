#!/usr/bin/env python3
"""B6 — intact-BGC (63) verification & reconciliation.
Facts established from scripts/step_lib_9_29.sh step_25 + scripts/merge_bgc.py:
  antiSMASH 8.0.4 : run PER-MAG on the 3 medium+ MAGs (bin.15/bin.2/bin.23). 19 regions, ALL contig_edge=True
                    -> all 19 'truncated'. antiSMASH contributes 0 to the intact set.
  GECCO 0.10.3    : run ASSEMBLY-LEVEL on step9 canonical_contigs_1000bp.fa. 63 clusters, status HARDCODED
                    'intact' in merge_bgc.py (line 51) with NO contig-edge test.
So '63 intact BGCs' = 63 GECCO assembly-level clusters labelled intact by fiat.
This script re-derives a genuine contig-edge check for those 63 (join to contig lengths) to quantify how
many actually abut a contig end (i.e. are likely truncated), and tallies classes. VERIFICATION ONLY.
"""
import csv, collections
FA = "/ifs1/User/liyaning/kuanfulong1/figure_audit"
MERGED = "/ifs1/User/liyaning/kuanfulong1/manifest/bgc_merged_calls.tsv"
GECCO = "/ifs1/User/liyaning/kuanfulong1/production/step25/gecco/canonical_contigs_1000bp.clusters.tsv"
TAX = "/ifs1/User/liyaning/kuanfulong1/manifest/contig_gc_coverage_taxonomy.tsv"
EDGE_MARGIN = 10  # bp: cluster start<=margin or end>=len-margin => abuts contig edge

# contig lengths
clen = {}
with open(TAX) as fh:
    r = csv.DictReader(fh, delimiter="\t")
    for row in r:
        clen[row["contig"]] = int(row["length"])

# GECCO cluster coords/type
gc = {}
with open(GECCO) as fh:
    r = csv.DictReader(fh, delimiter="\t")
    for row in r:
        gc[row["sequence_id"]] = (int(row["start"]), int(row["end"]), row["type"])

# the 63 intact (GECCO) rows from merged file
cat_rows = []
class_count = collections.Counter()
edge_abut = 0
with open(MERGED) as fh:
    r = csv.DictReader(fh, delimiter="\t")
    for row in r:
        if row["status"] != "intact":
            continue
        contig = row["contig"]; bclass = row["bgc_class"]
        L = clen.get(contig)
        s, e, gtype = gc.get(contig, (int(row["start"]), int(row["end"]), bclass))
        left = (s <= EDGE_MARGIN)
        right = (L is not None and e >= L - EDGE_MARGIN)
        abuts = left or right
        if abuts:
            edge_abut += 1
        class_count[bclass] += 1
        cat_rows.append({
            "contig": contig, "bgc_class": bclass, "gecco_type": gtype,
            "start": s, "end": e, "contig_len": (L if L is not None else "NA"),
            "abuts_left_edge": int(left), "abuts_right_edge": int(right),
            "edge_truncated_recomputed": int(abuts), "labelled_status": "intact", "source": row["prediction_source"],
        })

cols = ["contig","bgc_class","gecco_type","start","end","contig_len",
        "abuts_left_edge","abuts_right_edge","edge_truncated_recomputed","labelled_status","source"]
with open(f"{FA}/intact_bgc_63_catalogue.tsv", "w") as fh:
    fh.write("\t".join(cols)+"\n")
    for r in cat_rows:
        fh.write("\t".join(str(r[c]) for c in cols)+"\n")

with open(f"{FA}/intact_bgc_class_counts.tsv", "w") as fh:
    fh.write("bgc_class\tn_intact\tpct_of_63\n")
    for c, n in class_count.most_common():
        fh.write(f"{c}\t{n}\t{round(100*n/len(cat_rows),1)}\n")

print(f"intact rows (GECCO): {len(cat_rows)}")
print(f"class counts: {dict(class_count)}")
print(f"re-derived contig-edge-abutting (margin {EDGE_MARGIN}bp): {edge_abut}/{len(cat_rows)} "
      f"({100*edge_abut/len(cat_rows):.0f}%) -> these are NOT truly 'intact' by a contig-edge test")
print(f"genuinely edge-free (both ends internal): {len(cat_rows)-edge_abut}/{len(cat_rows)}")
