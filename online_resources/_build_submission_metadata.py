#!/usr/bin/env python3
"""Build Biologia submission package for Online Resources 1-13 with standardized metadata.

Does NOT modify any biological data: only adds a Metadata sheet (xlsx), embeds document
metadata (pdf/svg/png Info/text chunks), and prepends a small metadata block (txt/docx).
Originals in this folder are left untouched; all outputs go to a new submission folder.
"""
import os, shutil, glob, datetime
import openpyxl
from openpyxl.styles import Font
from pypdf import PdfReader, PdfWriter
from PIL import Image, PngImagePlugin
import docx

SRC = "/ifs1/User/liyaning/kuanfulong1/manuscript_final_support/online_resources_final"
DST = "/ifs1/User/liyaning/kuanfulong1/manuscript_final_support/biologia_submission_online_resources"

TITLE   = "Shotgun Metagenomic Characterization of the Gut-Content Microbiota of Kronopolites svenhedini"
JOURNAL = "Biologia"
AUTHORS = ["Yaning Li", "Jiajia Wang", "Yan Dong"]
AFFIL   = ("School of Modern Agriculture and Food Engineering, "
           "Chuzhou University, Chuzhou, Anhui, China")
CORRESP = ["Yan Dong (dongyan_bio@126.com)", "Jiajia Wang (wjchuzhou@163.com)"]

AUTHORS_STR = "; ".join(AUTHORS)
CORRESP_STR = "; ".join(CORRESP)

# Ordered metadata key/value pairs used everywhere.
META_PAIRS = [
    ("Manuscript title", TITLE),
    ("Journal", JOURNAL),
    ("Authors", AUTHORS_STR),
    ("Affiliation", AFFIL),
    ("Corresponding authors", CORRESP_STR),
]

# ---- files to include (the 13 numbered Online Resources + support files) ----
XLSX = sorted(glob.glob(os.path.join(SRC, "Online_Resource_*.xlsx")))
PDF  = sorted(glob.glob(os.path.join(SRC, "Online_Resource_*.pdf")))
SVG  = sorted(glob.glob(os.path.join(SRC, "Online_Resource_*.svg")))
PNG  = sorted(glob.glob(os.path.join(SRC, "Online_Resource_*.png")))
SUPPORT = [
    "online_resource_captions_for_manuscript.txt",
    "online_resource_captions_for_manuscript.docx",
    "online_resource_index.md",
    "online_resource_index.tsv",
    "online_resource_index.xlsx",
    "old_to_new_online_resource_mapping.tsv",
]

import re
# Redact ONLY user-personal filesystem paths (username / home / conda env / project dir).
# Shared database and software paths are kept as reproducibility provenance.
# Command flags and values are left intact. Order: most specific first.
PERSONAL_SUBS = [
    (re.compile(r'/ifs1/User/liyaning/\.conda/envs/[A-Za-z0-9_.\-]+'), '<ENV_PATH>'),
    (re.compile(r'/ifs1/User/liyaning/\.conda'), '<ENV_PATH>'),
    (re.compile(r'/ifs1/User/liyaning/kuanfulong1'), '<PROJECT_DIR>'),
    (re.compile(r'/ifs1/User/liyaning'), '<USER_HOME>'),
]

def redact_personal(text):
    if not isinstance(text, str):
        return text, False
    new = text
    for rx, repl in PERSONAL_SUBS:
        new = rx.sub(repl, new)
    return new, (new != text)

os.makedirs(DST, exist_ok=True)
changes = []

def out(name):
    return os.path.join(DST, os.path.basename(name))

# ---------------- XLSX: add Metadata as first worksheet ----------------
def do_xlsx(path):
    dst = out(path)
    shutil.copy2(path, dst)
    wb = openpyxl.load_workbook(dst)
    if "Metadata" in wb.sheetnames:
        changes.append((dst, "Metadata sheet already present; left unchanged"))
        wb.close(); return
    ws = wb.create_sheet("Metadata", 0)  # index 0 => first sheet
    bold = Font(bold=True)
    ws["A1"] = "Online Resource metadata (Biologia submission)"
    ws["A1"].font = bold
    r = 3
    for k, v in META_PAIRS:
        ws.cell(r, 1, k).font = bold
        ws.cell(r, 2, v)
        r += 1
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 100
    # Redact user-personal paths from DATA sheets only (never the Metadata sheet).
    redacted = 0
    for sheet in wb.worksheets:
        if sheet.title == "Metadata":
            continue
        for row in sheet.iter_rows():
            for cell in row:
                new, chg = redact_personal(cell.value)
                if chg:
                    cell.value = new
                    redacted += 1
    wb.save(dst)
    note = "added first worksheet 'Metadata' (5 fields); data sheets untouched"
    if redacted:
        note = (f"added first worksheet 'Metadata' (5 fields); redacted {redacted} "
                f"user-personal path(s) to <USER_HOME>/<PROJECT_DIR>/<ENV_PATH>; "
                f"DB/software paths & command params kept")
    changes.append((dst, note))

# ---------------- PDF: embed Info-dictionary metadata ----------------
def do_pdf(path):
    dst = out(path)
    reader = PdfReader(path)
    writer = PdfWriter()
    for pg in reader.pages:
        writer.add_page(pg)
    existing = dict(reader.metadata or {})
    existing.update({
        "/Title": f"{os.path.basename(path)} - {TITLE}",
        "/Author": AUTHORS_STR,
        "/Subject": f"Online Resource for the manuscript in {JOURNAL}. "
                    f"Affiliation: {AFFIL}. Corresponding authors: {CORRESP_STR}.",
        "/Keywords": (f"{JOURNAL}; Kronopolites svenhedini; gut metagenome; "
                      f"Online Resource; {AUTHORS_STR}"),
    })
    writer.add_metadata(existing)
    with open(dst, "wb") as fh:
        writer.write(fh)
    changes.append((dst, "embedded PDF Info metadata (Title/Author/Subject/Keywords); artwork unchanged"))

# ---------------- SVG: extend existing <metadata> dc block ----------------
def do_svg(path):
    dst = out(path)
    with open(path, encoding="utf-8") as fh:
        txt = fh.read()
    import xml.sax.saxutils as su
    block = (
        "  <metadata id=\"biologia-submission-metadata\">\n"
        "   <manuscript-title>" + su.escape(TITLE) + "</manuscript-title>\n"
        "   <journal>" + su.escape(JOURNAL) + "</journal>\n"
        "   <authors>" + su.escape(AUTHORS_STR) + "</authors>\n"
        "   <affiliation>" + su.escape(AFFIL) + "</affiliation>\n"
        "   <corresponding-authors>" + su.escape(CORRESP_STR) + "</corresponding-authors>\n"
        "  </metadata>\n"
    )
    if "biologia-submission-metadata" in txt:
        with open(dst, "w", encoding="utf-8") as fh:
            fh.write(txt)
        changes.append((dst, "SVG submission metadata already present; copied unchanged"))
        return
    # insert right after the opening <svg ...> tag
    idx = txt.find(">", txt.find("<svg"))
    new = txt[:idx+1] + "\n" + block + txt[idx+1:]
    with open(dst, "w", encoding="utf-8") as fh:
        fh.write(new)
    changes.append((dst, "inserted <metadata> submission block after <svg> tag; graphics unchanged"))

# ---------------- PNG: add tEXt chunks (preserve dpi) ----------------
def do_png(path):
    dst = out(path)
    im = Image.open(path)
    dpi = im.info.get("dpi", (600, 600))
    meta = PngImagePlugin.PngInfo()
    # keep prior software tag if any
    if "Software" in im.info:
        meta.add_text("Software", str(im.info["Software"]))
    meta.add_text("Title", f"{os.path.basename(path)} - {TITLE}")
    meta.add_text("Author", AUTHORS_STR)
    meta.add_text("ManuscriptTitle", TITLE)
    meta.add_text("Journal", JOURNAL)
    meta.add_text("Affiliation", AFFIL)
    meta.add_text("CorrespondingAuthors", CORRESP_STR)
    im.save(dst, pnginfo=meta, dpi=dpi)
    changes.append((dst, "added PNG text chunks (manuscript metadata); pixels & 600 dpi preserved"))

# ---------------- TXT: prepend metadata block ----------------
def do_txt(path):
    dst = out(path)
    with open(path, encoding="utf-8") as fh:
        body = fh.read()
    if "BIOLOGIA SUBMISSION METADATA" in body:
        shutil.copy2(path, dst)
        changes.append((dst, "metadata block already present; copied unchanged"))
        return
    lines = ["==================== BIOLOGIA SUBMISSION METADATA ===================="]
    for k, v in META_PAIRS:
        lines.append(f"{k}: {v}")
    lines.append("======================================================================")
    lines.append("")
    header = "\n".join(lines) + "\n"
    with open(dst, "w", encoding="utf-8") as fh:
        fh.write(header + body)
    changes.append((dst, "prepended metadata header block; caption content unchanged"))

# ---------------- DOCX: set core props + prepend metadata paragraphs ----------------
def do_docx(path):
    dst = out(path)
    shutil.copy2(path, dst)
    d = docx.Document(dst)
    cp = d.core_properties
    cp.title = TITLE
    cp.author = AUTHORS_STR
    cp.subject = f"Online Resource captions - {JOURNAL}"
    cp.keywords = f"{JOURNAL}; {AUTHORS_STR}; {CORRESP_STR}"
    cp.comments = f"Affiliation: {AFFIL}"
    # Prepend metadata paragraphs at the very top, if not already there
    already = any("BIOLOGIA SUBMISSION METADATA" in p.text for p in d.paragraphs[:8])
    if not already:
        anchor = d.paragraphs[0]  # first real content paragraph
        def ins(text, bold=False):
            # insert_paragraph_before puts each new paragraph directly above the
            # anchor, so calling in forward order yields correct final order.
            p = anchor.insert_paragraph_before("")
            run = p.add_run(text)
            run.bold = bold
            return p
        ins("BIOLOGIA SUBMISSION METADATA", bold=True)
        for k, v in META_PAIRS:
            ins(f"{k}: {v}")
        ins("")
    d.save(dst)
    changes.append((dst, "set docx core properties + prepended metadata block; captions unchanged"))

# ---------------- support files that only need copying ----------------
def do_copy(name):
    p = os.path.join(SRC, name)
    dst = out(p)
    shutil.copy2(p, dst)
    changes.append((dst, "copied (cross-reference/index; S-numbers retained intentionally)"))

# ============ run ============
for f in XLSX: do_xlsx(f)
for f in PDF:  do_pdf(f)
for f in SVG:  do_svg(f)
for f in PNG:  do_png(f)

do_txt(os.path.join(SRC, "online_resource_captions_for_manuscript.txt"))
do_docx(os.path.join(SRC, "online_resource_captions_for_manuscript.docx"))
for n in ["online_resource_index.md", "online_resource_index.tsv",
          "old_to_new_online_resource_mapping.tsv"]:
    do_copy(n)
# index.xlsx: add Metadata sheet too
do_xlsx(os.path.join(SRC, "online_resource_index.xlsx"))

print(f"OUTPUT DIR: {DST}")
print(f"total outputs written: {len(changes)}")
for p, c in changes:
    print(f"  {os.path.basename(p):58s} {c}")
