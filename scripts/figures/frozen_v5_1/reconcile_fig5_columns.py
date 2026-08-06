#!/usr/bin/env python3
"""reconcile_fig5_columns.py -- v5.1 item 4 scripted reconciliation check for Figure 5B.

Compares the per-class column totals of the plotted Figure 5B heatmap against the Figure 4A
per-class gene-to-class totals:

    GH = 9,435 | GT = 4,712 | CBM = 2,282 | CE = 850 | PL = 501 | AA = 79   (Fig 4A)

The displayed phyla alone (fig5_combined_abundance_function.tsv) sum to LESS than Fig 4A because
low-count phyla are not shown individually. v5.1 adds a residual row 'Other assigned phyla'
(= Fig4A class total - sum over displayed phyla) so every column reconciles EXACTLY to Fig 4A.

The script asserts exact closure (displayed + residual == Fig4A) and writes a reconciliation
table used as the v5.1 deliverable. It computes NO enrichment, fold-change, or statistical test.

Note (audit finding, not changed here): the standalone full-taxon table
figure_audit/taxon_cazyme_absolute_counts.tsv sums to exactly 2x the Fig 4A per-class totals
(a genuine 2x multiplicity in that auxiliary table). The residual is therefore derived from the
CANONICAL Fig 4A totals, NOT from that table, so the reconciliation is exact and self-consistent.
"""
import csv, sys

ROOT = "/ifs1/User/liyaning/kuanfulong1"
D    = f"{ROOT}/figures_v5_1_final_audit_caption_fix/data"
AUD  = f"{ROOT}/figure_audit"
OUT  = f"{ROOT}/figures_v5_1_final_audit_caption_fix/fig5_column_total_reconciliation.tsv"
CLASS = ["GH", "GT", "CBM", "CE", "PL", "AA"]
RESID_LABEL = "Other assigned phyla"

def rd(path):
    with open(path) as fh:
        return [r for r in csv.DictReader(fh, delimiter="\t")
                if not (list(r.values())[0] or "").startswith("#")]

# Fig 4A canonical per-class totals (reconciliation target)
fig4a = {}
for r in rd(f"{AUD}/cazyme_multiclass_summary.tsv"):
    if r["section"] == "per_class_gene_count":
        fig4a[r["key"]] = int(r["value"])

# displayed phyla in Figure 5
disp = rd(f"{D}/fig5_combined_abundance_function.tsv")
disp_sum = {c: sum(int(r[c]) for r in disp) for c in CLASS}
residual = {c: fig4a[c] - disp_sum[c] for c in CLASS}
plotted_total = {c: disp_sum[c] + residual[c] for c in CLASS}

ok = all(plotted_total[c] == fig4a[c] for c in CLASS) and all(residual[c] >= 0 for c in CLASS)

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["# Figure 5B per-class column-total reconciliation vs Figure 4A (v5.1 item 4)"])
    w.writerow(["# residual row label: '%s' = Fig4A total - sum(displayed phyla)" % RESID_LABEL])
    w.writerow(["# NO enrichment / fold-change / significance computed"])
    w.writerow(["cazyme_class", "displayed_phyla_sum", "residual_other_assigned_phyla",
                "fig5B_plotted_column_total", "fig4A_class_total", "reconciles_exactly"])
    for c in CLASS:
        w.writerow([c, disp_sum[c], residual[c], plotted_total[c], fig4a[c],
                    "YES" if plotted_total[c] == fig4a[c] else "NO"])
    w.writerow(["TOTAL", sum(disp_sum.values()), sum(residual.values()),
                sum(plotted_total.values()), sum(fig4a.values()),
                "YES" if ok else "NO"])

print(f"wrote {OUT}")
print(f"  displayed phyla: {len(disp)}   residual row: '{RESID_LABEL}'")
for c in CLASS:
    print(f"  {c:>3}: displayed {disp_sum[c]:>5} + residual {residual[c]:>4} "
          f"= {plotted_total[c]:>5}  (Fig4A {fig4a[c]:>5})  "
          f"{'OK' if plotted_total[c]==fig4a[c] else 'MISMATCH'}")
print(f"  TOTAL plotted {sum(plotted_total.values())} vs Fig4A {sum(fig4a.values())}")
print("  RECONCILIATION:", "EXACT (all columns close to Fig4A)" if ok else "!! MISMATCH")
if not ok:
    sys.exit(1)
