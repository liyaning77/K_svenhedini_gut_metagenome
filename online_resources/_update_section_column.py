#!/usr/bin/env python3
"""Update ONLY the 'manuscript_section_first_cited' column (col 5) in every
Online Resource index copy (tsv/md/xlsx), using verified citation locations.
Nothing else is touched: data sheets, Metadata sheet, captions, figures unchanged.
"""
import openpyxl, re, os

ROOT = "/ifs1/User/liyaning/kuanfulong1"

# Verified section of first citation, keyed by OR number.
SECTION = {
 1:  "Section 2.6 Assembly, contig-level screening and gene prediction",
 2:  "Section 2.1 Data source, sequencing and reproducibility workflow",
 3:  "Section 2.8 Taxonomic classification and Section 3.1 Taxonomic composition",
 4:  "Section 3.1 Taxonomic composition",
 5:  "Section 2.9 Functional annotation and Section 3.2 Functional annotation overview",
 6:  "Section 3.2 Functional annotation overview (additional KEGG pathways)",
 7:  "Section 2.10 KEGG pathway analysis and Section 3.2 Functional annotation overview",
 8:  "Section 2.11 CAZyme annotation and substrate-category mapping",
 9:  "Section 3.3 CAZyme profile",
 10: "Section 3.4 Taxon-resolved CAZyme assignment",
 11: "Section 2.13 Genome-resolved analysis and Section 3.5 MAG recovery",
 12: "Section 2.14 Ancillary BGC screening and Section 3.6 Biosynthetic gene cluster candidates",
 13: "Section 2.14 Ancillary AMR screening and Section 3.6 Antimicrobial resistance marker catalogue",
}

TSV = [
 "manuscript_final_support/online_resources_final/online_resource_index.tsv",
 "manuscript_final_support/biologia_submission_online_resources/online_resource_index.tsv",
 "github_release_package/K_svenhedini_gut_metagenome/online_resources/online_resource_index.tsv",
 "github_release_package/K_svenhedini_gut_metagenome/provenance/online_resource_index.tsv",
]
MD = [
 "manuscript_final_support/online_resources_final/online_resource_index.md",
 "manuscript_final_support/biologia_submission_online_resources/online_resource_index.md",
 "github_release_package/K_svenhedini_gut_metagenome/online_resources/online_resource_index.md",
]
XLSX = [
 "manuscript_final_support/online_resources_final/online_resource_index.xlsx",
 "manuscript_final_support/biologia_submission_online_resources/online_resource_index.xlsx",
 "github_release_package/K_svenhedini_gut_metagenome/online_resources/online_resource_index.xlsx",
]

changed = []

def or_num(cell0):
    m = re.search(r"(\d+)", str(cell0))
    return int(m.group(1)) if m else None

# ---------------- TSV ----------------
def do_tsv(rel):
    p = os.path.join(ROOT, rel)
    with open(p, encoding="utf-8") as fh:
        rows = [ln.rstrip("\n").split("\t") for ln in fh]
    hdr = rows[0]
    ci = hdr.index("manuscript_section_first_cited")
    n = 0
    for r in rows[1:]:
        if len(r) <= ci:
            continue
        num = or_num(r[0])
        if num in SECTION and r[ci] != SECTION[num]:
            r[ci] = SECTION[num]; n += 1
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("\n".join("\t".join(r) for r in rows) + "\n")
    changed.append((p, f"TSV col5 updated for {n} rows"))

# ---------------- MD ----------------
def do_md(rel):
    p = os.path.join(ROOT, rel)
    with open(p, encoding="utf-8") as fh:
        text = fh.read()
    # 1) fix the intro note: sections are now verified, not inferred
    text = text.replace(
        "Manuscript sections of first citation are **inferred** from workflow position (no manuscript document is present in the project tree).",
        "Manuscript sections of first citation are **verified** against the manuscript.")
    # 2) fix the column header label
    text = text.replace("| Section (inferred) |", "| Section (first cited) |")
    # 3) update each data row's Section cell (5th column of the pipe table)
    out = []
    n = 0
    for ln in text.split("\n"):
        s = ln.strip()
        if s.startswith("|") and re.match(r"\|\s*\d+\s*\|", s):
            cells = [c.strip() for c in ln.split("|")]
            # cells[0]='' , cells[1]=OR num, ... table col5 => cells[5]
            num = or_num(cells[1])
            if num in SECTION:
                cells[5] = " " + SECTION[num] + " "
                ln = "|".join(cells); n += 1
        out.append(ln)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))
    changed.append((p, f"MD updated: note+header descriptors + {n} row Section cells"))

# ---------------- XLSX ----------------
def do_xlsx(rel):
    p = os.path.join(ROOT, rel)
    wb = openpyxl.load_workbook(p)
    ws = wb["Online_Resource_index"]
    hdr = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
    ci = hdr.index("manuscript_section_first_cited") + 1
    n = 0
    for r in range(2, ws.max_row + 1):
        num = or_num(ws.cell(r, 1).value)
        if num in SECTION and ws.cell(r, ci).value != SECTION[num]:
            ws.cell(r, ci).value = SECTION[num]; n += 1
    wb.save(p)
    changed.append((p, f"XLSX 'Online_Resource_index' col{ci} updated for {n} rows; other sheets untouched"))

for f in TSV:  do_tsv(f)
for f in MD:   do_md(f)
for f in XLSX: do_xlsx(f)

print(f"Files modified: {len(changed)}")
for p, c in changed:
    print(f"  {p}\n      {c}")
