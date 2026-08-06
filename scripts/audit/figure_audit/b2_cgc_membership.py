#!/usr/bin/env python3
"""B2 — CGC component-membership audit. Source: production/step13/v19.1_out/cgc_standard.out.
Unique CGC identity = (Contig ID, CGC#)  [CGC# is numbered per contig]  -> 1,371 CGCs.
Signature components tracked: CAZyme, TC, TF, STP, STS. 'null' genes (intervening) reported as 'other'.
Emits: cgc_component_membership.tsv (per CGC), cgc_exact_combination_counts.tsv (partition over signature
components), cgc_marginal_component_counts.tsv (non-exclusive 'contains X' counts).
"""
import csv, collections
SRC = "/ifs1/User/liyaning/kuanfulong1/production/step13/v19.1_out/cgc_standard.out"
OUTD = "/ifs1/User/liyaning/kuanfulong1/figure_audit"
SIG = ["CAZyme", "TC", "TF", "STP", "STS"]

cgc = collections.defaultdict(lambda: collections.Counter())  # (contig,cgc#) -> gene-type counter
with open(SRC) as fh:
    r = csv.DictReader(fh, delimiter='\t')
    for row in r:
        key = (row["Contig ID"], row["CGC#"])
        cgc[key][row["Gene Type"]] += 1

rows = []
marginal = collections.Counter()
exact = collections.Counter()
for (contig, cid), cnt in cgc.items():
    present = {s: (cnt.get(s, 0) > 0) for s in SIG}
    other = cnt.get("null", 0)
    for s in SIG:
        if present[s]:
            marginal[s] += 1
    if other > 0:
        marginal["other(null)"] += 1
    combo = "+".join([s for s in SIG if present[s]]) or "NONE"
    exact[combo] += 1
    rows.append({
        "contig": contig, "cgc": cid,
        "n_genes": sum(cnt.values()),
        "CAZyme": int(present["CAZyme"]), "TC": int(present["TC"]),
        "TF": int(present["TF"]), "STP": int(present["STP"]), "STS": int(present["STS"]),
        "other_null": other,
        "n_CAZyme": cnt.get("CAZyme", 0), "n_TC": cnt.get("TC", 0),
        "n_TF": cnt.get("TF", 0), "n_STP": cnt.get("STP", 0),
        "signature_combo": combo,
    })

cols = ["contig","cgc","n_genes","CAZyme","TC","TF","STP","STS","other_null",
        "n_CAZyme","n_TC","n_TF","n_STP","signature_combo"]
with open(f"{OUTD}/cgc_component_membership.tsv", "w") as fh:
    fh.write("\t".join(cols)+"\n")
    for r in sorted(rows, key=lambda x:(x["contig"], x["cgc"])):
        fh.write("\t".join(str(r[c]) for c in cols)+"\n")

with open(f"{OUTD}/cgc_exact_combination_counts.tsv", "w") as fh:
    fh.write("exact_signature_combination\tn_CGCs\tpct_of_1371\n")
    for combo, n in exact.most_common():
        fh.write(f"{combo}\t{n}\t{round(100*n/len(rows),2)}\n")

with open(f"{OUTD}/cgc_marginal_component_counts.tsv", "w") as fh:
    fh.write("component\tn_CGCs_containing\tpct_of_1371\n")
    for s in SIG + ["other(null)"]:
        fh.write(f"{s}\t{marginal[s]}\t{round(100*marginal[s]/len(rows),2)}\n")

print(f"total unique CGCs: {len(rows)}")
print(f"sum of exact combinations (must = {len(rows)}): {sum(exact.values())}")
print("MARGINAL (non-exclusive, 'contains'):")
for s in SIG + ["other(null)"]:
    print(f"  {s}: {marginal[s]}")
print(f"marginal sum = {sum(marginal[s] for s in SIG)} (> {len(rows)} => overlapping membership)")
print("EXACT combinations (partition):")
for combo, n in exact.most_common():
    print(f"  {combo}: {n}")
# check every CGC contains a CAZyme
no_caz = sum(1 for r in rows if not r["CAZyme"])
print(f"CGCs lacking a CAZyme: {no_caz}")
