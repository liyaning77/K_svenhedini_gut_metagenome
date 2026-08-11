#!/usr/bin/env python3
"""
Build Online Resource 12 (BGC candidate screening) and Online Resource 13 (AMR marker catalogue)
as multi-sheet .xlsx directly from the frozen production source tables. No count is altered.
A README/provenance sheet is added to each with source path, tool/version, and caveats.
"""
import csv, collections, openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

ROOT = "/ifs1/User/liyaning/kuanfulong1"
OUT = f"{ROOT}/manuscript_final_support/online_resources_final"
HEAD_FILL = PatternFill("solid", fgColor="0072B2")
HEAD_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=12)

def read_tsv(path):
    with open(path) as fh:
        rows = [ln.rstrip("\n").split("\t") for ln in fh]
    return rows[0], rows[1:]

def style_header(ws, ncol):
    for c in range(1, ncol + 1):
        cell = ws.cell(1, c); cell.fill = HEAD_FILL; cell.font = HEAD_FONT
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"

def autosize(ws, maxw=60):
    for col in ws.columns:
        L = max((len(str(c.value)) for c in col if c.value is not None), default=8)
        ws.column_dimensions[col[0].column_letter].width = min(maxw, max(10, L + 2))

def data_sheet(wb, title, header, rows):
    ws = wb.active if wb.active.title == "Sheet" else wb.create_sheet()
    ws.title = title
    ws.append(header)
    for r in rows:
        ws.append(r)
    style_header(ws, len(header)); autosize(ws)
    return ws

def prov_sheet(wb, title, lines):
    ws = wb.create_sheet(title)
    ws["A1"] = lines[0]; ws["A1"].font = TITLE_FONT
    r = 3
    for label, val in lines[1:]:
        ws.cell(r, 1, label).font = Font(bold=True)
        ws.cell(r, 2, val).alignment = Alignment(wrap_text=True, vertical="top")
        r += 1
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 95
    return ws

# ----------------------------------------------------------------- OR12 BGC
src12 = f"{ROOT}/production/step25/bgc_merged_calls.tsv"
h12, r12 = read_tsv(src12)
# integer coerce for start/end so Excel treats them numerically
si, ei = h12.index("start"), h12.index("end")
for row in r12:
    for j in (si, ei):
        try: row[j] = int(row[j])
        except (ValueError, IndexError): pass
n_intact = sum(1 for row in r12 if row[h12.index("status")] == "intact")
n_gecco = sum(1 for row in r12 if row[h12.index("prediction_source")] == "GECCO")
n_as = sum(1 for row in r12 if row[h12.index("prediction_source")] == "antiSMASH")

wb = openpyxl.Workbook()
data_sheet(wb, "BGC_candidates", h12, r12)
prov_sheet(wb, "README_provenance", [
 "Online Resource 12 - Biosynthetic gene cluster (BGC) candidate screening",
 ("Source file", "production/step25/bgc_merged_calls.tsv (frozen; not modified)"),
 ("Records", f"{len(r12)} candidate BGC regions"),
 ("Prediction tools", f"GECCO ({n_gecco} regions) + antiSMASH ({n_as} regions), merged"),
 ("Columns", "contig, start, end, bgc_class, status, prediction_source"),
 ("status caveat", ("IMPORTANT: the 'status' column is NOT a validated completeness call. All "
   f"{n_intact} regions marked 'intact' originate from GECCO, which emits a hard-coded 'intact' "
   "status for every region; only the antiSMASH-derived rows carry a meaningful 'truncated' flag. "
   "'intact' here must be read as 'GECCO candidate region', not as a confirmed complete cluster. "
   "This is a documented tool artefact, retained verbatim from the source table for transparency.")),
 ("Interpretation", ("These are candidate regions from automated screening only - not experimentally "
   "validated or manually curated clusters. Class labels are the tools' own annotations.")),
 ("Old label", "Supplementary Table (candidate) -> Online Resource 12"),
])
p12 = f"{OUT}/Online_Resource_12_BGC_candidate_screening.xlsx"
wb.save(p12)
print(f"OR12: {len(r12)} rows, {n_intact} GECCO-intact flagged -> {p12}")

# ----------------------------------------------------------------- OR13 AMR
src13 = f"{ROOT}/production/step14/amrfinder_hits.tsv"
h13, r13 = read_tsv(src13)
# numeric coercion for the numeric AMRFinderPlus columns
NUMCOLS = ["Target length", "Reference sequence length", "% Coverage of reference",
           "% Identity to reference", "Alignment length"]
idx = {c: h13.index(c) for c in NUMCOLS if c in h13}
for row in r13:
    for c, j in idx.items():
        if j < len(row):
            try: row[j] = float(row[j]) if "%" in c or "length" in c.lower() else row[j]
            except ValueError: pass
# --- summary statistics computed directly from the frozen hit table ---
ci = {c: h13.index(c) for c in ("Protein id", "Element symbol", "Type", "Method") if c in h13}
n_rows = len(r13)
n_proteins = len({row[ci["Protein id"]] for row in r13})
n_symbols = len({row[ci["Element symbol"]] for row in r13})
type_tally = collections.Counter(row[ci["Type"]] for row in r13)
method_tally = collections.Counter(row[ci["Method"]] for row in r13)
n_partial = method_tally.get("PARTIALP", 0)
n_exact = method_tally.get("EXACTP", 0)
n_amr = type_tally.get("AMR", 0)
n_stress = type_tally.get("STRESS", 0)
n_virulence = type_tally.get("VIRULENCE", 0)
n_other = n_rows - n_amr - n_stress - n_virulence

wb = openpyxl.Workbook()
# Summary sheet FIRST, then the full hit-level table (kept in full, verbatim)
summ = wb.active
summ.title = "AMR_summary"
summ["A1"] = "Online Resource 13 - AMR marker catalogue: summary"; summ["A1"].font = TITLE_FONT
_srows = [
    ("Total AMR marker hits (rows)", n_rows),
    ("Unique proteins (Protein id)", n_proteins),
    ("Unique gene symbols (Element symbol)", n_symbols),
    ("Type = AMR", n_amr),
    ("Type = STRESS (stress-response)", n_stress),
    ("Type = VIRULENCE", n_virulence),
    ("Type = other", n_other),
    ("Partial protein matches (Method = PARTIALP)", n_partial),
    ("Exact protein matches (Method = EXACTP)", n_exact),
    ("Note", ("'Hits' are protein-hit rows, not distinct genes: the 100 hits map to 100 unique "
              "proteins but only 30 unique gene symbols. 28 of 100 hits are partial protein "
              "matches (PARTIALP) and 0 are exact (EXACTP). All 100 are Type=AMR; 0 stress-response, "
              "0 virulence, 0 other.")),
]
r = 3
for label, val in _srows:
    summ.cell(r, 1, label).font = Font(bold=True)
    summ.cell(r, 2, val).alignment = Alignment(wrap_text=True, vertical="top")
    r += 1
summ.column_dimensions["A"].width = 42
summ.column_dimensions["B"].width = 95

data_sheet(wb, "AMR_markers", h13, r13)
prov_sheet(wb, "README_provenance", [
 "Online Resource 13 - Antimicrobial resistance (AMR) marker catalogue",
 ("Source file", "production/step14/amrfinder_hits.tsv (frozen; not modified)"),
 ("Records", f"{len(r13)} AMR marker protein-hit rows ({n_proteins} unique proteins, {n_symbols} unique gene symbols)"),
 ("Composition", (f"{n_amr} AMR, {n_stress} stress-response, {n_virulence} virulence, {n_other} other; "
   f"{n_partial} partial protein matches (PARTIALP), {n_exact} exact (EXACTP). See the AMR_summary sheet.")),
 ("Tool", "AMRFinderPlus v4.2.7"),
 ("Database", "AMRFinderPlus DB 2026-03-24.1"),
 ("Command", ("amrfinder -p production/step11/nr_gene_set.faa -d <amrfinderplus>/data/latest "
   "-o amrfinder_hits.tsv --threads 16  (protein-only search)")),
 ("Source log", "logs/amrfinder_step14.log"),
 ("Search mode", ("Protein-only (no nucleotide/GFF, no --organism) - so no point-mutation or "
   "organism-specific screening; catalogue of acquired AMR protein hits against the NR gene set.")),
 ("Columns", "Native AMRFinderPlus output columns, retained verbatim."),
 ("Old label", "Supplementary Table (AMR) -> Online Resource 13"),
])
p13 = f"{OUT}/Online_Resource_13_AMR_marker_catalogue.xlsx"
wb.save(p13)
print(f"OR13: {len(r13)} rows ({n_proteins} proteins, {n_symbols} symbols, {n_partial} partial, {n_exact} exact) -> {p13}")
