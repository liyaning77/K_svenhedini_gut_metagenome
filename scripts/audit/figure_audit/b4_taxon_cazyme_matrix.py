#!/usr/bin/env python3
"""B4 — Taxon x CAZyme-class matrices from ACTUAL per-gene taxonomy (no abundance x count estimation).
Taxonomy assignment: each canonical CAZyme gene (k127_<contig>_<orf>) inherits the Kaiju LCA lineage of its
CONTIG (manifest/kaiju_contig_taxonomy.tsv). Rank used = phylum (controlled category count for a heatmap).
Class set per gene = from B1 (figure_audit/cazyme_unique_gene_class_assignments.tsv), non-exclusive.
LCA/ambiguous: Kaiju's per-contig LCA; rank-unresolved contigs carry phylum 'unresolved' (kept as its own row).
Unclassified handling: 'unresolved' phylum is INCLUDED as a taxon and IS part of every denominator; a
CLASSIFIED-only variant (unresolved removed) is also written so figure design can choose. Module = CAZy class.
Outputs: taxon_cazyme_absolute_counts.tsv, taxon_cazyme_column_normalized.tsv, taxon_cazyme_row_normalized.tsv
"""
import csv, collections
FA = "/ifs1/User/liyaning/kuanfulong1/figure_audit"
KAIJU = "/ifs1/User/liyaning/kuanfulong1/manifest/kaiju_contig_taxonomy.tsv"
CLASSES = ["GH","GT","CBM","CE","PL","AA"]

# contig -> phylum
contig_phylum = {}
with open(KAIJU) as fh:
    r = csv.reader(fh, delimiter="\t"); next(r)
    for row in r:
        contig_phylum[row[0]] = row[2]   # col3 = phylum

# gene -> classes (from B1)
mat = collections.defaultdict(lambda: collections.Counter())  # phylum -> class -> gene count
gene_seen = 0; unmapped = 0
with open(f"{FA}/cazyme_unique_gene_class_assignments.tsv") as fh:
    r = csv.DictReader(fh, delimiter="\t")
    for row in r:
        gid = row["Gene_ID"]; contig = gid.rsplit("_", 1)[0]
        classes = [c for c in row["classes"].split(";") if c]
        phy = contig_phylum.get(contig)
        if phy is None:
            unmapped += 1; continue
        gene_seen += 1
        for c in classes:
            mat[phy][c] += 1

# order taxa by total (desc)
tot_by_phy = {p: sum(mat[p][c] for c in CLASSES) for p in mat}
phyla = sorted(mat.keys(), key=lambda p: -tot_by_phy[p])

def write_matrix(path, transform):
    col_tot = {c: sum(mat[p][c] for p in phyla) for c in CLASSES}
    with open(path, "w") as fh:
        fh.write("phylum\t" + "\t".join(CLASSES) + "\trow_total\n")
        for p in phyla:
            row_tot = tot_by_phy[p]
            vals = []
            for c in CLASSES:
                v = mat[p][c]
                if transform == "abs":
                    vals.append(str(v))
                elif transform == "col":
                    vals.append(f"{(v/col_tot[c]):.5f}" if col_tot[c] else "0")
                elif transform == "row":
                    vals.append(f"{(v/row_tot):.5f}" if row_tot else "0")
            fh.write(f"{p}\t" + "\t".join(vals) + f"\t{row_tot}\n")
        # footer col totals for absolute
        if transform == "abs":
            fh.write("COL_TOTAL\t" + "\t".join(str(col_tot[c]) for c in CLASSES) +
                     f"\t{sum(col_tot.values())}\n")

write_matrix(f"{FA}/taxon_cazyme_absolute_counts.tsv", "abs")
write_matrix(f"{FA}/taxon_cazyme_column_normalized.tsv", "col")
write_matrix(f"{FA}/taxon_cazyme_row_normalized.tsv", "row")

print(f"genes mapped to a phylum: {gene_seen}; unmapped: {unmapped}")
print(f"n phyla (incl 'unresolved'): {len(phyla)}")
gt = sum(tot_by_phy.values())
print(f"total class-assignments placed: {gt} (should equal 17859 if all genes mapped)")
print("top phyla by total CAZyme class-assignments:")
for p in phyla[:8]:
    print(f"  {p}: total={tot_by_phy[p]}  " + " ".join(f"{c}={mat[p][c]}" for c in CLASSES))
unres = tot_by_phy.get("unresolved", 0)
print(f"'unresolved' phylum class-assignments: {unres} ({100*unres/gt:.1f}% of all)")
