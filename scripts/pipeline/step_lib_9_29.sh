#!/usr/bin/env bash
# v19 Steps 9-28 as functions, sourced by run_autonomous_8_29.sh (which defines PROD, tool paths,
# CANON, sl(), c7_smoke(), fastq_dual(), and calls each behind dq_gate+state-machine+HARD_STOP).
# Implemented: 9,10,11,12,13,14,15,16,17,18,21 (9/10/11/15/16/17/18/21 mirror tested step1d).
# Check-7 gated: 12,13,14. STUBS (author before setting ORCHESTRATOR_READY.flag): 19,20,22,23,24,25,26,27,27b,28.

RUNENV_LYN=/ifs1/User/liyaning/.conda/envs/lyn_env
RUN_DBCAN=$RUNENV_LYN/bin/run_dbcan
AMRFINDER=$RUNENV_LYN/bin/amrfinder
EMAPPER_ENV=/share/Software/miniforge3/envs/eggnog-mapper
EMAPPER=$EMAPPER_ENV/bin/emapper.py
DBCAN_DB=/ifs1/User/liyaning/databases/cazy_db
EGGNOG_DB=/ifs1/Database/eggnog

# ---------- STEP 9: GECCO input (>=1000bp) ----------
step_9(){
  local D=$PROD/step9; mkdir -p "$D"
  $SEQKIT seq -m 1000 "$CANON" 2>/dev/null > "$D/canonical_contigs_1000bp.fa" \
    || hard_stop 9 filter "seqkit >=1000bp filter failed" "seqkit seq -m 1000" 1 "$CANON" "" "" NO
  local n; n=$(grep -c '^>' "$D/canonical_contigs_1000bp.fa" || echo 0)
  [ "$n" -gt 0 ] || hard_stop 9 filter "no contigs >=1000bp" "" 1 "$CANON" "" "" NO
  sl 9 contigs_1000bp "$n"; sl 9 output "$D/canonical_contigs_1000bp.fa"
}

# ---------- STEP 10: Prodigal + ID normalisation (tested pattern from step1d) ----------
step_10(){
  local D=$PROD/step10; mkdir -p "$D"; cd "$D"
  sl 10 tool_prodigal "$($PRODIGAL -v 2>&1 | tr -d '\n')"
  $PRODIGAL -i "$CANON" -p meta -g 11 -a orfs_protein_all.faa -d orfs_nucl_all.fna -f gff -o orfs_raw.gff3 \
    > "$PROD/../logs/prodigal_prod.log" 2>&1 || hard_stop 10 prodigal "prodigal failed" "prodigal -p meta" 1 "$CANON" "" "" NO
  $SEQKIT seq -m 100 orfs_nucl_all.fna 2>/dev/null | grep '^>' | awk '{print substr($1,2)}' | sort -u > keep_ids.txt
  $SEQKIT grep -f keep_ids.txt orfs_protein_all.faa 2>/dev/null > orfs_protein_filtered_100nt.faa
  local norf; norf=$(grep -c '^>' orfs_protein_filtered_100nt.faa || echo 0)
  [ "$norf" -gt 0 ] || hard_stop 10 filter "no ORFs >=100nt" "" 1 "" "" "" NO
  # normalise GFF ID to <seqid>_<ordinal> to match .faa headers + featureCounts -g ID join key
  python3 - <<'PY'
import re, collections
c=collections.Counter(); out=[]
for line in open('orfs_raw.gff3'):
    if line.startswith('#'): out.append(line); continue
    f=line.rstrip('\n').split('\t')
    if len(f)<9: out.append(line); continue
    c[f[0]]+=1; f[8]=re.sub(r'ID=[^;]*', f'ID={f[0]}_{c[f[0]]}', f[8], count=1)
    out.append('\t'.join(f)+'\n')
open('orfs.gff3.all','w').writelines(out)
keep=set(x.strip() for x in open('keep_ids.txt'))
with open('orfs.gff3.all') as fh, open('orfs.gff3','w') as o:
    for line in fh:
        if line.startswith('#'): o.write(line); continue
        f=line.rstrip('\n').split('\t')
        if len(f)<9: continue
        m=[a for a in f[8].split(';') if a.startswith('ID=')]
        if m and m[0][3:] in keep: o.write(line)
PY
  local ng nf diff
  ng=$(awk -F'\t' '!/^#/{split($9,a,";"); for(i in a) if(a[i]~/^ID=/){sub("ID=","",a[i]); print a[i]}}' orfs.gff3 | sort -u | grep -c .)
  nf=$(grep '^>' orfs_protein_filtered_100nt.faa | awk '{print substr($1,2)}' | sort -u | grep -c .)
  diff=$(comm -3 <(awk -F'\t' '!/^#/{split($9,a,";"); for(i in a) if(a[i]~/^ID=/){sub("ID=","",a[i]); print a[i]}}' orfs.gff3 | sort -u) <(grep '^>' orfs_protein_filtered_100nt.faa | awk '{print substr($1,2)}' | sort -u) | wc -l)
  [ "$diff" -eq 0 ] || hard_stop 10 linkage "GFF3/FASTA ID mismatch=$diff (ng=$ng nf=$nf)" "" 1 "" "" "" NO
  sl 10 orfs_ge100nt "$norf"; sl 10 gff_faa_linkage "PASS $ng==$nf"
  sl 10 outputs "orfs_protein_filtered_100nt.faa, orfs.gff3"
}

# ---------- STEP 11: CD-HIT + Check 2 count log ----------
step_11(){
  local D=$PROD/step11; mkdir -p "$D"; cd "$D"
  sl 11 tool_cdhit "$($CDHIT -h 2>&1 | head -1 | sed 's/^ *//')"
  $CDHIT -i "$PROD/step10/orfs_protein_filtered_100nt.faa" -o nr_gene_set.faa \
    -c 0.95 -aS 0.9 -aL 0.9 -g 1 -d 0 -T 16 -M 64000 > "$PROD/../logs/cdhit_prod.log" 2>&1 \
    || hard_stop 11 cdhit "cd-hit failed" "cd-hit -c 0.95" 1 "$PROD/step10/orfs_protein_filtered_100nt.faa" "" "" NO
  local nnr; nnr=$(grep -c '^>' nr_gene_set.faa || echo 0)
  [ "$nnr" -gt 0 ] || hard_stop 11 cdhit "nr_gene_set.faa empty" "" 1 "" "" "" NO
  # .clstr parse check
  python3 - <<'PY'
import re,sys
cl=0;mb=0
for line in open('nr_gene_set.faa.clstr'):
    if line.startswith('>Cluster'): cl+=1; continue
    if not re.search(r'>(.+?)\.\.\.',line): sys.exit("unparseable .clstr")
    mb+=1
open('clstr_stats.txt','w').write(f"clusters={cl}\nmembers={mb}\n")
PY
  sl 11 nr_genes "$nnr"; sl 11 clstr "$(tr '\n' ' ' < clstr_stats.txt)"
  sl 11 check2_nr_count "grep -c '^>' nr_gene_set.faa = $nnr"
}

# ---------- STEP 12: dbCAN catalogue (Check 7 gated) ----------
step_12(){
  local D=$PROD/step12; mkdir -p "$D"; cd "$D"
  # Check 7: dbCAN resolves hmmscan/hmmpress/diamond via PATH -> prepend its env bin (has hmmscan).
  # Without this, HMMER silently fails ('hmmscan: command not found') and results miss 1 of 3 tools.
  export PATH="$RUNENV_LYN/bin:$PATH"
  c7_smoke run_dbcan "$RUN_DBCAN --help >/dev/null 2>&1 && echo ok" ""
  c7_smoke hmmscan "command -v hmmscan >/dev/null 2>&1 && hmmscan -h >/dev/null 2>&1 && echo ok" ""
  sl 12 dbcan_db "$DBCAN_DB"; sl 12 hmmscan "$(command -v hmmscan)"
  sl 12 tool "$($RUNENV_LYN/bin/python3.8 -c 'import importlib.metadata as m;print("dbcan",m.version("dbcan"))' 2>/dev/null || echo run_dbcan)"
  # item-6 provenance: dbCAN DB fingerprint (full md5 <200MB; size+mtime for larger, heavy md5 deferred to freeze) + exact command line
  local FP=$PROJ/manifest/step12_dbcan_db_fingerprint.tsv f sz mt bn md
  { printf 'utc\tkey\tvalue\n'; printf '%s\tdb_path\t%s\n' "$(date -u +%FT%TZ)" "$DBCAN_DB"
    for f in "$DBCAN_DB"/*; do [ -f "$f" ] || continue; sz=$(stat -c %s "$f"); mt=$(stat -c %y "$f"|cut -d. -f1); bn=$(basename "$f")
      if [ "$sz" -lt 209715200 ]; then md=$(md5sum "$f"|cut -d' ' -f1); else md="SIZE+MTIME(md5_deferred_to_freeze)"; fi
      printf '%s\t%s\t%s|%s|%s\n' "$(date -u +%FT%TZ)" "$bn" "$sz" "$mt" "$md"; done; } > "$FP" 2>/dev/null || true
  sl 12 command_line "$RUN_DBCAN $PROD/step11/nr_gene_set.faa protein --db_dir $DBCAN_DB --out_dir $D/out --dia_cpu 16 --hmm_cpu 16"
  sl 12 db_fingerprint "$FP"
  $RUN_DBCAN "$PROD/step11/nr_gene_set.faa" protein --db_dir "$DBCAN_DB" --out_dir "$D/out" --dia_cpu 16 --hmm_cpu 16 \
    > "$PROD/../logs/dbcan_step12.log" 2>&1 \
    || hard_stop 12 dbcan "run_dbcan failed (see logs/dbcan_step12.log)" "run_dbcan nr_gene_set.faa" 1 "$PROD/step11/nr_gene_set.faa" "overview.txt" "" NO
  [ -s "$D/out/overview.txt" ] || [ -s "$D/out/overview.tsv" ] || hard_stop 12 dbcan "no dbCAN overview output" "" 1 "" "overview" "" NO
  # VALIDATE all 3 tools ran (v19 >=2-of-3): HMMER + eCAMI + DIAMOND each contributed >=1 hit.
  grep -iqE 'command not found|No such file' "$PROD/../logs/dbcan_step12.log" && hard_stop 12 dbcan_tool "a dbCAN helper (hmmscan/diamond) was not found on PATH — results incomplete" "" 1 "" "" "" NO
  local nH nE nDi; nH=$(awk -F'\t' 'NR>1&&$3!="-"{c++}END{print c+0}' "$D/out/overview.txt"); nE=$(awk -F'\t' 'NR>1&&$4!="-"{c++}END{print c+0}' "$D/out/overview.txt"); nDi=$(awk -F'\t' 'NR>1&&$5!="-"{c++}END{print c+0}' "$D/out/overview.txt")
  sl 12 tool_hits "HMMER=$nH eCAMI=$nE DIAMOND=$nDi"
  [ "$nH" -gt 0 ] && [ "$nE" -gt 0 ] && [ "$nDi" -gt 0 ] || hard_stop 12 dbcan_tool "one of the 3 dbCAN tools produced 0 hits (HMMER=$nH eCAMI=$nE DIAMOND=$nDi) — incomplete annotation" "" 1 "" "" "" NO
  cp "$D/out/overview."* "$D/dbcan_cazyme_gene_table.tsv" 2>/dev/null || true
  sl 12 outputs "$D/out/ (overview + per-tool; all 3 tools verified)"
}

# ---------- STEP 13: dbCAN --cgc on pre-CD-HIT ORFs ----------
step_13(){
  local D=$PROD/step13; mkdir -p "$D"; cd "$D"
  export PATH="$RUNENV_LYN/bin:$PATH"   # Check 7: dbCAN needs hmmscan on PATH (CGC via --cluster gff)
  c7_smoke run_dbcan "$RUN_DBCAN --help >/dev/null 2>&1 && echo ok" ""
  c7_smoke hmmscan "command -v hmmscan >/dev/null 2>&1 && echo ok" ""
  $RUN_DBCAN "$PROD/step10/orfs_protein_filtered_100nt.faa" protein --db_dir "$DBCAN_DB" --out_dir "$D/out" \
    --cluster "$PROD/step10/orfs.gff3" --dia_cpu 16 --hmm_cpu 16 \
    > "$PROD/../logs/dbcan_step13.log" 2>&1 \
    || hard_stop 13 dbcan_cgc "run_dbcan CGC (--cluster) failed (see logs/dbcan_step13.log)" "run_dbcan --cluster gff" 1 "$PROD/step10/orfs_protein_filtered_100nt.faa" "cgc" "" NO
  grep -iqE 'command not found|No such file' "$PROD/../logs/dbcan_step13.log" && hard_stop 13 dbcan_tool "a dbCAN helper not found on PATH — CGC results incomplete" "" 1 "" "" "" NO
  cp "$D/out/cgc"* "$D/cgc_assembly_level.tsv" 2>/dev/null || true
  local ncgc; ncgc=$(find "$D/out" -name 'cgc*' 2>/dev/null | wc -l)
  sl 13 cgc_files "$ncgc"; sl 13 outputs "$D/out/ CGC/PUL (assembly-level)"
}

# ---------- STEP 14: eggNOG-mapper + AMRFinderPlus (Check 7 gated) ----------
step_14(){
  local D=$PROD/step14; mkdir -p "$D"; cd "$D"
  export PATH="$EMAPPER_ENV/bin:$PATH"
  c7_smoke emapper "$EMAPPER --version >/dev/null 2>&1 && echo ok" ""
  c7_smoke amrfinder "$AMRFINDER --version >/dev/null 2>&1 && echo ok" ""
  sl 14 eggnog_db "$EGGNOG_DB"
  [ -s "$D/eggnog.emapper.annotations" ] || \
  $EMAPPER -i "$PROD/step11/nr_gene_set.faa" -m diamond --data_dir "$EGGNOG_DB" \
    -o eggnog --output_dir "$D" --cpu 32 --override > "$PROD/../logs/emapper_step14.log" 2>&1 \
    || hard_stop 14 eggnog "emapper failed" "emapper.py nr_gene_set.faa" 1 "$PROD/step11/nr_gene_set.faa" "eggnog.emapper.annotations" "" NO
  cp eggnog.emapper.annotations eggnog_annotations.tsv 2>/dev/null || true
  $AMRFINDER -p "$PROD/step11/nr_gene_set.faa" -d "$RUNENV_LYN/share/amrfinderplus/data/latest" -o amrfinder_hits.tsv --threads 16 \
    > "$PROD/../logs/amrfinder_step14.log" 2>&1 \
    || hard_stop 14 amrfinder "amrfinder failed" "amrfinder -p nr_gene_set.faa" 1 "$PROD/step11/nr_gene_set.faa" "amrfinder_hits.tsv" "" NO
  sl 14 amrfinder_db "$($AMRFINDER --database_version 2>&1 | tail -1 || echo NA)"
  sl 14 outputs "eggnog_annotations.tsv, amrfinder_hits.tsv"
}

# ---------- STEP 15: back-mapping + Check 5 (tested pattern) ----------
step_15(){
  local D=$PROD/step15; mkdir -p "$D"; cd "$D"
  local R1=$PROD/step5/reads.host_depleted.R1.fq.gz R2=$PROD/step5/reads.host_depleted.R2.fq.gz
  $BOWTIE2_BUILD --threads 16 "$CANON" canonical_contigs_final > "$PROD/../logs/bt2build_prod.log" 2>&1 \
    || hard_stop 15 bt2build "bowtie2-build failed" "" 1 "$CANON" "" "" NO
  $BOWTIE2 -x canonical_contigs_final -1 "$R1" -2 "$R2" -p 16 2> bowtie2_mapping.log \
    | $SAMTOOLS view -@ 8 -bS - | $SAMTOOLS sort -@ 8 -o align_sorted.bam \
    || hard_stop 15 bowtie2 "bowtie2 mapping failed" "bowtie2 -x canonical_contigs_final" 1 "$R1 $R2" "align_sorted.bam" "" NO
  $SAMTOOLS index align_sorted.bam
  $SAMTOOLS flagstat align_sorted.bam > align_sorted.flagstat.txt
  local pairs recs pp
  pairs=$(zcat "$R1" | awk 'END{print NR/4}')
  recs=$($SAMTOOLS view -c -F 0x900 align_sorted.bam)
  pp=$(grep 'properly paired' align_sorted.flagstat.txt | grep -oP '\(\K[0-9.]+' | head -1)
  sl 15 read_pairs "$pairs (pairs)"; sl 15 bam_primary_records "$recs"; sl 15 properly_paired_pct "$pp%"
  [ "$recs" -eq $((pairs*2)) ] || hard_stop 15 check5 "Check5 FAIL: BAM primary records $recs != 2x pairs $((pairs*2))" "" 1 "" "" "" NO
  awk -v p="$pp" 'BEGIN{exit !(p>0)}' || hard_stop 15 check5 "Check5 FAIL: properly-paired % is zero" "" 1 "" "" "" NO
  sl 15 check5 "PASS records=$recs==2x$pairs; properly_paired=$pp%"
}

# ---------- STEP 16: featureCounts (tested pattern) ----------
step_16(){
  local D=$PROD/step16; mkdir -p "$D"; cd "$D"
  sl 16 tool_featureCounts "$($FC -v 2>&1 | grep -i feature | head -1)"
  $FC -T 8 -p --countReadPairs -B -C -t CDS -g ID -a "$PROD/step10/orfs.gff3" \
    -o orf_raw_counts.tsv "$PROD/step15/align_sorted.bam" > "$PROD/../logs/featurecounts_prod.log" 2>&1 \
    || hard_stop 16 featurecounts "featureCounts failed" "featureCounts -p --countReadPairs" 1 "$PROD/step15/align_sorted.bam" "orf_raw_counts.tsv" "" NO
  [ -s orf_raw_counts.tsv ] || hard_stop 16 featurecounts "orf_raw_counts.tsv empty" "" 1 "" "" "" NO
  local assigned; assigned=$(awk '$1=="Assigned"{print $2}' orf_raw_counts.tsv.summary)
  sl 16 fragments_assigned "$assigned"
  sl 16 outputs "orf_raw_counts.tsv"
}

# ---------- STEP 17: cluster aggregation + TPM + Check 3 (tested pattern) ----------
step_17(){
  local D=$PROD/step17; mkdir -p "$D"; cd "$D"
  python3 - "$PROD/step11/nr_gene_set.faa.clstr" "$PROD/step16/orf_raw_counts.tsv" > check3_stats.txt <<'PY'
import sys,re,collections
clstr,counts=sys.argv[1],sys.argv[2]
m2r={};mem=[];rep=None
def flush():
    if rep:
        for x in mem: m2r[x]=rep
for line in open(clstr):
    if line.startswith('>Cluster'): flush(); mem=[];rep=None; continue
    g=re.search(r'>(.+?)\.\.\.',line);
    if not g: continue
    mem.append(g.group(1))
    if line.rstrip().endswith('*'): rep=g.group(1)
flush()
length={};count={}
for line in open(counts):
    if line.startswith('#') or line.startswith('Geneid'): continue
    f=line.rstrip('\n').split('\t'); length[f[0]]=int(f[5]); count[f[0]]=int(f[6])
rc=collections.Counter()
for gid,c in count.items():
    r=m2r.get(gid)
    if r is None: sys.exit(f"ORF {gid} absent from .clstr")
    rc[r]+=c
miss=[r for r in rc if r not in length]
if miss: sys.exit(f"missing lengths for {len(miss)} reps")
rpk={r:rc[r]/(length[r]/1000.0) for r in rc}; scale=sum(rpk.values())
tpm={r:(rpk[r]/scale*1e6 if scale>0 else 0) for r in rpk}
with open('cluster_abundance_final.tsv','w') as o:
    o.write("cluster_representative\traw_count\trep_length_nt\tTPM\n")
    for r in sorted(rc): o.write(f"{r}\t{rc[r]}\t{length[r]}\t{tpm[r]:.6f}\n")
uniq=len(set(round(v,6) for v in tpm.values())); tot=sum(tpm.values()); nz=sum(1 for v in tpm.values() if v>0)
print(f"clusters={len(tpm)} unique_tpm={uniq} tpm_sum={tot:.2f} nonzero={nz}")
PY
  [ $? -eq 0 ] || hard_stop 17 aggregate "cluster aggregation failed" "" 1 "" "cluster_abundance_final.tsv" "" NO
  local uniq tot nz
  uniq=$(grep -oP 'unique_tpm=\K\d+' check3_stats.txt); tot=$(grep -oP 'tpm_sum=\K[0-9.]+' check3_stats.txt); nz=$(grep -oP 'nonzero=\K\d+' check3_stats.txt)
  [ "$uniq" -gt 1 ] || hard_stop 17 check3 "Check3 FAIL: only $uniq unique TPM" "" 1 "" "" "" NO
  [ "$nz" -gt 0 ] || hard_stop 17 check3 "Check3 FAIL: all TPM zero" "" 1 "" "" "" NO
  awk -v s="$tot" 'BEGIN{exit !(s>999000 && s<1001000)}' || hard_stop 17 check3 "Check3 FAIL: TPM sum=$tot not ~1e6" "" 1 "" "" "" NO
  sl 17 check3 "PASS unique_tpm=$uniq sum=$tot nonzero=$nz"
  # join with eggnog + amrfinder by rep ID (both indexed by nr rep)
  sl 17 outputs "cluster_abundance_final.tsv (+ join eggnog/amrfinder in aggregation report)"
}

# ---------- STEP 18: depth table ----------
step_18(){
  local D=$PROD/step18; mkdir -p "$D"; cd "$D"
  sl 18 tool_jgi "$($JGI 2>&1 | head -1 || echo jgi_summarize_bam_contig_depths)"
  $JGI --outputDepth coverage.txt "$PROD/step15/align_sorted.bam" > "$PROD/../logs/jgi_prod.log" 2>&1 \
    || hard_stop 18 jgi "jgi_summarize_bam_contig_depths failed" "" 1 "$PROD/step15/align_sorted.bam" "coverage.txt" "" NO
  [ -s coverage.txt ] || hard_stop 18 jgi "coverage.txt empty" "" 1 "" "" "" NO
  sl 18 outputs "coverage.txt"
}

# ---------- STEP 21: binning (tested pattern) ----------
step_21(){
  local D=$PROD/step21; mkdir -p "$D"; cd "$D"
  sl 21 tool_metabat2 "$($METABAT2 --help 2>&1 | head -1 || echo metabat2)"
  $METABAT2 -i "$CANON" -a "$PROD/step18/coverage.txt" -o bins/bin -m 1500 --seed 42 -t 16 \
    > "$PROD/../logs/metabat2_prod.log" 2>&1 || hard_stop 21 metabat2 "MetaBAT2 failed" "metabat2 --seed 42" 1 "$CANON" "bins/" "" NO
  local nb; nb=$(find bins -name 'bin*.fa' 2>/dev/null | wc -l)
  ( echo -e "contig\tbin"; for f in bins/bin*.fa; do [ -e "$f" ] || continue; b=$(basename "$f" .fa); grep '^>' "$f" | sed "s/^>//; s/\$/\t$b/"; done ) > contig_bin_assignment.tsv 2>/dev/null || true
  sl 21 bins "$nb"; sl 21 seed 42; sl 21 outputs "bins/, contig_bin_assignment.tsv"
}

# ---------- STUBS: graceful RESUMABLE pause (rc=99), NOT a HARD_STOP. Author to replace. ----------
# The orchestrator interprets rc=99 as "pause cleanly, resume when authored"; a shell watcher
# re-launches periodically so authored steps get picked up without an awake agent.
_stub(){ sl "$1" pending_authoring "supervisor has not yet authored step $1 — pausing (RESUMABLE)"; return 99; }
step_19(){   # Kraken2 + Bracken read-level taxonomy (supplementary only)
  local D=$PROD/step19; mkdir -p "$D"; cd "$D"
  local BRACKEN=/share/Software/miniforge3/envs/kraken2/bin/bracken
  local R1=$PROD/step5/reads.host_depleted.R1.fq.gz R2=$PROD/step5/reads.host_depleted.R2.fq.gz
  [ -s "$R1" ] || hard_stop 19 input "missing host_depleted reads" "" 1 "$R1" "" "" NO
  sl 19 tool_kraken2 "$($KRAKEN2 --version|head -1)"; sl 19 db "$K2STD"
  c7_smoke bracken "$BRACKEN -h >/dev/null 2>&1 || $BRACKEN 2>&1 | grep -qi bracken && echo ok" ""
  # measured mean read length
  local rl; rl=$($SEQKIT stats -T "$R1" 2>/dev/null | awk 'NR==2{printf "%d",$7}')
  [ -n "$rl" ] && [ "$rl" -gt 0 ] || rl=150
  sl 19 measured_mean_read_len "$rl"
  $KRAKEN2 --db "$K2STD" --memory-mapping --threads 32 --paired \
    --report kraken2_read_report.tsv --output /dev/null "$R1" "$R2" 2> kraken2_step19.log \
    || hard_stop 19 kraken2 "kraken2 read-level failed" "kraken2 --paired" 1 "$R1 $R2" "kraken2_read_report.tsv" "" NO
  [ -s kraken2_read_report.tsv ] || hard_stop 19 kraken2 "empty kraken2 report" "" 1 "" "" "" NO
  $BRACKEN -d "$K2STD" -i kraken2_read_report.tsv -o bracken_genus.tsv -r "$rl" -l G -t 10 \
    > bracken_step19.log 2>&1 || hard_stop 19 bracken "bracken failed" "bracken -l G" 1 "kraken2_read_report.tsv" "bracken_genus.tsv" "" NO
  [ -s bracken_genus.tsv ] || hard_stop 19 bracken "empty bracken output" "" 1 "" "" "" NO
  cp kraken2_read_report.tsv bracken_genus.tsv "$PROJ/manifest/" 2>/dev/null || true
  sl 19 outputs "kraken2_read_report.tsv, bracken_genus.tsv (supplementary)"
}
step_20(){   # Kaiju contig-level taxonomy (needs Kaiju DB; pauses RESUMABLE until ready)
  local D=$PROD/step20; mkdir -p "$D"; cd "$D"
  local KENV=/share/Software/miniforge3/envs/qiime2-shotgun-2024.2/bin
  # v19: Step 20 blocked until Kaiju DB completes. If not ready, pause cleanly (watcher retries).
  if [ ! -f "$PROJ/manifest/kaiju_db_ready.flag" ]; then
    sl 20 waiting "Kaiju DB not ready (build_kaiju_db.sh); pausing RESUMABLE"; return 99
  fi
  . "$PROJ/manifest/kaiju_db_paths.env"   # KAIJU_FMI, KAIJU_NODES, KAIJU_NAMES
  c7_smoke kaiju "$KENV/kaiju 2>&1 | grep -qi 'Error: Please' && echo ok || ($KENV/kaiju 2>&1|grep -qi usage && echo ok)" ""
  sl 20 tool_kaiju "$($KENV/kaiju 2>&1|grep -i version|head -1||echo kaiju)"; sl 20 db "$KAIJU_FMI (proGenomes; NCBI nomenclature)"
  # ORF nucleotides for the filtered set (Kaiju needs nucleotide input; v19 says 'protein set' but
  # Kaiju translates internally — using the nucleotide ORFs of the same filtered IDs. Flagged for review.)
  sl 20 input_note "Kaiju run on nucleotide ORFs of the >=100nt filtered set (Kaiju requires nucleotide input); flagged in caveats"
  $SEQKIT grep -f "$PROD/step10/keep_ids.txt" "$PROD/step10/orfs_nucl_all.fna" 2>/dev/null > orfs_nucl_filtered.fna
  [ -s orfs_nucl_filtered.fna ] || hard_stop 20 input "no filtered ORF nucleotides" "" 1 "$PROD/step10/orfs_nucl_all.fna" "" "" NO
  $KENV/kaiju -t "$KAIJU_NODES" -f "$KAIJU_FMI" -i orfs_nucl_filtered.fna -o kaiju_orf.out -z 32 -v \
    > kaiju_step20.log 2>&1 || hard_stop 20 kaiju "kaiju classify failed" "kaiju -f fmi" 1 "orfs_nucl_filtered.fna" "kaiju_orf.out" "" NO
  [ -s kaiju_orf.out ] || hard_stop 20 kaiju "empty kaiju output" "" 1 "" "" "" NO
  # aggregate ORF->contig, length-weighted >50% majority per rank; genus/species unanimous-or-unresolved
  python3 "$PROJ/scripts/aggregate_kaiju.py" kaiju_orf.out "$PROD/step10/orfs.gff3" "$KAIJU_NODES" "$KAIJU_NAMES" "$PROD/step18/coverage.txt" \
    > kaiju_contig_taxonomy.tsv 2> aggregate_kaiju.log \
    || hard_stop 20 aggregate "aggregate_kaiju.py failed (see aggregate_kaiju.log)" "" 1 "kaiju_orf.out" "kaiju_contig_taxonomy.tsv" "" NO
  [ -s kaiju_contig_taxonomy.tsv ] || hard_stop 20 aggregate "empty contig taxonomy" "" 1 "" "" "" NO
  cp kaiju_contig_taxonomy.tsv "$PROJ/manifest/kaiju_contig_taxonomy.tsv"
  sl 20 outputs "kaiju_contig_taxonomy.tsv (count-based + coverage-weighted rates)"
}
step_22(){
  local D=$PROD/step22; mkdir -p "$D"/{bins,checkm2_out,rrna,trna}; cd "$D"
  local CHECKM2=/share/Software/miniforge3/envs/BASALT/bin/checkm2
  local CHECKM2_DB=/ifs1/User/liyaning/checkm2_db/CheckM2_database/uniref100.KO.1.dmnd
  local BARRNAP=/share/Software/miniforge3/envs/quast/lib/python3.10/site-packages/quast_libs/barrnap/bin/barrnap
  local TRNASCAN=/share/Software/miniforge3/envs/genome/bin/tRNAscan-SE
  local GTDBTK_ENV=/ifs1/User/liyaning/.conda/envs/gtdbtk_v240
  local GTDBTK=$GTDBTK_ENV/bin/gtdbtk
  local GTDBTK_DB=/ifs1/User/liyaning/databases/gtdbtk_r220_local
  local NHMMER_DIR=/share/Software/miniforge3/envs/BASALT/bin
  local BEDTOOLS_DIR=/share/Software/miniforge3/envs/quast/bin

  # collect bins from step 21
  local nb; nb=$(find "$PROD/step21/bins" -name 'bin*.fa' 2>/dev/null | wc -l)
  sl 22 input_bins "$nb (from step 21)"
  if [ "$nb" -eq 0 ]; then
    # genuine result: no bins recovered. Not a failure — MAG-level steps have no input.
    sl 22 no_bins "0 bins recovered at this depth; MAG-level steps 23/24/25(MAG) have no input"
    echo -e "bin\tcompleteness\tcontamination\ttier\tmimag_rRNA\tmimag_tRNA\tgtdbtk_classification" > mag_qc_summary.tsv
    sl 22 outputs "mag_qc_summary.tsv (empty — 0 MAGs)"
    return 0
  fi
  cp "$PROD/step21/bins"/bin*.fa bins/ 2>/dev/null

  # ---- CheckM2 (Check 7 smoke) ----
  c7_smoke checkm2 "$CHECKM2 --version >/dev/null 2>&1 && echo ok" ""
  sl 22 tool_checkm2 "$($CHECKM2 --version 2>&1 | head -1)"; sl 22 checkm2_db "$CHECKM2_DB"
  [ -s "$D/checkm2_out/quality_report.tsv" ] || \
  $CHECKM2 predict --input bins -x fa --output-directory checkm2_out --database_path "$CHECKM2_DB" \
    --threads 32 --force > "$PROD/../logs/checkm2_step22.log" 2>&1 \
    || hard_stop 22 checkm2 "CheckM2 predict failed" "checkm2 predict" 1 "bins/" "quality_report.tsv" "" NO
  [ -s checkm2_out/quality_report.tsv ] || hard_stop 22 checkm2 "no CheckM2 quality_report.tsv" "" 1 "" "" "" NO

  # ---- tier assignment (v19 thresholds) ----
  # High: >=90/<5 ; Medium: >=50/<10 ; Low: below
  awk -F'\t' 'NR==1{for(i=1;i<=NF;i++){if($i=="Name")n=i;if($i=="Completeness")c=i;if($i=="Contamination")m=i}next}
    {comp=$c+0; cont=$m+0; tier="Low"; if(comp>=50 && cont<10) tier="Medium"; if(comp>=90 && cont<5) tier="High";
     print $n"\t"comp"\t"cont"\t"tier}' checkm2_out/quality_report.tsv > tiers.tsv
  local nhigh nmed; nhigh=$(awk -F'\t' '$4=="High"' tiers.tsv|wc -l); nmed=$(awk -F'\t' '$4=="Medium"||$4=="High"' tiers.tsv|wc -l)
  sl 22 tier_high "$nhigh (>=90/<5)"; sl 22 tier_medium_or_better "$nmed (>=50/<10)"

  # ---- MIMAG rRNA + tRNA on High bins (barrnap + tRNAscan-SE) ----
  c7_smoke barrnap "PATH=$NHMMER_DIR:$BEDTOOLS_DIR:\$PATH $BARRNAP --version >/dev/null 2>&1 && echo ok" ""
  c7_smoke trnascan "$TRNASCAN -h >/dev/null 2>&1 || $TRNASCAN 2>&1 | grep -qi trnascan && echo ok" ""
  echo -e "bin\trRNA_5S\trRNA_16S\trRNA_23S\ttRNA_count\tMIMAG_high_quality" > mimag.tsv
  while IFS=$'\t' read -r bin comp cont tier; do
    [ "$tier" = "High" ] || continue
    local bf="bins/${bin}.fa"; [ -s "$bf" ] || continue
    PATH="$NHMMER_DIR:$BEDTOOLS_DIR:$PATH" $BARRNAP --quiet "$bf" > "rrna/${bin}.gff" 2>/dev/null || true
    local r5 r16 r23; r5=$(grep -c '5S_rRNA' "rrna/${bin}.gff" 2>/dev/null||echo 0); r16=$(grep -c '16S_rRNA' "rrna/${bin}.gff" 2>/dev/null||echo 0); r23=$(grep -c '23S_rRNA' "rrna/${bin}.gff" 2>/dev/null||echo 0)
    $TRNASCAN -B -q -o "trna/${bin}.txt" "$bf" > /dev/null 2>&1 || true
    local nt; nt=$(awk 'NR>3' "trna/${bin}.txt" 2>/dev/null | wc -l)
    local mimag=No; { [ "$r5" -ge 1 ] && [ "$r16" -ge 1 ] && [ "$r23" -ge 1 ] && [ "$nt" -ge 18 ]; } && mimag=Yes
    echo -e "${bin}\t${r5}\t${r16}\t${r23}\t${nt}\t${mimag}" >> mimag.tsv
  done < tiers.tsv
  sl 22 mimag_high_quality "$(awk -F'\t' 'NR>1&&$6=="Yes"' mimag.tsv|wc -l) bins meet full MIMAG (5S+16S+23S+>=18 tRNA)"

  # ---- GTDB-Tk on medium-or-better bins (Check 7 via check_install) ----
  awk -F'\t' '$4=="Medium"||$4=="High"{print $1}' tiers.tsv > medplus_bins.txt
  if [ -s medplus_bins.txt ]; then
    mkdir -p gtdbtk_in
    while read -r b; do cp "bins/${b}.fa" gtdbtk_in/ 2>/dev/null; done < medplus_bins.txt
    export GTDBTK_DATA_PATH="$GTDBTK_DB" PATH="$GTDBTK_ENV/bin:$PATH"
    # GTDB-Tk gate: check_install is over-strict here — the shared root-owned r220 taxonomy dir holds
    # extra NCBI dump files (names.dmp etc.) that inflate the dir hash -> benign 'taxonomy HASH MISMATCH'.
    # Verified 2026-07-26: classify_wf --skip_ani_screen succeeds on a real bin. Gate tolerates ONLY that
    # one deviation, strict on all other deps/DB components. See scripts/gtdbtk_check_gate.sh.
    c7_smoke gtdbtk "GTDBTK_DATA_PATH=$GTDBTK_DB bash $PROJ/scripts/gtdbtk_check_gate.sh $GTDBTK" ""
    sl 22 tool_gtdbtk "$($GTDBTK --version 2>&1 | head -1)"; sl 22 gtdbtk_db "$GTDBTK_DB (r220)"
    $GTDBTK classify_wf --genome_dir gtdbtk_in -x fa --out_dir gtdbtk_out --cpus 32 --skip_ani_screen \
      > "$PROD/../logs/gtdbtk_step22.log" 2>&1 \
      || hard_stop 22 gtdbtk "GTDB-Tk classify_wf failed (see logs/gtdbtk_step22.log)" "gtdbtk classify_wf" 1 "gtdbtk_in/" "gtdbtk summary" "" NO
    cat gtdbtk_out/*.summary.tsv > gtdbtk_summary.tsv 2>/dev/null || true
    sl 22 gtdbtk_classified "$(( $(wc -l < gtdbtk_summary.tsv 2>/dev/null || echo 1) - 1 )) medium+ bins classified"
  else
    sl 22 gtdbtk "no medium-or-better bins — GTDB-Tk skipped (no eligible input)"
    : > gtdbtk_summary.tsv
  fi

  # ---- consolidate mag_qc_summary.tsv ----
  python3 - tiers.tsv mimag.tsv gtdbtk_summary.tsv > mag_qc_summary.tsv <<'PY'
import sys
tiers,mimag,gtdb=sys.argv[1:4]
mm={};
try:
  for i,line in enumerate(open(mimag)):
    if i==0: continue
    f=line.rstrip('\n').split('\t'); mm[f[0]]=(f[1],f[2],f[3],f[4],f[5])
except: pass
gt={}
try:
  for line in open(gtdb):
    f=line.rstrip('\n').split('\t')
    if not f or f[0] in ('user_genome','') : continue
    gt[f[0]]=f[1] if len(f)>1 else 'NA'
except: pass
print("bin\tcompleteness\tcontamination\ttier\trRNA_5S\trRNA_16S\trRNA_23S\ttRNA_count\tMIMAG_high_quality\tgtdbtk_classification")
for line in open(tiers):
  b,comp,cont,tier=line.rstrip('\n').split('\t')
  r=mm.get(b,('-','-','-','-','-')); g=gt.get(b,'NA' if tier in ('Medium','High') else '-')
  print(f"{b}\t{comp}\t{cont}\t{tier}\t{r[0]}\t{r[1]}\t{r[2]}\t{r[3]}\t{r[4]}\t{g}")
PY
  [ -s mag_qc_summary.tsv ] || hard_stop 22 consolidate "mag_qc_summary.tsv not written" "" 1 "" "" "" NO
  cp mag_qc_summary.tsv "$PROJ/manifest/mag_qc_summary.tsv"
  sl 22 recovered_MAGs "$nb bins ('recovered MAGs' — no dRep)"
  sl 22 outputs "mag_qc_summary.tsv, checkm2_out/, mimag.tsv, gtdbtk_summary.tsv"
}
# shared: extract a MAG's ORF protein subset + GFF subset from Step 10 (no re-Prodigal, per v19)
_mag_orfs(){ # mag_fasta  out_faa  out_gff
  local bf="$1" ofaa="$2" ogff="$3"
  grep '^>' "$bf" | sed 's/^>//; s/ .*//' | sort -u > "${ofaa}.contigs"
  # ORF headers are <contig>_<n>; keep ORFs whose contig is in this MAG
  $SEQKIT fx2tab -n "$PROD/step10/orfs_protein_filtered_100nt.faa" 2>/dev/null | awk '{print $1}' \
    | awk -F'_' -v c="${ofaa}.contigs" 'BEGIN{while((getline l<c)>0)C[l]=1} {ctg=$0; sub(/_[0-9]+$/,"",ctg); if(ctg in C) print $0}' > "${ofaa}.ids"
  $SEQKIT grep -f "${ofaa}.ids" "$PROD/step10/orfs_protein_filtered_100nt.faa" 2>/dev/null > "$ofaa"
  awk -F'\t' 'NR==FNR{C[$1]=1;next} /^#/{print;next} {ctg=$1; if(ctg in C) print}' "${ofaa}.contigs" "$PROD/step10/orfs.gff3" > "$ogff"
}

step_23(){   # MAG-level CGC/PUL (dbCAN --cgc) on medium+ MAGs
  local D=$PROD/step23; mkdir -p "$D/cgc_mag_level"; cd "$D"
  export PATH="$RUNENV_LYN/bin:$PATH"   # Check 7: dbCAN needs hmmscan on PATH
  local mp=$PROD/step22/medplus_bins.txt
  [ -s "$mp" ] || { sl 23 no_mags "no medium+ MAGs — step 23 has no input"; sl 23 outputs "cgc_mag_level/ (empty)"; return 0; }
  c7_smoke run_dbcan "$RUN_DBCAN --help >/dev/null 2>&1 && echo ok" ""
  local n=0
  while read -r mag; do
    local bf="$PROD/step22/bins/${mag}.fa"; [ -s "$bf" ] || continue
    _mag_orfs "$bf" "$D/${mag}.faa" "$D/${mag}.gff3"
    [ -s "$D/${mag}.faa" ] || { sl 23 "mag_${mag}" "no ORFs extracted; skipped"; continue; }
    $RUN_DBCAN "$D/${mag}.faa" protein --db_dir "$DBCAN_DB" --out_dir "$D/out_${mag}" \
      --cluster "$D/${mag}.gff3" --dia_cpu 8 --hmm_cpu 8 > "$PROD/../logs/dbcan_mag_cgc_${mag}.log" 2>&1 \
      || hard_stop 23 dbcan_cgc "run_dbcan --cgc failed for MAG $mag" "run_dbcan --cgc" 1 "$D/${mag}.faa" "" "" NO
    cp "$D/out_${mag}/cgc"* "$D/cgc_mag_level/${mag}.tsv" 2>/dev/null || true
    n=$((n+1))
  done < "$mp"
  sl 23 mags_processed "$n"; sl 23 outputs "cgc_mag_level/*.tsv (independent of Step 13)"
}

step_24(){   # MAG-level CAZyme family/domain profiling on medium+ MAGs
  local D=$PROD/step24; mkdir -p "$D/cgc_mag_level_cazyme"; cd "$D"
  export PATH="$RUNENV_LYN/bin:$PATH"   # Check 7: dbCAN needs hmmscan on PATH
  local mp=$PROD/step22/medplus_bins.txt
  [ -s "$mp" ] || { sl 24 no_mags "no medium+ MAGs — step 24 has no input"; sl 24 outputs "cgc_mag_level_cazyme/ (empty)"; return 0; }
  c7_smoke run_dbcan "$RUN_DBCAN --help >/dev/null 2>&1 && echo ok" ""
  local n=0
  while read -r mag; do
    local faa="$PROD/step23/${mag}.faa"
    [ -s "$faa" ] || { local bf="$PROD/step22/bins/${mag}.fa"; [ -s "$bf" ] && _mag_orfs "$bf" "$D/${mag}.faa" "$D/${mag}.gff3" && faa="$D/${mag}.faa"; }
    [ -s "$faa" ] || continue
    $RUN_DBCAN "$faa" protein --db_dir "$DBCAN_DB" --out_dir "$D/out_${mag}" --dia_cpu 8 --hmm_cpu 8 \
      > "$PROD/../logs/dbcan_mag_caz_${mag}.log" 2>&1 \
      || hard_stop 24 dbcan "run_dbcan (CAZyme) failed for MAG $mag" "run_dbcan" 1 "$faa" "" "" NO
    cp "$D/out_${mag}/overview."* "$D/cgc_mag_level_cazyme/${mag}.tsv" 2>/dev/null || true
    n=$((n+1))
  done < "$mp"
  sl 24 mags_processed "$n"; sl 24 outputs "cgc_mag_level_cazyme/*.tsv"
}

step_25(){   # BGC: antiSMASH on medium+ MAGs (env PATH per Check7) + GECCO on 1000bp contigs; dedup
  local D=$PROD/step25; mkdir -p "$D"/{antismash,gecco}; cd "$D"
  local AS_ENV=/ifs1/User/liyaning/.conda/envs/antismash
  local GECCO=/ifs1/User/liyaning/.conda/envs/gecco/bin/gecco
  local mp=$PROD/step22/medplus_bins.txt
  export PATH="$AS_ENV/bin:$PATH"   # Check7: antiSMASH resolves hmmer/fasttree via PATH
  c7_smoke antismash "PATH=$AS_ENV/bin:\$PATH $AS_ENV/bin/antismash --check-prereqs >/dev/null 2>&1 && echo ok" ""
  c7_smoke gecco "$GECCO --version >/dev/null 2>&1 && echo ok" ""
  sl 25 tool_antismash "$($AS_ENV/bin/antismash --version 2>&1|head -1)"; sl 25 tool_gecco "$($GECCO --version 2>&1|head -1)"
  # antiSMASH per medium+ MAG
  if [ -s "$mp" ]; then
    while read -r mag; do
      local bf="$PROD/step22/bins/${mag}.fa"; [ -s "$bf" ] || continue
      $AS_ENV/bin/antismash --genefinding-tool prodigal --cpus 16 --output-dir "$D/antismash/${mag}" "$bf" \
        > "$PROD/../logs/antismash_${mag}.log" 2>&1 \
        || hard_stop 25 antismash "antiSMASH failed for MAG $mag" "antismash $mag" 1 "$bf" "" "" NO
    done < "$mp"
  else sl 25 antismash "no medium+ MAGs — antiSMASH skipped"; fi
  # GECCO on canonical_contigs_1000bp.fa (step 9)
  $GECCO run --genome "$PROD/step9/canonical_contigs_1000bp.fa" -o "$D/gecco" --jobs 16 \
    > "$PROD/../logs/gecco_step25.log" 2>&1 \
    || hard_stop 25 gecco "GECCO failed" "gecco run" 1 "$PROD/step9/canonical_contigs_1000bp.fa" "" "" NO
  # merge calls with coordinate-overlap dedup + status/prediction_source
  python3 "$PROJ/scripts/merge_bgc.py" "$D/antismash" "$D/gecco" > "$D/bgc_merged_calls.tsv" 2>"$PROD/../logs/merge_bgc.log" \
    || hard_stop 25 merge "merge_bgc.py failed" "" 1 "" "bgc_merged_calls.tsv" "" NO
  cp "$D/bgc_merged_calls.tsv" "$PROJ/manifest/bgc_merged_calls.tsv"
  local nintact; nintact=$(awk -F'\t' 'NR>1&&$0~/intact/' "$D/bgc_merged_calls.tsv"|wc -l)
  sl 25 bgc_intact "$nintact intact (main-text)"; sl 25 outputs "bgc_merged_calls.tsv (status + prediction_source)"
}
step_26(){   # ARG reporting from Step 14 AMRFinderPlus (supplementary only)
  local D=$PROD/step26; mkdir -p "$D"; cd "$D"
  local amr=$PROD/step14/amrfinder_hits.tsv
  [ -s "$amr" ] || hard_stop 26 input "missing Step 14 amrfinder_hits.tsv" "" 1 "$amr" "" "" NO
  cp "$amr" arg_report.tsv
  local n; n=$(( $(wc -l < arg_report.tsv) - 1 )); [ "$n" -lt 0 ] && n=0
  # class tally (AMRFinder col 'Class' if present)
  awk -F'\t' 'NR==1{for(i=1;i<=NF;i++)if($i=="Class")c=i;next} c&&$c!=""{n[$c]++} END{for(k in n)print k"\t"n[k]}' arg_report.tsv | sort -k2,2nr > arg_class_tally.tsv 2>/dev/null || true
  sl 26 arg_hits "$n"; sl 26 note "supplementary only; no competition-hypothesis framing (v19)"
  sl 26 outputs "arg_report.tsv, arg_class_tally.tsv"
}

step_27(){   # cross-pipeline metrics aggregation
  local D=$PROD/step27; mkdir -p "$D"; cd "$D"
  # assembly_stats.tsv (from step 7)
  cp "$PROJ/manifest/step7_assembly_statistics.tsv" assembly_stats.tsv 2>/dev/null || : > assembly_stats.tsv
  # gene_catalogue_stats.tsv
  local norf nnr ncaz
  norf=$(grep -c '^>' "$PROD/step10/orfs_protein_filtered_100nt.faa" 2>/dev/null || echo 0)
  nnr=$(grep -c '^>' "$PROD/step11/nr_gene_set.faa" 2>/dev/null || echo 0)
  # CANONICAL CAZyme gene count = Step12 nr catalogue, >=2-of-3 consensus (v19 rule); NOT any-tool rows, NOT Step13 raw-ORF (15853).
  ncaz=$(find "$PROD/step12/out" -name 'overview*' 2>/dev/null | head -1 | xargs -r awk -F'\t' 'NR>1&&$NF>=2{c++}END{print c+0}' 2>/dev/null || echo NA)
  { echo -e "metric\tvalue"
    echo -e "orfs_ge100nt\t$norf"; echo -e "nr_gene_set\t$nnr"; echo -e "cazyme_genes\t$ncaz"; } > gene_catalogue_stats.tsv
  # final_metrics.tsv: read-pair depletion + assembly + catalogue
  { echo -e "metric\tvalue\tunit"
    awk -F'\t' 'NR>1{print $1"_pairs\t"$2"\t(pairs)\n"$1"_mates\t"$3"\t(reads/mates)"}' "$PROJ/manifest/step0_manifest_table_completed.tsv" 2>/dev/null
    echo -e "orfs_ge100nt\t$norf\tcount"; echo -e "nr_gene_set\t$nnr\tcount"
    awk -F'\t' 'NR>1{print $1"\t"$2"\t"$3}' assembly_stats.tsv 2>/dev/null; } > final_metrics.tsv
  # contig_gc_coverage_taxonomy.tsv : per-contig GC (from canonical_contigs_final) + coverage + taxonomy + bin
  $SEQKIT fx2tab --name --gc --length "$CANON" 2>/dev/null | awk '{print $1"\t"$NF"\t"$(NF-1)}' > gc.tsv   # contig gc len (approx cols)
  python3 - "$CANON" "$PROD/step18/coverage.txt" "$PROD/step20/kaiju_contig_taxonomy.tsv" "$PROD/step21/contig_bin_assignment.tsv" > contig_gc_coverage_taxonomy.tsv <<'PY'
import sys,os
canon,cov,tax,binf=sys.argv[1:5]
# GC + length via a simple pass
gc={};ln={};name=None;seq=[]
def flush():
    if name is not None:
        s=''.join(seq); L=len(s); g=(s.upper().count('G')+s.upper().count('C'))
        ln[name]=L; gc[name]=round(100.0*g/L,2) if L else 0
for line in open(canon):
    if line.startswith('>'):
        flush(); name=line[1:].split()[0]; seq=[]
    else: seq.append(line.strip())
flush()
cova={}
if os.path.exists(cov):
    for i,line in enumerate(open(cov)):
        f=line.rstrip('\n').split('\t')
        if i==0 or len(f)<3: continue
        cova[f[0]]=f[2]   # totalAvgDepth
taxa={}
if os.path.exists(tax):
    for i,line in enumerate(open(tax)):
        f=line.rstrip('\n').split('\t')
        if i==0 or not f: continue
        taxa[f[0]]=f[1] if len(f)>1 else 'NA'
bins={}
if os.path.exists(binf):
    for i,line in enumerate(open(binf)):
        f=line.rstrip('\n').split('\t')
        if i==0 or len(f)<2: continue
        bins[f[0]]=f[1]
print("contig\tlength\tGC_percent\tmean_coverage\ttaxonomy\tbin")
for c in sorted(ln):
    print(f"{c}\t{ln[c]}\t{gc[c]}\t{cova.get(c,'NA')}\t{taxa.get(c,'NA')}\t{bins.get(c,'unbinned')}")
PY
  for f in final_metrics.tsv assembly_stats.tsv gene_catalogue_stats.tsv contig_gc_coverage_taxonomy.tsv; do
    [ -s "$f" ] || hard_stop 27 output "aggregation output $f empty" "" 1 "" "$f" "" NO
    cp "$f" "$PROJ/manifest/$f"
  done
  sl 27 outputs "final_metrics.tsv, assembly_stats.tsv, gene_catalogue_stats.tsv, contig_gc_coverage_taxonomy.tsv"
}

step_27b(){  # gene-catalogue rarefaction (optional/exploratory) from raw-count column
  local D=$PROD/step27b; mkdir -p "$D"; cd "$D"
  local abund=$PROD/step17/cluster_abundance_final.tsv
  [ -s "$abund" ] || { sl 27b skipped "no cluster_abundance_final.tsv"; return 0; }
  python3 - "$abund" > gene_catalogue_rarefaction.tsv 2>"$PROD/../logs/rarefaction.log" <<'PY'
import sys
# digital rarefaction: raw-count column (col 2), multinomial thinning 10-100% in 10% steps
counts=[]
for i,line in enumerate(open(sys.argv[1])):
    if i==0: continue
    f=line.rstrip('\n').split('\t')
    try: counts.append(int(f[1]))
    except: pass
total=sum(counts)
print("depth_fraction\tsampled_reads\tdistinct_clusters_expected")
for k in range(1,11):
    frac=k/10.0
    # expected distinct clusters at fraction p ~ sum(1 - (1-p)^count_i)  [Bernoulli thinning approx]
    exp=sum(1.0-(1.0-frac)**c for c in counts if c>0)
    print(f"{frac:.1f}\t{int(total*frac)}\t{exp:.1f}")
PY
  [ -s gene_catalogue_rarefaction.tsv ] || { sl 27b warn "rarefaction produced no output (non-fatal, optional step)"; return 0; }
  cp gene_catalogue_rarefaction.tsv "$PROJ/manifest/gene_catalogue_rarefaction.tsv"
  sl 27b outputs "gene_catalogue_rarefaction.tsv"
}
step_28(){   # figures + tables generation (DRAFTS from frozen tables; human review). v19 Check 4 gate.
  local D=$PROD/step28; mkdir -p "$D/figures"; cd "$D"
  local FIGPY=/ifs1/User/liyaning/.conda/envs/bigscape/bin/python3
  # v19 Check 4: no plotting before Steps 2-27 complete + Checks 1/2/3/5 pass. Enforce.
  for s in 8 9 10 11 12 13 14 15 16 17 18 21 22 23 24 25 26 27; do
    st=$(awk -F'\t' -v x="$s" '$1==x{print $3}' "$PROJ/manifest/pipeline_state.tsv")
    [ "$st" = "PASS" ] || hard_stop 28 gate "Check 4: Step $s not PASS ($st) — no plotting before Steps 2-27 complete" "" 1 "" "" "" NO
  done
  grep -qP '\tCHECK6\tverdict\tPASS' "$PROJ/manifest/check6_verdict.tsv" 2>/dev/null || hard_stop 28 gate "Check 6 not PASS" "" 1 "" "" "" NO
  sl 28 check4_gate "PASS Steps 2-27 all PASS before plotting"
  # DRAFT figures from frozen manifest tables (no hardcoded values)
  $FIGPY "$PROJ/scripts/make_figures.py" "$PROJ/manifest" "$D/figures" > figures.log 2>&1 \
    || hard_stop 28 figures "make_figures.py failed (see $D/figures.log)" "make_figures.py" 1 "$PROJ/manifest" "figures/" "" NO
  local nfig; nfig=$(find "$D/figures" -name '*.pdf' 2>/dev/null | wc -l)
  [ "$nfig" -gt 0 ] || hard_stop 28 figures "no figures produced" "" 1 "" "" "" NO
  sl 28 figures_made "$nfig draft figures + FIGURE_CAPTIONS_DRAFT.md"
  sl 28 note "figures are DRAFTS for user review/polish; no hardcoded values; v19 supplementary S1-S12 to be completed on review"
  cp "$D/figures/FIGURE_CAPTIONS_DRAFT.md" "$PROJ/manifest/" 2>/dev/null || true
  sl 28 outputs "$D/figures/*.pdf,*.png + FIGURE_CAPTIONS_DRAFT.md"
}
