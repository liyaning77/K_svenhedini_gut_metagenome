#!/usr/bin/env python3
"""B1 — CAZyme class-count reconciliation on the CANONICAL Step-12 >=2-of-3 catalogue (15,593 genes).
Source: production/step12/out/overview.txt (cols: Gene ID, EC#, HMMER, eCAMI, DIAMOND, #ofTools).
Rule: a gene's CAZy CLASS set = distinct classes over the UNION of family tokens from the three tool
columns (HMMER/eCAMI/DIAMOND). Each gene contributes AT MOST ONCE per class (per-gene-per-class), never
per family occurrence. Classes: GH, GT, CBM, CE, PL, AA. This is the counting level the six target numbers
(GH 9435 ... total 17859) use; it is NON-exclusive class membership, not a partition of 15,593 genes.
Emits the two required tables + prints the reconciliation.
"""
import csv, re, collections
SRC = "/ifs1/User/liyaning/kuanfulong1/production/step12/out/overview.txt"
OUTD = "/ifs1/User/liyaning/kuanfulong1/figure_audit"
CLASSES = ["GH", "GT", "CBM", "CE", "PL", "AA"]
# match a CAZy family token's class prefix; CBM before CE isn't ambiguous (distinct letters). Order longest first.
CLASS_RE = re.compile(r'^(CBM|GH|GT|CE|PL|AA)\d')

def tokens(cell):
    """split a tool cell into family tokens, stripping coordinates '(a-b)'; '-' = no call."""
    if cell is None or cell.strip() in ("", "-"):
        return []
    out = []
    for part in cell.split('+'):
        part = re.sub(r'\(.*?\)', '', part).strip()
        for sub in re.split(r'[|]', part):
            sub = sub.strip()
            if sub:
                out.append(sub)
    return out

def classes_of(fam):
    m = CLASS_RE.match(fam)
    return m.group(1) if m else None

genes = []            # (gid, sorted class tuple, n_families_union, raw family set)
class_gene_count = collections.Counter()
nclass_dist = collections.Counter()
combo_count = collections.Counter()
same_class_multi_family = 0   # genes with >1 distinct family mapping to the same class
with open(SRC) as fh:
    r = csv.reader(fh, delimiter='\t')
    header = next(r)
    hi = {h: i for i, h in enumerate(header)}
    for row in r:
        if len(row) <= hi['#ofTools']:
            continue
        try:
            ntool = int(row[hi['#ofTools']])
        except ValueError:
            continue
        if ntool < 2:
            continue
        gid = row[hi['Gene ID']]
        fams = set()
        for col in ('HMMER', 'eCAMI', 'DIAMOND'):
            for t in tokens(row[hi[col]]):
                fams.add(t)
        # map families -> classes
        cls_to_fams = collections.defaultdict(set)
        for f in fams:
            c = classes_of(f)
            if c:
                cls_to_fams[c].add(f)
        clsset = tuple(sorted(cls_to_fams.keys()))
        genes.append((gid, clsset, len(fams), sorted(fams)))
        for c in clsset:
            class_gene_count[c] += 1
            if len(cls_to_fams[c]) > 1:
                same_class_multi_family += 1
        nclass_dist[len(clsset)] += 1
        if clsset:
            combo_count['+'.join(clsset)] += 1

# ---- write per-gene table ----
with open(f"{OUTD}/cazyme_unique_gene_class_assignments.tsv", "w") as fh:
    fh.write("Gene_ID\tn_classes\tclasses\tn_families_union\tfamilies\n")
    for gid, clsset, nf, fams in genes:
        fh.write(f"{gid}\t{len(clsset)}\t{';'.join(clsset)}\t{nf}\t{';'.join(fams)}\n")

# ---- write multiclass summary ----
total_genes = len(genes)
total_assign = sum(class_gene_count.values())
with open(f"{OUTD}/cazyme_multiclass_summary.tsv", "w") as fh:
    fh.write("section\tkey\tvalue\n")
    fh.write(f"totals\tunique_genes\t{total_genes}\n")
    fh.write(f"totals\ttotal_class_assignments\t{total_assign}\n")
    for c in CLASSES:
        fh.write(f"per_class_gene_count\t{c}\t{class_gene_count[c]}\n")
    for k in sorted(nclass_dist):
        lab = f"{k}" if k < 4 else ">=4"
        fh.write(f"genes_by_n_classes\t{k}\t{nclass_dist[k]}\n")
    # collapse >=4
    ge4 = sum(v for k, v in nclass_dist.items() if k >= 4)
    fh.write(f"genes_by_n_classes_grouped\t1\t{nclass_dist.get(1,0)}\n")
    fh.write(f"genes_by_n_classes_grouped\t2\t{nclass_dist.get(2,0)}\n")
    fh.write(f"genes_by_n_classes_grouped\t3\t{nclass_dist.get(3,0)}\n")
    fh.write(f"genes_by_n_classes_grouped\t>=4\t{ge4}\n")
    for combo, n in combo_count.most_common(15):
        fh.write(f"top_combination\t{combo}\t{n}\n")
    fh.write(f"note\tgenes_with_multiple_families_same_class\t{same_class_multi_family}\n")

# ---- print reconciliation ----
print(f"unique genes (>=2 tools): {total_genes}")
print(f"per-class GENE counts (non-exclusive):")
for c in CLASSES:
    print(f"  {c}: {class_gene_count[c]}")
print(f"sum of per-class gene counts = {total_assign}")
print(f"genes by #classes: 1={nclass_dist.get(1,0)} 2={nclass_dist.get(2,0)} 3={nclass_dist.get(3,0)} >=4={sum(v for k,v in nclass_dist.items() if k>=4)}")
print(f"sum check: total_assign - unique_genes = {total_assign - total_genes} extra assignments from multiclass genes")
print("top combinations:", combo_count.most_common(8))
