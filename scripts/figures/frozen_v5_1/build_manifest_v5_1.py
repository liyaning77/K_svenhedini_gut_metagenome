#!/usr/bin/env python3
"""build_manifest_v5_1.py -- source/output/checksum manifest for the v5.1 final audit/caption pass.

Records md5 of every output's pdf/svg/png plus a review status, and verifies the input data
tables are byte-identical to v5 -- proving this audit/caption pass changed NO source data,
denominator, threshold or inclusion rule. (The only figure change is a rendered residual
display row added to Figure 5 in figlib; no data file was edited.)
"""
import os, hashlib, csv

ROOT = "/ifs1/User/liyaning/kuanfulong1"
V51  = f"{ROOT}/figures_v5_1_final_audit_caption_fix"
V5   = f"{ROOT}/figures_v5_final_visual_polish"
OUT  = f"{V51}/SOURCE_OUTPUT_MANIFEST_V5_1.tsv"

def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

PROV = "PROVISIONAL_MAPPING_REVIEW"
status = {
    "Fig4C_provisional_substrate": PROV,
    "Fig6C_repCGC_k127_1358008_CGC3": PROV,
    "Fig6D_repCGC_k127_997404_CGC1": PROV,
    "Fig6E_repCGC_k127_622125_CGC1": PROV,
    "Figure4_cazyme": PROV + " (panel C only)",
    "Figure6_cgc": PROV + " (panels C-E substrate labels only)",
    "Fig3A_carbon_glycan": "FINAL_CANDIDATE_WITH_CAUTION",
    "Fig3B_biosynthesis": "FINAL_CANDIDATE_WITH_CAUTION",
    "Fig3C_aromatic_stress": "FINAL_CANDIDATE_WITH_CAUTION",
    "Figure3_ecological_function": "FINAL_CANDIDATE_WITH_CAUTION",
}
def stem_status(stem, kind):
    if kind == "supplementary":
        return "SUPPLEMENTARY"
    return status.get(stem, "FINAL_CANDIDATE")

rows = []
for kind in ("panels", "composites", "supplementary"):
    d = f"{V51}/out/{kind}"
    stems = sorted({os.path.splitext(f)[0] for f in os.listdir(d)})
    for stem in stems:
        rec = {"stem": stem, "kind": kind, "status": stem_status(stem, kind)}
        for ext in ("pdf", "svg", "png"):
            p = f"{d}/{stem}.{ext}"
            rec[f"{ext}_md5"] = md5(p) if os.path.exists(p) else "NA"
        rec["rel_path"] = f"figures_v5_1_final_audit_caption_fix/out/{kind}/{stem}"
        rows.append(rec)

# The 4 inputs whose upstream (figures/data/) was deleted and rebuilt into v5.1/data by
# reconstruct_missing_inputs.py from authoritative surviving sources (NOT in v5's data/).
RECONSTRUCTED = {"cgc_per_cgc_gene_counts.tsv", "prod_mag_functional_summary.tsv",
                 "posthoc_mag_7C_restricted.tsv", "_eggnog_raw_summary.txt"}

# data integrity: the ORIGINAL 17 v5 tables must be byte-identical (no source table edited);
# the 4 reconstructed inputs are labelled separately and do NOT count as a difference.
data_rows = []
for f in sorted(os.listdir(f"{V51}/data")):
    p51 = f"{V51}/data/{f}"; p5 = f"{V5}/data/{f}"
    m51 = md5(p51); m5 = md5(p5) if os.path.exists(p5) else "MISSING_IN_V5"
    if f in RECONSTRUCTED:
        verdict = "RECONSTRUCTED_UPSTREAM_DELETED"
    elif m51 == m5:
        verdict = "IDENTICAL"
    else:
        verdict = "*** DIFFERS ***"
    data_rows.append((f, m51, m5, verdict))

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["# v5.1 final audit/caption manifest -- audit/caption only; the sole figure change is a"])
    w.writerow(["# rendered residual display row in Figure 5 (no source data / denominator / threshold / rule changed)"])
    w.writerow(["# SECTION 1: rendered outputs (pdf+svg = clean final-candidate vector; png = 300 dpi review copy w/ label)"])
    w.writerow(["kind", "output_stem", "status", "pdf_md5", "svg_md5", "png_md5", "rel_path"])
    for r in rows:
        w.writerow([r["kind"], r["stem"], r["status"], r["pdf_md5"], r["svg_md5"], r["png_md5"], r["rel_path"]])
    w.writerow([])
    w.writerow(["# SECTION 2: input data-table integrity (v5.1 copy vs v5 source) -- proves source data unchanged"])
    w.writerow(["# verdict RECONSTRUCTED_UPSTREAM_DELETED = input rebuilt from authoritative sources after"])
    w.writerow(["#   figures/data/ was deleted (see scripts/reconstruct_missing_inputs.py); not a source edit"])
    w.writerow(["data_file", "v5_1_md5", "v5_md5", "verdict"])
    for f, m51, m5, verdict in data_rows:
        w.writerow([f, m51, m5, verdict])

n_out = len(rows)
n_orig = sum(1 for _, _, _, v in data_rows if v in ("IDENTICAL", "*** DIFFERS ***"))
n_diff = sum(1 for _, _, _, v in data_rows if v == "*** DIFFERS ***")
n_recon = sum(1 for _, _, _, v in data_rows if v == "RECONSTRUCTED_UPSTREAM_DELETED")
print(f"wrote {OUT}")
print(f"  outputs: {n_out} figures x 3 formats = {n_out*3} files")
print(f"  data files: {len(data_rows)}  ({n_orig} original vs v5, {n_recon} reconstructed)")
print(f"  original tables differing-from-v5: {n_diff}")
print("  DATA INTEGRITY:", "ALL ORIGINAL TABLES IDENTICAL (no source data changed)" if n_diff == 0
      else "!! ORIGINAL TABLE DIFFERENCES FOUND")
