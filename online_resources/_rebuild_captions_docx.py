#!/usr/bin/env python3
"""Regenerate online_resource_captions_for_manuscript.docx from the authoritative
.txt caption file (which _build_index.py writes). Keeps the existing paragraph
structure: one header paragraph, one paragraph per Online Resource
("Online Resource N. Title. Note"), one closing-note paragraph. No wording is
invented here - all text is taken verbatim from the .txt.
"""
import re, docx

SRC = "/ifs1/User/liyaning/kuanfulong1/manuscript_final_support/online_resources_final"
TXT = f"{SRC}/online_resource_captions_for_manuscript.txt"
DOCX = f"{SRC}/online_resource_captions_for_manuscript.docx"

with open(TXT, encoding="utf-8") as fh:
    lines = [ln.rstrip("\n") for ln in fh]

# --- header block: everything before the first "Online Resource 1." line ---
first_or = next(i for i, ln in enumerate(lines) if re.match(r"Online Resource 1\.", ln))
header = " ".join(x.strip() for x in lines[:first_or] if x.strip())

# --- per-OR caption: "Online Resource N. Title." line + following indented note line(s) ---
captions = {}
i = first_or
cur = None
note_buf = []
def flush():
    global cur, note_buf
    if cur is not None:
        title_line = cur.strip()
        note = " ".join(note_buf).strip()
        captions[cur_n] = (title_line + " " + note).strip()
    note_buf = []

cur_n = None
for ln in lines[first_or:]:
    m = re.match(r"Online Resource (\d+)\.", ln)
    if m:
        flush()
        cur = ln
        cur_n = int(m.group(1))
    elif ln.startswith("    ") and cur is not None:
        note_buf.append(ln.strip())
    elif ln.strip() == "":
        continue
    else:
        # footer / closing note starts here
        flush()
        cur = None
        break
flush()

# --- closing note: the trailing separator + note block ---
closing_idx = None
for i, ln in enumerate(lines):
    if ln.strip().startswith("Note:"):
        closing_idx = i
        break
closing = ""
if closing_idx is not None:
    closing = " ".join(x.strip() for x in lines[closing_idx - 1:] if x.strip())

# --- build the docx ---
d = docx.Document()
d.add_paragraph(header)
for n in range(1, 14):
    if n in captions:
        d.add_paragraph(captions[n])
if closing:
    d.add_paragraph(closing)
d.save(DOCX)
print(f"wrote {DOCX}")
print(f"paragraphs: {len(d.paragraphs)}  (1 header + {len(captions)} ORs + closing)")
for n in (2, 11, 13):
    print(f"  OR{n}: {captions[n][:100]}...")
