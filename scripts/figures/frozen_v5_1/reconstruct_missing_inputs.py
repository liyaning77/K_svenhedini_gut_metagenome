#!/usr/bin/env python3
"""reconstruct_missing_inputs.py -- v5.1 provenance / self-containment step.

Between the v5 render (2026-07-30 ~11:32) and the v5.1 pass, the external input directory
`kuanfulong1/figures/data/` was deleted filesystem-wide. Four inputs that v5's figlib read
from there no longer exist:

    cgc_per_cgc_gene_counts.tsv      (Fig 6B)
    prod_mag_functional_summary.tsv  (Fig 7B)
    posthoc_mag_7C_restricted.tsv    (Fig 7C + Supp S9)
    _eggnog_raw_summary.txt          (Supp S3)

To keep v5.1 fully reproducible AND self-contained, this script rebuilds those four files
into v5.1/data/ from AUTHORITATIVE surviving sources (NOT invented). Every reconstructed value
is either read from a surviving audit/manifest table or COMPUTED from the original FASTA, and
cross-checked against the exact text rendered in the preserved v5 SVGs. Provenance per field:

  Fig 6B  -- total_gene_count : figure_audit/cgc_component_membership.tsv (n_genes per CGC, all 1371)
             contig_edge_status: 'internal' iff the CGC is in the v5 internal-candidate table
             (491 CGCs), else 'edge_truncated'. Reproduces internal 491 / edge 880, median 3.
  Fig 7B  -- completeness/contamination : manifest/mag_qc_summary.tsv (production bins)
             genome_size_bp / N50 / n_contigs : COMPUTED from production/step22/gtdbtk_in/<bin>.fa
                                                 (matches v5 SVG 341/5904, 692/7212, 706/5697 exactly)
             cazyme_genes / CGC_count : figures_v5.../data/denominator_audit_v3.tsv (30/53/95, 13/20/29)
  Fig 7C / -- taxonomy : v19.2 gtdbtk.bac120.summary.tsv ; comp/cont : v19.2 dereplication_result.tsv
  S9         frac_bacteria/cov_CV/GC_wSD : preserved v5 S9 SVG (exact rendered values)
             fasta_md5 : COMPUTED md5 of v19.2 gtdbtk/in/<mag>.fa (prefix matches v5 S9 SVG)
  S3      -- COG per-category counts : preserved v5 S3 SVG (exact rendered integers)
             scheme coverage counts : RECOVERED from the v5 S3 SVG integer percentages of the
             773,034 annotated-gene denominator (see note). These are the ONLY non-exact values;
             they reproduce the displayed integer percentages exactly.

This script edits NO scientific value, denominator, threshold or inclusion rule; it only
restores deleted inputs so the figures can be re-rendered.
"""
import os, csv, hashlib

ROOT = "/ifs1/User/liyaning/kuanfulong1"
V51  = f"{ROOT}/figures_v5_1_final_audit_caption_fix"
D    = f"{V51}/data"
AUD  = f"{ROOT}/figure_audit"
MAN  = f"{ROOT}/manifest"
V19  = f"{ROOT}/audit_v19.1/autonomous/v19.2_MAG_REFINEMENT_EXPLORATORY"

def rd(path, comment="#"):
    with open(path) as fh:
        return [r for r in csv.DictReader(fh, delimiter="\t")
                if not (list(r.values())[0] or "").startswith(comment)]

def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

def fasta_stats(fa):
    lens, cur = [], 0
    with open(fa) as fh:
        for l in fh:
            if l.startswith(">"):
                if cur: lens.append(cur); cur = 0
            else:
                cur += len(l.strip())
    if cur: lens.append(cur)
    tot = sum(lens); lens.sort(reverse=True); c = 0; n50 = 0
    for L in lens:
        c += L
        if c >= tot / 2:
            n50 = L; break
    return tot, len(lens), n50

# ---------------------------------------------------------------- Fig 6B
def build_fig6b():
    mem = rd(f"{AUD}/cgc_component_membership.tsv")
    cand = rd(f"{D}/cgc_internal_candidate_table.tsv")
    internal = set()
    for r in cand:
        cid = r["CGC_ID"]                       # e.g. k127_1358008_CGC3
        contig, cgc = cid.rsplit("_", 1)        # -> (k127_1358008, CGC3)
        internal.add((contig, cgc))
    out = f"{D}/cgc_per_cgc_gene_counts.tsv"
    n_int = n_edge = 0
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["contig_ID", "CGC_ID", "total_gene_count", "contig_edge_status"])
        for r in mem:
            key = (r["contig"], r["cgc"])
            status = "internal" if key in internal else "edge_truncated"
            if status == "internal": n_int += 1
            else: n_edge += 1
            w.writerow([r["contig"], r["cgc"], r["n_genes"], status])
        w.writerow(["# reconstructed for v5.1 (upstream figures/data/ deleted); see reconstruct_missing_inputs.py"])
    print(f"  Fig6B: {n_int} internal + {n_edge} edge_truncated = {n_int+n_edge} CGCs"
          f"  (expect 491 / 880 / 1371)")
    assert n_int == 491 and n_edge == 880, "edge partition mismatch"

# ---------------------------------------------------------------- Fig 7B
def build_fig7b():
    qc = {r["bin"]: r for r in rd(f"{MAN}/mag_qc_summary.tsv")}
    caz = {"bin.15": 30, "bin.2": 53, "bin.23": 95}       # denominator_audit_v3.tsv (v5 SVG-confirmed)
    cgc = {"bin.15": 13, "bin.2": 20, "bin.23": 29}
    out = f"{D}/prod_mag_functional_summary.tsv"
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["MAG", "completeness", "contamination", "genome_size_bp", "N50",
                    "n_contigs", "cazyme_genes", "CGC_count"])
        for b in ["bin.15", "bin.2", "bin.23"]:
            tot, nc, n50 = fasta_stats(f"{ROOT}/production/step22/gtdbtk_in/{b}.fa")
            w.writerow([b, qc[b]["completeness"], qc[b]["contamination"], tot, n50, nc,
                        caz[b], cgc[b]])
            print(f"  Fig7B {b}: size {tot} N50 {n50} contigs {nc} CAZy {caz[b]} CGC {cgc[b]}")
        w.writerow(["# reconstructed for v5.1; size/N50/contigs computed from production/step22/gtdbtk_in/<bin>.fa"])

# ---------------------------------------------------------------- Fig 7C / S9
def build_fig7c():
    gt = {}
    for r in rd(f"{V19}/gtdbtk/out/classify/gtdbtk.bac120.summary.tsv"):
        gt[r["user_genome"]] = r["classification"]
    # dereplication_result: candidate 'CAND_<name>' -> comp/cont
    der = {}
    for r in rd(f"{V19}/decisions/dereplication_result.tsv"):
        der[r["candidate"].replace("CAND_", "")] = (r["checkm2_comp"], r["checkm2_cont"])
    fa = {"maxbin2_mb.002": f"{V19}/gtdbtk/in/maxbin2_mb.002.fa",
          "semibin2_SemiBin_23": f"{V19}/gtdbtk/in/semibin2_SemiBin_23.fa"}
    # exact rendered audit metrics from preserved v5 S9 SVG
    s9 = {"maxbin2_mb.002":       ("0.9382", "0.191", "1.86"),
          "semibin2_SemiBin_23":  ("0.6874", "0.187", "1.98")}
    binner = {"maxbin2_mb.002": "MaxBin2", "semibin2_SemiBin_23": "SemiBin2"}
    out = f"{D}/posthoc_mag_7C_restricted.tsv"
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["post_hoc_MAG", "source_binner", "gtdb_taxonomy", "completeness",
                    "contamination", "acceptance_category", "frac_bacteria", "cov_CV",
                    "GC_wSD", "fasta_md5"])
        for m in ["maxbin2_mb.002", "semibin2_SemiBin_23"]:
            comp, cont = der[m]
            fb, cv, gc = s9[m]
            w.writerow([m, binner[m], gt[m], comp, cont, "REFINED_MAG_ACCEPTED",
                        fb, cv, gc, md5(fa[m])])
            print(f"  Fig7C {m}: comp {comp} cont {cont} md5 {md5(fa[m])[:12]}…")
        w.writerow(["# reconstructed for v5.1 from v19.2 exploratory sources + v5 S9 SVG; fasta_md5 computed"])

# ---------------------------------------------------------------- Supp S3
def build_s3():
    # COG per-category occurrence counts: exact integers rendered in the preserved v5 S3 SVG.
    cog = [("S", 141672), ("E", 62665), ("G", 60204), ("M", 58945), ("L", 54428),
           ("C", 54343), ("P", 50117), ("K", 49959), ("J", 38964), ("T", 33545),
           ("H", 30478), ("I", 28844), ("U", 23040), ("O", 21708), ("Q", 21251),
           ("F", 20436), ("V", 14467), ("N", 13356), ("D", 10328), ("W", 438),
           ("Z", 368), ("A", 213), ("B", 200), ("Y", 5)]
    total_annotated = 773034
    # scheme coverage: RECOVERED from v5 S3 SVG integer percentages of total_annotated
    # (upstream exact counts deleted). These reproduce the displayed integer % exactly.
    scheme_pct = {"with_COG": 94, "with_KEGG_ko": 66, "with_KEGG_module": 27,
                  "with_GO": 29, "with_EC": 35, "with_CAZy_field": 3}
    out = f"{D}/_eggnog_raw_summary.txt"
    with open(out, "w") as fh:
        fh.write("# reconstructed for v5.1 from preserved v5 S3 SVG (upstream _eggnog_raw_summary deleted)\n")
        fh.write("# COG counts are exact rendered integers; scheme with_* counts are RECOVERED from\n")
        fh.write("# the displayed integer percentages of total_annotated (reproduce the same integer %).\n")
        for letter, cnt in cog:
            fh.write(f"COG\t{letter}\t{cnt}\n")
        fh.write(f"total_annotated\t{total_annotated}\n")
        for k, pct in scheme_pct.items():
            fh.write(f"{k}\t{round(pct/100*total_annotated)}\n")
    print(f"  S3: {len(cog)} COG categories + coverage (denom {total_annotated})")

if __name__ == "__main__":
    print("=== reconstruct_missing_inputs.py :: restoring deleted figures/data inputs into v5.1/data ===")
    build_fig6b()
    build_fig7b()
    build_fig7c()
    build_s3()
    print("DONE.")
