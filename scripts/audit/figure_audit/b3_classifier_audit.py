#!/usr/bin/env python3
"""B3 — Kraken2/Bracken/Kaiju denominator audit + clean per-tool phylum/genus plotting tables.
Units verified from actual commands/logs (NOT tool names):
  Kraken2 (step19): unit = READ PAIR (--paired => a pair counts as one sequence). % over ALL sequences (incl unclassified).
  Bracken (step19): genus, threshold 10; fraction denominator = sum(new_est_reads) [classified reads redistributed to genus; excludes unclassified].
  Kaiju  (step20): unit = ORF (nucleotide ORFs of the >=100nt set), then aggregated per contig. Coverage-weightable.
"""
import csv, collections
M = "/ifs1/User/liyaning/kuanfulong1/manifest"
P = "/ifs1/User/liyaning/kuanfulong1/production"
OUTD = "/ifs1/User/liyaning/kuanfulong1/figure_audit"

# ---------- denominator audit ----------
audit_cols = ["tool","version","database","input_file","analytical_unit","total_input",
              "classified","unclassified","final_table_denominator","paired_handling",
              "pct_basis","plot_rank"]
audit = [
 {"tool":"Kraken2","version":"2.1.3","database":"/ifs1/Database/k2_standard_20240904",
  "input_file":"post-host-depletion paired reads (R1+R2)","analytical_unit":"read_pair",
  "total_input":"60518373","classified":"22602302","unclassified":"37916071",
  "final_table_denominator":"60518373 (all pairs, incl. unclassified)",
  "paired_handling":"--paired: a read pair counts as ONE sequence",
  "pct_basis":"all_sequences (37.35% classified / 62.65% unclassified)",
  "plot_rank":"phylum & genus (from full report tree)"},
 {"tool":"Bracken","version":"2.x (est_abundance.py, k2 db150mers)","database":"/ifs1/Database/k2_standard_20240904/database150mers.kmer_distrib",
  "input_file":"kraken2_read_report.tsv (genus level, -l G -t 10)","analytical_unit":"read_pair (inherited from Kraken2)",
  "total_input":"60518373","classified":"22581134 (sum new_est_reads at genus)","unclassified":"n/a (unclassified not carried to genus)",
  "final_table_denominator":"22581134 (sum of new_est_reads; fraction_total_reads sums to ~1.0)",
  "paired_handling":"inherits Kraken2 pair counting",
  "pct_basis":"genus-classified reads only (unclassified & sub-threshold excluded)",
  "plot_rank":"genus"},
 {"tool":"Kaiju","version":"kaiju (GPLv3)","database":"ref/kaiju_db/kaiju_db_progenomes.fmi (proGenomes v3, NCBI nomenclature)",
  "input_file":"orfs_nucl_filtered.fna (>=100nt ORFs)","analytical_unit":"ORF (protein-coding gene); aggregated to contig",
  "total_input":"1009133 ORFs / 624113 contigs","classified":"660978 ORFs (65.50%)","unclassified":"348155 ORFs (34.50%)",
  "final_table_denominator":"ORF-level: 1009133 (or 660978 classified); contig-level: 624113",
  "paired_handling":"n/a (single ORF sequences)",
  "pct_basis":"ORF classification rate (count) and coverage-weighted rate per contig",
  "plot_rank":"phylum & genus (LCA lineage per contig)"},
]
with open(f"{OUTD}/classifier_denominator_audit.tsv","w") as fh:
    fh.write("\t".join(audit_cols)+"\n")
    for a in audit:
        fh.write("\t".join(a[c] for c in audit_cols)+"\n")

# ---------- Kraken2 phylum & genus (from report) ----------
TOTAL_K = 60518373
CLASS_K = 22602302
def kraken_rank(rankcode, outname):
    rows=[]
    with open(f"{M}/kraken2_read_report.tsv") as fh:
        for line in fh:
            f=line.rstrip("\n").split("\t")
            if len(f)<6: continue
            pct, clade, taxon, rank, taxid, name = f[0],f[1],f[2],f[3],f[4],f[5]
            if rank==rankcode:
                nm=name.strip()
                rows.append((nm, int(clade)))
    rows.sort(key=lambda x:-x[1])
    with open(f"{OUTD}/{outname}","w") as fh:
        fh.write("taxon\tclade_read_pairs\tpct_of_total_incl_unclassified\tpct_of_classified\n")
        for nm,c in rows:
            fh.write(f"{nm}\t{c}\t{round(100*c/TOTAL_K,4)}\t{round(100*c/CLASS_K,4)}\n")
    return len(rows)
nk_p=kraken_rank("P","kraken2_phylum_plot.tsv")
nk_g=kraken_rank("G","kraken2_genus_plot.tsv")

# ---------- Bracken genus (clean) ----------
brows=[]
with open(f"{M}/bracken_genus.tsv") as fh:
    r=csv.DictReader(fh,delimiter="\t")
    for row in r:
        brows.append((row["name"], int(row["new_est_reads"]), float(row["fraction_total_reads"])))
brows.sort(key=lambda x:-x[1])
with open(f"{OUTD}/bracken_genus_plot.tsv","w") as fh:
    fh.write("genus\tnew_est_reads\tfraction_of_genus_classified\n")
    for nm,rr,fr in brows:
        fh.write(f"{nm}\t{rr}\t{fr}\n")

# ---------- Kaiju phylum & genus (aggregate contig table) ----------
def kaiju_rank(colidx, outname):
    agg=collections.defaultdict(lambda:[0,0])  # taxon -> [n_contigs, n_classified_orfs]
    with open(f"{M}/kaiju_contig_taxonomy.tsv") as fh:
        r=csv.reader(fh,delimiter="\t"); header=next(r)
        for row in r:
            tax=row[colidx]; ncl=int(row[9])
            agg[tax][0]+=1; agg[tax][1]+=ncl
    items=sorted(agg.items(), key=lambda x:-x[1][1])
    tot_contig=sum(v[0] for v in agg.values()); tot_orf=sum(v[1] for v in agg.values())
    with open(f"{OUTD}/{outname}","w") as fh:
        fh.write("taxon\tn_contigs\tn_classified_orfs\tpct_contigs\tpct_classified_orfs\n")
        for tax,(nc,no) in items:
            fh.write(f"{tax}\t{nc}\t{no}\t{round(100*nc/tot_contig,4)}\t{round(100*no/tot_orf,4) if tot_orf else 0}\n")
    return len(items)
nj_p=kaiju_rank(2,"kaiju_phylum_plot.tsv")   # col3 phylum (0-idx 2)
nj_g=kaiju_rank(6,"kaiju_genus_plot.tsv")    # col7 genus (0-idx 6)

print(f"kraken2 phyla={nk_p} genera={nk_g}; bracken genera={len(brows)}; kaiju phyla={nj_p} genera={nj_g}")
print("wrote: classifier_denominator_audit.tsv, kraken2_phylum_plot.tsv, kraken2_genus_plot.tsv, bracken_genus_plot.tsv, kaiju_phylum_plot.tsv, kaiju_genus_plot.tsv")
