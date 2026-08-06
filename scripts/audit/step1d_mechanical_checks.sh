#!/usr/bin/env bash
# STEP 1 (part d) — remaining mechanical checks required by v16 Step 1:
#   Prodigal FASTA headers match GFF3 IDs; .clstr parses; featureCounts == manual hand-tally;
#   cluster_abundance_final.tsv has >1 unique TPM and sums to ~1e6 (Check 3);
#   Check 5 (BAM records = 2 x read pairs); depth-dependent steps complete without error.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
SAMTOOLS=/share/Software/miniforge3/bin/samtools
SEQKIT=/share/Software/miniforge3/bin/seqkit
BOWTIE2=/share/Software/miniforge3/bin/bowtie2
BOWTIE2_BUILD=/share/Software/miniforge3/bin/bowtie2-build
PRODIGAL=/share/Software/miniforge3/bin/prodigal
CDHIT=/ifs1/User/liyaning/.conda/envs/lyn_env/bin/cd-hit
FC=/share/Software/miniforge3/envs/rnaseq/bin/featureCounts
JGI=/share/Software/miniforge3/envs/BASALT/bin/jgi_summarize_bam_contig_depths
METABAT2=/share/Software/miniforge3/envs/BASALT/bin/metabat2
GECCO=/ifs1/User/liyaning/.conda/envs/gecco/bin/gecco

D=$PROJ/step1_dryrun
MAN=$PROJ/manifest/step1_provenance.tsv
VAL=$D/validation/step1_validation_report.tsv
mkdir -p "$D"/{step8,step10,step11,step15,step16,step17,step21,step25}

mlog() { printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "STEP1" "$1" "$2" >> "$MAN"; }
vlog() { printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" "$3" >> "$VAL"; }
die() { echo "[step1d] FATAL: $*" >&2; vlog "${1:-unknown}" FAIL "$*"; exit 1; }

mlog tool_prodigal "$($PRODIGAL -v 2>&1 | tr -d '\n')"
mlog tool_cdhit "$($CDHIT -h 2>&1 | head -1 | sed 's/^\s*//')"
mlog tool_featureCounts "$($FC -v 2>&1 | grep -i feature | head -1)"
mlog tool_bowtie2 "$($BOWTIE2 --version | head -1)"
mlog tool_gecco "$($GECCO --version 2>&1 | head -1)"

# ============ STEP 8 (dry run) — drop flagged eukaryotic contigs ============
cd "$D/step8"
cut -f1 flagged_eukaryotic_contigs.tsv | sort -u > flagged_ids.txt
NFLAG=$(wc -l < flagged_ids.txt)
$SEQKIT grep -v -f flagged_ids.txt "$D/step7/canonical_contigs_500bp.fa" > canonical_contigs_final.fa
NFIN=$(grep -c '^>' canonical_contigs_final.fa || true)
[ "$NFIN" -gt 0 ] || die step8_final "canonical_contigs_final.fa empty"
mlog step8_flagged_removed "$NFLAG"
mlog step8_canonical_final_contigs "$NFIN"
vlog step8_canonical_final PASS "$NFIN contigs retained; $NFLAG eukaryotic flagged/removed"

# ============ STEP 10 — Prodigal ============
cd "$D/step10"
$PRODIGAL -i "$D/step8/canonical_contigs_final.fa" -p meta -g 11 \
  -a orfs_protein_all.faa -d orfs_nucl_all.fna -f gff -o orfs_raw.gff3 \
  > "$PROJ/logs/prodigal_step1.log" 2>&1 || die step10_prodigal "prodigal failed"

# discard ORFs <100nt (nucleotide length from the -d output)
$SEQKIT seq -m 100 orfs_nucl_all.fna | grep '^>' | awk '{print substr($1,2)}' | sort -u > keep_ids.txt
$SEQKIT grep -f keep_ids.txt orfs_protein_all.faa > orfs_protein_filtered_100nt.faa
NORF=$(grep -c '^>' orfs_protein_filtered_100nt.faa || true)
[ "$NORF" -gt 0 ] || die step10_filter "no ORFs >=100nt"
mlog step10_orfs_ge100nt "$NORF"

# --- Prodigal GFF3 ID vs FASTA header linkage -------------------------------
# Prodigal's GFF ID attribute is '<contig_ordinal>_<orf_ordinal>' (e.g. ID=1_4) whereas the
# protein FASTA header is '<contig_name>_<orf_ordinal>' (e.g. k141_123_4). These DO NOT match,
# so featureCounts -g ID would not join to the CD-HIT/nr key. v16 requires the linkage to be
# repaired here in Step 1, not patched downstream. We rewrite ID to <seqid>_<orf_ordinal>.
python3 - <<'PY'
import re, collections
counts = collections.Counter()
out = []
for line in open('orfs_raw.gff3'):
    if line.startswith('#'):
        out.append(line); continue
    f = line.rstrip('\n').split('\t')
    if len(f) < 9: out.append(line); continue
    seqid = f[0]
    counts[seqid] += 1
    new_id = f"{seqid}_{counts[seqid]}"
    f[8] = re.sub(r'ID=[^;]*', f'ID={new_id}', f[8], count=1)
    out.append('\t'.join(f) + '\n')
open('orfs.gff3','w').writelines(out)
PY

# keep only CDS lines whose ID survived the >=100nt filter
python3 - <<'PY'
keep = set(x.strip() for x in open('keep_ids.txt'))
kept = 0
with open('orfs.gff3') as fh, open('orfs_filtered.gff3','w') as out:
    for line in fh:
        if line.startswith('#'):
            out.write(line); continue
        f = line.rstrip('\n').split('\t')
        if len(f) < 9: continue
        m = [a for a in f[8].split(';') if a.startswith('ID=')]
        if m and m[0][3:] in keep:
            out.write(line); kept += 1
print(f"kept_cds={kept}")
PY
mv orfs_filtered.gff3 orfs.gff3

GFFIDS=$(awk -F'\t' '!/^#/{split($9,a,";"); for(i in a) if(a[i]~/^ID=/){sub("ID=","",a[i]); print a[i]}}' orfs.gff3 | sort -u)
FAAIDS=$(grep '^>' orfs_protein_filtered_100nt.faa | awk '{print substr($1,2)}' | sort -u)
NG=$(echo "$GFFIDS" | grep -c . || true); NF=$(echo "$FAAIDS" | grep -c . || true)
DIFF=$(comm -3 <(echo "$GFFIDS") <(echo "$FAAIDS") | wc -l)
mlog step10_gff3_ids "$NG"; mlog step10_faa_ids "$NF"; mlog step10_id_mismatches "$DIFF"
[ "$DIFF" -eq 0 ] || die step10_gff3_faa_linkage "GFF3/FASTA ID mismatch count=$DIFF (NG=$NG NF=$NF)"
vlog step10_gff3_faa_linkage PASS "$NG GFF3 IDs == $NF FASTA headers (0 mismatches, after ID normalisation)"
mlog step10_id_normalisation "prodigal ID=<ctg_ordinal>_<orf> rewritten to <seqid>_<orf> to match .faa headers and CD-HIT key"

# ============ STEP 11 — CD-HIT ============
cd "$D/step11"
$CDHIT -i "$D/step10/orfs_protein_filtered_100nt.faa" -o nr_gene_set.faa \
  -c 0.95 -aS 0.9 -aL 0.9 -g 1 -d 0 -T 16 -M 64000 > "$PROJ/logs/cdhit_step1.log" 2>&1 \
  || die step11_cdhit "cd-hit failed"
NNR=$(grep -c '^>' nr_gene_set.faa || true)
[ "$NNR" -gt 0 ] || die step11_cdhit "nr_gene_set.faa empty"
mlog step11_nr_genes "$NNR"

# .clstr must parse: every member maps to exactly one representative
python3 - <<'PY'
import sys, re
rep = {}; members = 0; clusters = 0; cur = None
for line in open('nr_gene_set.faa.clstr'):
    if line.startswith('>Cluster'):
        clusters += 1; cur = None; continue
    m = re.search(r'>(.+?)\.\.\.', line)
    if not m: sys.exit(f"UNPARSEABLE: {line!r}")
    name = m.group(1); members += 1
    if line.rstrip().endswith('*'):
        if cur is not None: sys.exit("two representatives in one cluster")
        cur = name
    rep[name] = None
print(f"clusters={clusters} members={members}")
open('clstr_parse_stats.txt','w').write(f"clusters={clusters}\nmembers={members}\n")
PY
CL=$(grep -oP 'clusters=\K\d+' clstr_parse_stats.txt); MB=$(grep -oP 'members=\K\d+' clstr_parse_stats.txt)
[ "$CL" -eq "$NNR" ] || die step11_clstr "clusters($CL) != representatives($NNR)"
mlog step11_clusters "$CL"; mlog step11_clstr_members "$MB"
vlog step11_clstr_parse PASS "clusters=$CL == representatives=$NNR; members=$MB"

# ============ STEP 15 — back-mapping (Check 5) ============
cd "$D/step15"
$BOWTIE2_BUILD --threads 16 "$D/step8/canonical_contigs_final.fa" canonical_contigs_final \
  > "$PROJ/logs/bt2build_step15.log" 2>&1
$BOWTIE2 -x canonical_contigs_final \
  -1 "$D/step5/reads.host_depleted.R1.fq.gz" -2 "$D/step5/reads.host_depleted.R2.fq.gz" \
  -p 16 2> bowtie2_mapping.log | $SAMTOOLS view -@ 8 -bS - | $SAMTOOLS sort -@ 8 -o align_sorted.bam
$SAMTOOLS index align_sorted.bam
$SAMTOOLS flagstat align_sorted.bam > align_sorted.flagstat.txt

PAIRS=$(zcat "$D/step5/reads.host_depleted.R1.fq.gz" | awk 'END{print NR/4}')
RECS=$($SAMTOOLS view -c -F 0x900 align_sorted.bam)   # exclude secondary+supplementary
PP=$(grep 'properly paired' align_sorted.flagstat.txt | grep -oP '\(\K[0-9.]+' | head -1)
mlog step15_read_pairs "$PAIRS (pairs)"
mlog step15_bam_primary_records "$RECS"
mlog step15_properly_paired_pct "$PP%"
[ "$RECS" -eq $((PAIRS * 2)) ] || die check5_bam_records "primary BAM records=$RECS != 2 x pairs=$((PAIRS*2))"
awk -v p="$PP" 'BEGIN{exit !(p>0)}' || die check5_properly_paired "properly-paired % is zero"
vlog check5_bam_records PASS "$RECS == 2 x $PAIRS"
vlog check5_properly_paired PASS "${PP}% properly paired"

# ============ STEP 16 — featureCounts + independent hand-tally ============
cd "$D/step16"
mlog cmd_featureCounts "$FC -T 8 -p --countReadPairs -B -C -t CDS -g ID -a orfs.gff3 -o orf_raw_counts.tsv align_sorted.bam"
$FC -T 8 -p --countReadPairs -B -C -t CDS -g ID \
  -a "$D/step10/orfs.gff3" -o orf_raw_counts.tsv "$D/step15/align_sorted.bam" \
  > "$PROJ/logs/featurecounts_step1.log" 2>&1 || die step16_featurecounts "featureCounts failed"

# --- Ambiguity accounting (logged metric only; does not alter counting) ------
# featureCounts default (no -O) discards fragments overlapping >1 CDS. Prodigal ORFs abut,
# so this fraction is non-trivial and must be auditable in the manuscript Methods.
SUMF=orf_raw_counts.tsv.summary
FC_ASSIGNED=$(awk '$1=="Assigned"{print $2}' $SUMF)
FC_AMBIG=$(awk '$1=="Unassigned_Ambiguity"{print $2}' $SUMF)
FC_SINGLE=$(awk '$1=="Unassigned_Singleton"{print $2}' $SUMF)
FC_CHIM=$(awk '$1=="Unassigned_Chimera"{print $2}' $SUMF)
FC_NOFEAT=$(awk '$1=="Unassigned_NoFeatures"{print $2}' $SUMF)
FC_UNMAP=$(awk '$1=="Unassigned_Unmapped"{print $2}' $SUMF)
FC_MAPPED_FRAGS=$((FC_ASSIGNED + FC_AMBIG + FC_SINGLE + FC_CHIM + FC_NOFEAT))
AMB_RATE=$(awk -v a="$FC_AMBIG" -v t="$FC_MAPPED_FRAGS" 'BEGIN{printf "%.6f",(t>0)?a/t:0}')
mlog step16_fragments_assigned "$FC_ASSIGNED (fragments)"
mlog step16_fragments_ambiguous "$FC_AMBIG (fragments)"
mlog step16_fragments_singleton "$FC_SINGLE (fragments)"
mlog step16_fragments_chimeric "$FC_CHIM (fragments)"
mlog step16_fragments_nofeature "$FC_NOFEAT (fragments)"
mlog step16_fragments_unmapped "$FC_UNMAP (fragments)"
mlog step16_mapped_fragments_total "$FC_MAPPED_FRAGS (fragments)"
mlog step16_ambiguity_rate "$AMB_RATE (Unassigned_Ambiguity / mapped fragments)"
mlog step16_ambiguity_note "featureCounts default (no -O) discards multi-CDS fragments; Prodigal ORFs abut, so this rate is expected to be non-zero"
vlog step16_ambiguity_rate_logged PASS "ambiguity_rate=$AMB_RATE ($FC_AMBIG / $FC_MAPPED_FRAGS mapped fragments)"

# --- Independent hand-tally -------------------------------------------------
# featureCounts resolves fragments overlapping >1 CDS with an internal rule (per-read
# assignment + fragment reconciliation) that a naive interval tally does not reproduce.
# Prodigal ORFs abut (ORF_n end == ORF_n+1 start), so dense loci are inherently ambiguous
# and are NOT a sound basis for a hand-tally.
# We therefore hand-tally ISOLATED CDS (no neighbouring CDS within 1000bp on the same
# contig), where no fragment can span two features and every correct implementation must
# agree exactly. This validates both the fragment-counting semantics and the -g ID join key.
$SAMTOOLS view -F 0x904 "$D/step15/align_sorted.bam" > primary.sam
python3 - "$D/step10/orfs.gff3" orf_raw_counts.tsv primary.sam > hand_tally.txt <<'PY'
import re, sys, collections
gff, counts_f, sam = sys.argv[1], sys.argv[2], sys.argv[3]
PAD = 1000
cds = collections.defaultdict(list)
for line in open(gff):
    if line.startswith('#'): continue
    f = line.rstrip('\n').split('\t')
    if len(f) < 9 or f[2] != 'CDS': continue
    gid = [a[3:] for a in f[8].split(';') if a.startswith('ID=')][0]
    cds[f[0]].append((int(f[3]), int(f[4]), gid))

fc = {}
for line in open(counts_f):
    if line.startswith('#') or line.startswith('Geneid'): continue
    f = line.split('\t'); fc[f[0]] = int(f[6])

iso = []
for c, l in cds.items():
    for s, e, g in l:
        if all(g2 == g or (e2 < s - PAD or s2 > e + PAD) for s2, e2, g2 in l):
            if fc.get(g, 0) > 0: iso.append((fc[g], g, c, s, e))
iso.sort(reverse=True)
if not iso:
    print("FAIL\tno isolated CDS with non-zero counts -- cannot hand-tally"); sys.exit(1)

def blocks(pos, cigar):
    out = []; p = pos
    for n, op in re.findall(r'(\d+)([MIDNSHP=X])', cigar):
        n = int(n)
        if op in 'M=X': out.append((p, p + n - 1)); p += n
        elif op in 'DN': p += n
    return out

frags = collections.defaultdict(list)
for line in open(sam):
    f = line.split('\t')
    if f[2] == '*' or f[5] == '*': continue
    frags[f[0]].append((f[2], blocks(int(f[3]), f[5])))

targets = iso[:5]
bad = 0
for cnt, g, c, s, e in targets:
    n = 0
    for qn, al in frags.items():
        if len(al) != 2 or al[0][0] != al[1][0] or al[0][0] != c: continue
        if any(bs <= e and be >= s for _, bl in al for bs, be in bl): n += 1
    ok = (n == cnt)
    if not ok: bad += 1
    print(f"{'MATCH' if ok else 'MISMATCH'}\t{g}\t{c}:{s}-{e}\tfeatureCounts={cnt}\tmanual={n}")
print(f"SUMMARY\tisolated_cds_tested={len(targets)}\tmismatches={bad}\ttotal_isolated={len(iso)}")
sys.exit(1 if bad else 0)
PY
TALLY_RC=$?
cat hand_tally.txt
SUMM=$(grep '^SUMMARY' hand_tally.txt | cut -f2-)
mlog step16_hand_tally_detail "$(grep -E '^(MATCH|MISMATCH)' hand_tally.txt | tr '\n' ';')"
mlog step16_hand_tally_summary "$SUMM"
[ "$TALLY_RC" -eq 0 ] || die step16_hand_tally "featureCounts disagrees with independent tally on isolated CDS: $SUMM"
vlog step16_hand_tally PASS "isolated-CDS tally exact: $SUMM"
\rm -f primary.sam

# ============ STEP 17 — cluster aggregation + TPM (Check 3) ============
cd "$D/step17"
python3 - "$D/step11/nr_gene_set.faa.clstr" "$D/step16/orf_raw_counts.tsv" <<'PY'
import sys, re, collections
clstr, counts_f = sys.argv[1], sys.argv[2]

member2rep = {}
cur_members, cur_rep = [], None
def flush():
    if cur_rep:
        for m in cur_members: member2rep[m] = cur_rep
for line in open(clstr):
    if line.startswith('>Cluster'):
        flush(); cur_members, cur_rep = [], None; continue
    m = re.search(r'>(.+?)\.\.\.', line)
    if not m: continue
    name = m.group(1); cur_members.append(name)
    if line.rstrip().endswith('*'): cur_rep = name
flush()

length, count = {}, {}
with open(counts_f) as fh:
    for line in fh:
        if line.startswith('#') or line.startswith('Geneid'): continue
        f = line.rstrip('\n').split('\t')
        gid = f[0]; length[gid] = int(f[5]); count[gid] = int(f[6])

rep_counts = collections.Counter()
for gid, c in count.items():
    rep = member2rep.get(gid)
    if rep is None:
        sys.exit(f"ORF {gid} absent from .clstr -- join key broken")
    rep_counts[rep] += c

missing = [r for r in rep_counts if r not in length]
if missing: sys.exit(f"missing gene-length entries for {len(missing)} representatives")

rpk = {r: rep_counts[r] / (length[r] / 1000.0) for r in rep_counts}
scale = sum(rpk.values())
tpm = {r: (rpk[r] / scale * 1e6) if scale > 0 else 0.0 for r in rpk}

with open('cluster_abundance_final.tsv', 'w') as out:
    out.write("cluster_representative\traw_count\trep_length_nt\tTPM\n")
    for r in sorted(rep_counts):
        out.write(f"{r}\t{rep_counts[r]}\t{length[r]}\t{tpm[r]:.6f}\n")

uniq = len(set(round(v, 6) for v in tpm.values()))
tot  = sum(tpm.values())
nz   = sum(1 for v in tpm.values() if v > 0)
print(f"clusters={len(tpm)} unique_tpm={uniq} tpm_sum={tot:.2f} nonzero={nz}")
open('check3_stats.txt','w').write(f"clusters={len(tpm)}\nunique_tpm={uniq}\ntpm_sum={tot:.4f}\nnonzero={nz}\n")
PY

UNIQ=$(grep -oP 'unique_tpm=\K\d+' check3_stats.txt)
TSUM=$(grep -oP 'tpm_sum=\K[0-9.]+' check3_stats.txt)
NZ=$(grep -oP 'nonzero=\K\d+' check3_stats.txt)
mlog step17_unique_tpm "$UNIQ"; mlog step17_tpm_sum "$TSUM"; mlog step17_nonzero_rows "$NZ"
[ "$UNIQ" -gt 1 ] || die check3_unique_tpm "only $UNIQ unique TPM value(s)"
[ "$NZ" -gt 0 ]   || die check3_all_zero "every TPM row is zero"
awk -v s="$TSUM" 'BEGIN{exit !(s>999000 && s<1001000)}' || die check3_tpm_sum "TPM sum=$TSUM not ~1e6"
vlog check3_unique_tpm PASS "$UNIQ unique TPM values"
vlog check3_tpm_sum PASS "sum=$TSUM (~1,000,000)"
vlog check3_nonzero PASS "$NZ non-zero rows; no missing gene lengths"

# ============ Depth-dependent steps: pass = completes without error ============
cd "$D/step21"
$JGI --outputDepth coverage.txt "$D/step15/align_sorted.bam" > "$PROJ/logs/jgi_step1.log" 2>&1 \
  || die step18_jgi "jgi_summarize_bam_contig_depths failed"
vlog step18_depth_table PASS "coverage.txt written"

set +e
$METABAT2 -i "$D/step8/canonical_contigs_final.fa" -a coverage.txt -o bins/bin \
  -m 1500 --seed 42 -t 16 > "$PROJ/logs/metabat2_step1.log" 2>&1
MB_RC=$?
set -e
NBINS=$(ls bins/ 2>/dev/null | wc -l)
mlog step21_metabat2_rc "$MB_RC"; mlog step21_bins "$NBINS"
[ "$MB_RC" -eq 0 ] || die step21_metabat2 "MetaBAT2 exited $MB_RC"
vlog step21_binning PASS "completed rc=0; $NBINS bin(s) (0 expected at dry-run depth)"

cd "$D/step25"
set +e
$GECCO run --genome "$D/step7/canonical_contigs_500bp.fa" -o gecco_out --jobs 8 \
  > "$PROJ/logs/gecco_step1.log" 2>&1
GC_RC=$?
set -e
mlog step25_gecco_rc "$GC_RC"
[ "$GC_RC" -eq 0 ] || die step25_gecco "GECCO exited $GC_RC"
vlog step25_gecco PASS "completed rc=0 on correctly formatted input"

mlog step1d_finished "$(date -u +%FT%TZ)"
echo "[step1d] DONE — all mechanical checks PASS"
