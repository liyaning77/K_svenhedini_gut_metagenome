#!/usr/bin/env python3
"""
Task 3 — CAZyme family-to-substrate mapping table.
Joins the frozen substrate-decision table (cazy_family_substrate_map.v3.tsv, byte-identical
across figure versions v5/v5.1, MD5 f22c160a9b4026d15b9a7cb83229d097) with the per-family
gene counts (cazyme_family_counts_v2.tsv) used for Figures 4A/4B.

No biological value is invented here: every column is copied verbatim from the frozen source
table; only n_genes is joined in from the counts table and an explicit inclusion-decision label
is derived deterministically from the source's own main_text_eligible / evidence_strength /
functional_category fields (the exact rule Fig4C uses in figlib_v5_1.py::draw_fig4c).
"""
import csv, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

ROOT = "/ifs1/User/liyaning/kuanfulong1"
FIGDATA = f"{ROOT}/figures_v5_1_final_audit_caption_fix/data"
OUT = f"{ROOT}/manuscript_final_support/task3_cazy"

srcmap = f"{FIGDATA}/cazy_family_substrate_map.v3.tsv"
counts = f"{FIGDATA}/cazyme_family_counts_v2.tsv"

def rd(p):
    with open(p) as fh:
        return list(csv.DictReader(fh, delimiter="\t"))

nmap = {r["cazy_family"]: int(r["n_genes"]) for r in rd(counts)}

# High-confidence operational definition (documented in cazy_substrate_mapping_notes.md):
#   evidence_strength == "high" AND catalytic_or_binding_role == "catalytic"
#   AND functional_category == "Plant/fungal substrate degradation-associated"
#   AND main_text_eligible == "TRUE"
# This is exactly the predicate figlib_v5_1.draw_fig4c() uses to build the Fig4C main panel
# (plus the coarse-substrate aggregation). Binding-only modules are high-evidence for
# *binding* but are not standalone catalytic degradation evidence, so they are main-text-excluded.

def decision(r):
    if r["main_text_eligible"] == "TRUE":
        return "INCLUDED (main-text substrate panel, Fig 4C)"
    return "EXCLUDED (from main-text substrate panel)"

def highconf(r):
    return ("YES" if (r["evidence_strength"] == "high"
                      and r["catalytic_or_binding_role"] == "catalytic"
                      and r["functional_category"] == "Plant/fungal substrate degradation-associated"
                      and r["main_text_eligible"] == "TRUE")
            else "no")

rows = rd(srcmap)
hdr = ["cazy_family", "cazyme_class", "n_genes_in_catalogue", "functional_category",
       "mapped_substrate_module", "inclusion_decision", "high_confidence",
       "evidence_strength", "catalytic_or_binding_role", "dietary_relevance",
       "non_exclusive_membership", "main_text_eligible",
       "evidence_source", "reason_and_substrate_ambiguity_note"]

def classof(fam):
    # class prefix: strip trailing digits
    for c in ("CBM", "GH", "GT", "PL", "CE", "AA"):
        if fam.startswith(c):
            return c
    return "NA"

out_rows = []
for r in rows:
    fam = r["cazy_family"]
    out_rows.append({
        "cazy_family": fam,
        "cazyme_class": classof(fam),
        "n_genes_in_catalogue": nmap.get(fam, 0),
        "functional_category": r["functional_category"],
        "mapped_substrate_module": r["substrate_module"],
        "inclusion_decision": decision(r),
        "high_confidence": highconf(r),
        "evidence_strength": r["evidence_strength"],
        "catalytic_or_binding_role": r["catalytic_or_binding_role"],
        "dietary_relevance": r["dietary_relevance"],
        "non_exclusive_membership": r["non_exclusive_membership"],
        "main_text_eligible": r["main_text_eligible"],
        "evidence_source": r["evidence_source"],
        "reason_and_substrate_ambiguity_note": r["reviewer_note"],
    })

# stable, reviewer-friendly order: included first (by n_genes desc), then excluded (by n_genes desc)
out_rows.sort(key=lambda x: (x["inclusion_decision"].startswith("EXCLUDED"),
                             -x["n_genes_in_catalogue"]))

# ---- TSV
tsv = f"{OUT}/Online_Resource_CAZy_family_substrate_mapping.tsv"
with open(tsv, "w", newline="") as o:
    w = csv.DictWriter(o, fieldnames=hdr, delimiter="\t")
    w.writeheader()
    for r in out_rows:
        w.writerow(r)

# ---- XLSX
wb = Workbook(); ws = wb.active; ws.title = "CAZy_substrate_mapping"
head_fill = PatternFill("solid", fgColor="0072B2")
inc_fill = PatternFill("solid", fgColor="E6F5EF")
head_font = Font(bold=True, color="FFFFFF")
ws.append([h.replace("_", " ") for h in hdr])
for c in ws[1]:
    c.fill = head_fill; c.font = head_font
    c.alignment = Alignment(wrap_text=True, vertical="center")
for r in out_rows:
    ws.append([r[h] for h in hdr])
    if r["inclusion_decision"].startswith("INCLUDED"):
        for c in ws[ws.max_row]:
            c.fill = inc_fill
widths = [10, 8, 10, 34, 34, 34, 8, 10, 12, 10, 12, 12, 24, 60]
for i, wd in enumerate(widths, 1):
    ws.column_dimensions[chr(64 + i) if i <= 26 else "A" + chr(64 + i - 26)].width = wd
ws.freeze_panes = "A2"
xlsx = f"{OUT}/Online_Resource_CAZy_family_substrate_mapping.xlsx"
wb.save(xlsx)

# ---- summary for notes
inc = [r for r in out_rows if r["inclusion_decision"].startswith("INCLUDED")]
exc = [r for r in out_rows if r["inclusion_decision"].startswith("EXCLUDED")]
hc = [r for r in out_rows if r["high_confidence"] == "YES"]
print(f"total families: {len(out_rows)}")
print(f"INCLUDED (main-text Fig4C): {len(inc)}")
print(f"EXCLUDED: {len(exc)}")
print(f"high_confidence YES: {len(hc)}")
print(f"included genes summed: {sum(r['n_genes_in_catalogue'] for r in inc)}")
cats = collections.Counter(r["functional_category"] for r in out_rows)
for k, v in cats.most_common():
    print(f"  cat {k}: {v}")
print("wrote", tsv)
print("wrote", xlsx)
