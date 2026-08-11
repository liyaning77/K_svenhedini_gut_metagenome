#!/usr/bin/env python3
"""
Build Online Resource 1 (DB manifest + contig disposition, multi-sheet) and
Online Resource 2 (software versions & commands) as .xlsx from the frozen task deliverables.
"""
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

ROOT = "/ifs1/User/liyaning/kuanfulong1"
SUP = f"{ROOT}/manuscript_final_support"
OUT = f"{SUP}/online_resources_final"
HEAD_FILL = PatternFill("solid", fgColor="0072B2")
HEAD_FONT = Font(bold=True, color="FFFFFF")

def read_tsv(path):
    with open(path) as fh:
        rows = [ln.rstrip("\n").split("\t") for ln in fh]
    return rows[0], rows[1:]

def style_header(ws, ncol):
    for c in range(1, ncol + 1):
        cell = ws.cell(1, c); cell.fill = HEAD_FILL; cell.font = HEAD_FONT
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"

def autosize(ws, maxw=70):
    for col in ws.columns:
        L = max((len(str(c.value)) for c in col if c.value is not None), default=8)
        ws.column_dimensions[col[0].column_letter].width = min(maxw, max(10, L + 2))

def add_tsv_sheet(wb, title, path, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    h, rows = read_tsv(path)
    ws.append(h)
    for r in rows: ws.append(r)
    style_header(ws, len(h)); autosize(ws)
    return ws

def add_notes_sheet(wb, title, md_path):
    ws = wb.create_sheet(title)
    ws.column_dimensions["A"].width = 110
    for i, line in enumerate(open(md_path), start=1):
        txt = line.rstrip("\n")
        cell = ws.cell(i, 1, txt)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if txt.startswith("# "):
            cell.value = txt[2:]; cell.font = Font(bold=True, size=13)
        elif txt.startswith("## "):
            cell.value = txt[3:]; cell.font = Font(bold=True, size=11)
        elif txt.startswith("### "):
            cell.value = txt[4:]; cell.font = Font(bold=True)
    return ws

# ---- OR1: three sheets (manifest, disposition, notes) ----
wb = openpyxl.Workbook()
add_tsv_sheet(wb, "database_manifest", f"{SUP}/task1_db_manifest/database_manifest.tsv", first=True)
add_tsv_sheet(wb, "contig_disposition", f"{SUP}/task1_db_manifest/contig_disposition_log.tsv")
add_notes_sheet(wb, "reproducibility_notes", f"{SUP}/task1_db_manifest/contig_screening_reproducibility_notes.md")
p1 = f"{OUT}/Online_Resource_01_database_manifest_and_contig_disposition.xlsx"
wb.save(p1); print("OR1 ->", p1, "sheets:", [ws.title for ws in wb.worksheets])

# ---- OR2: sequencing QC report + software versions (data sheets + notes) ----
wb = openpyxl.Workbook()
qc = add_tsv_sheet(wb, "sequencing_QC_report", f"{SUP}/task2_software/sequencing_qc_report.tsv", first=True)
# provenance footnote under the QC table
qc.append([])
qc.append(["Source: 1_QC/STAT_result.xls (vendor QC report; project XS01KF2024010171, MGI platform, "
           "released 2025-10-22). Single sample Dms01 (group S1). Retained verbatim from the vendor "
           "report; definitions from 1_QC/readme.doc."])
add_tsv_sheet(wb, "software_versions", f"{SUP}/task2_software/software_versions_and_commands.tsv")
add_notes_sheet(wb, "notes", f"{SUP}/task2_software/software_versions_and_commands.md")
p2 = f"{OUT}/Online_Resource_02_software_versions_and_commands.xlsx"
wb.save(p2); print("OR2 ->", p2, "sheets:", [ws.title for ws in wb.worksheets])
