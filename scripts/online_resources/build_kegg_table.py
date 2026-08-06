#!/usr/bin/env python3
"""
Task 4 — full KEGG pathway statistics table.
Aggregates the eggNOG-mapper KEGG_Pathway column over the 988,084-gene non-redundant catalogue
and annotates each pathway with (a) its gene count, (b) percentage of the NR catalogue,
(c) whether/where it appears in the main figure (Figure 3) vs supplementary (Figure S3B) vs
not shown, using the frozen Figure-3 audit table as the authoritative selection record.

Naming: the 16 pathways that were curated for Figure 3 carry their documented names from
fig3_ecological_modules_audit.tsv (verbatim). For the remaining pathways no local KEGG
pathway-name map is available on this offline system (only KO-number names exist under
humann3_databases/utility_mapping), so the KEGG pathway ID is retained as the authoritative
identifier and the name column is left as the standard KEGG map reference (id-based). This is
marked explicitly rather than inventing names.
"""
import csv, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

ROOT = "/ifs1/User/liyaning/kuanfulong1"
ANN = f"{ROOT}/production/step14/eggnog.emapper.annotations"
FIG3 = f"{ROOT}/figures_v5_1_final_audit_caption_fix/data/fig3_ecological_modules_audit.tsv"
OUT = f"{ROOT}/manuscript_final_support/task4_kegg"
NR = 988084  # non-redundant gene catalogue size (manifest/final_metrics.tsv, RUN_COMPLETE_SUMMARY)

# ---- authoritative Figure-3 selection record (curated, frozen) ----
fig3 = {}
with open(FIG3) as fh:
    for r in csv.DictReader(fh, delimiter="\t"):
        fig3[r["source_identifier"]] = r  # ko00500 -> row

# ---- aggregate KEGG_Pathway column (ko-prefixed, deduped per gene) ----
cnt = collections.Counter(); genes_with_any = 0
with open(ANN) as fh:
    for line in fh:
        if line.startswith("#"):
            continue
        f = line.rstrip("\n").split("\t")
        if len(f) < 10:
            continue
        seen = set()
        for tok in f[9].split(","):
            tok = tok.strip()
            if tok.startswith("ko") and tok[2:].isdigit():
                seen.add(tok)
        if seen:
            genes_with_any += 1
        for k in seen:
            cnt[k] += 1

KEGG_DENOM = genes_with_any  # 321,565 genes carry >=1 KEGG pathway

rows = []
for kid, n in cnt.items():
    f3 = fig3.get(kid)
    if f3:
        name = f3["pathway_or_module"]
        grp = f3["ecological_group"]
        status = f3["inclusion_status"]  # included / supplementary
        rationale = f3["inclusion_rationale"]
        caution = f3["caution_note"]
        figure = "Main Figure 3" if status == "included" else "Supplementary Figure S3B"
    else:
        name = f"KEGG pathway {kid} (standard KEGG reference name; no local name map on offline system)"
        grp = ""
        status = "not_shown"
        rationale = "not part of the pre-defined ecological grouping (see KEGG_pathway_selection_rule.md)"
        caution = ""
        figure = "Not shown (full table only)"
    rows.append({
        "kegg_pathway_id": kid,
        "pathway_name": name,
        "ecological_group": grp,
        "gene_count": n,
        "pct_of_nr_catalogue_988084": round(100 * n / NR, 4),
        "pct_of_kegg_annotated_321565": round(100 * n / KEGG_DENOM, 4),
        "figure_placement": figure,
        "selection_status": status,
        "selection_rationale": rationale,
        "caution_note": caution,
    })

rows.sort(key=lambda x: -x["gene_count"])

hdr = ["kegg_pathway_id", "pathway_name", "ecological_group", "gene_count",
       "pct_of_nr_catalogue_988084", "pct_of_kegg_annotated_321565",
       "figure_placement", "selection_status", "selection_rationale", "caution_note"]

tsv = f"{OUT}/Online_Resource_full_KEGG_pathway_statistics.tsv"
with open(tsv, "w", newline="") as o:
    w = csv.DictWriter(o, fieldnames=hdr, delimiter="\t")
    w.writeheader()
    for r in rows:
        w.writerow(r)

wb = Workbook(); ws = wb.active; ws.title = "KEGG_pathway_statistics"
head_fill = PatternFill("solid", fgColor="0072B2"); head_font = Font(bold=True, color="FFFFFF")
main_fill = PatternFill("solid", fgColor="D6E9F5"); supp_fill = PatternFill("solid", fgColor="FCEEDB")
ws.append([h.replace("_", " ") for h in hdr])
for c in ws[1]:
    c.fill = head_fill; c.font = head_font
    c.alignment = Alignment(wrap_text=True, vertical="center")
for r in rows:
    ws.append([r[h] for h in hdr])
    if r["selection_status"] == "included":
        for c in ws[ws.max_row]:
            c.fill = main_fill
    elif r["selection_status"] == "supplementary":
        for c in ws[ws.max_row]:
            c.fill = supp_fill
widths = [14, 46, 32, 11, 16, 16, 22, 16, 44, 34]
for i, wd in enumerate(widths, 1):
    col = ws.cell(row=1, column=i).column_letter
    ws.column_dimensions[col].width = wd
ws.freeze_panes = "A2"
xlsx = f"{OUT}/Online_Resource_full_KEGG_pathway_statistics.xlsx"
wb.save(xlsx)

inc = [r for r in rows if r["selection_status"] == "included"]
supp = [r for r in rows if r["selection_status"] == "supplementary"]
print(f"distinct KEGG pathways: {len(rows)}")
print(f"NR catalogue denom: {NR}; KEGG-annotated genes: {KEGG_DENOM}")
print(f"main-figure (included): {len(inc)}  supplementary: {len(supp)}")
print(f"Fig3-curated total rows matched: {len(inc)+len(supp)} / 16 expected")
print("wrote", tsv)
print("wrote", xlsx)
