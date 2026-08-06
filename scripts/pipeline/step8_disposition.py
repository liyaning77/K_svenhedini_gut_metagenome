#!/usr/bin/env python3
# v19 Step 8 contig disposition. Reads merged precedence calls, maps taxid->lineage via NCBI dump,
# applies the v19 classification table, writes canonical_contigs_final.fa + removed/flagged sets +
# a top-5-10 metazoan/arthropod spot-check file (deferred human review) + an anomaly flag.
import sys, os
merged, nodes_dmp, names_dmp, contigs_fa, outdir = sys.argv[1:6]

# ---- taxonomy
parent = {}; rank = {}
for line in open(nodes_dmp):
    f = [x.strip() for x in line.split('|')]
    parent[f[0]] = f[1]; rank[f[0]] = f[2]
name = {}
for line in open(names_dmp):
    f = [x.strip() for x in line.split('|')]
    if len(f) > 3 and f[3] == 'scientific name':
        name[f[0]] = f[1]

def lineage(t):
    seen = set(); out = []
    while t and t not in seen and t != '1':
        seen.add(t); out.append(t)
        t = parent.get(t, '1')
    return out

# key clade taxids
HUMAN='9606'; METAZOA='33208'; FUNGI='4751'; VIRIDIPLANTAE='33090'
BACTERIA='2'; ARCHAEA='2157'; VIRUSES='10239'; PHIX='2886930'; ARTHROPODA='6656'

def categorize(taxid):
    if taxid == '0' or taxid == '' or taxid not in parent and taxid != '0':
        # unknown taxid -> treat as unclassified
        if taxid not in parent: return 'Unclassified'
    lin = set(lineage(taxid))
    if PHIX in lin: return 'PhiX'
    if HUMAN == taxid or HUMAN in lin: return 'Human'
    if METAZOA in lin: return 'Metazoa'      # includes Arthropoda
    if FUNGI in lin: return 'Fungi'
    if VIRIDIPLANTAE in lin: return 'Plantae'
    if BACTERIA in lin or ARCHAEA in lin: return 'Bacteria_Archaea'
    if VIRUSES in lin: return 'Viruses'
    return 'Unclassified'

DISPOSITION = {
    'Human':'REMOVED','PhiX':'REMOVED','Metazoa':'REMOVED',
    'Fungi':'EXCLUDED','Plantae':'EXCLUDED',
    'Protozoa':'RETAINED','Bacteria_Archaea':'RETAINED','Viruses':'RETAINED','Unclassified':'RETAINED',
}

# ---- read merged calls
call = {}
with open(merged) as fh:
    header = fh.readline()
    for line in fh:
        f = line.rstrip('\n').split('\t')
        if len(f) < 3: continue
        call[f[0]] = f[2]   # seqid -> taxid

# ---- contig lengths
length = {}
sid = None; L = 0
def flush():
    global sid, L
    if sid is not None: length[sid] = L
for line in open(contigs_fa):
    if line.startswith('>'):
        flush(); sid = line[1:].split()[0]; L = 0
    else:
        L += len(line.strip())
flush()

# ---- categorize every contig (contigs with no call = Unclassified)
import collections
cat_of = {}; cnt = collections.Counter(); disp_len = collections.Counter()
for sid in length:
    taxid = call.get(sid, '0')
    c = categorize(taxid)
    cat_of[sid] = c
    cnt[c] += 1
    disp_len[DISPOSITION[c]] += length[sid]

retained = {s for s,c in cat_of.items() if DISPOSITION[c]=='RETAINED'}
removed_flagged = {s:c for s,c in cat_of.items() if DISPOSITION[c] in ('REMOVED','EXCLUDED')}

# ---- write canonical_contigs_final.fa (retained) + removed_or_flagged_eukaryotic_contigs.fa
def stream_write():
    keep = open(os.path.join(outdir,'canonical_contigs_final.fa'),'w')
    rej  = open(os.path.join(outdir,'removed_or_flagged_eukaryotic_contigs.fa'),'w')
    w = None
    for line in open(contigs_fa):
        if line.startswith('>'):
            s = line[1:].split()[0]
            w = keep if s in retained else rej
        w.write(line)
    keep.close(); rej.close()
stream_write()

with open(os.path.join(outdir,'removed_or_flagged_eukaryotic_contigs.tsv'),'w') as t:
    t.write("contig\tcategory\tdisposition\ttaxid\ttaxon\tlength_bp\n")
    for s,c in sorted(removed_flagged.items(), key=lambda x:-length[x[0]]):
        tx = call.get(s,'0'); t.write(f"{s}\t{c}\t{DISPOSITION[c]}\t{tx}\t{name.get(tx,'NA')}\t{length[s]}\n")

# ---- Step 8 spot-check file: top 10 longest Metazoa/Arthropoda contigs (DEFERRED human review).
# v19 mandates a manual spot-check of the 5-10 longest. The automated removal is deterministic and
# proceeds; this file is the evidence the user reviews at RUN_COMPLETE_PENDING_USER_REVIEW.
# NOTE: short metazoan contigs are normal host fragments and are NOT anomalies. We flag only the
# genuinely review-worthy case: an unusually LONG metazoan-called contig (>50kb) — bacterial-scale
# length on a metazoan call can indicate a chimeric/misclassified contig worth a human look.
meta = sorted([s for s,c in cat_of.items() if c=='Metazoa'], key=lambda s:-length[s])[:10]
review_worthy = 0
with open(os.path.join(outdir,'step8_metazoan_spotcheck.tsv'),'w') as sc:
    sc.write("rank\tcontig\tlength_bp\ttaxid\ttaxon\tis_arthropoda\treview_note\n")
    for i,s in enumerate(meta,1):
        tx = call.get(s,'0'); lin = set(lineage(tx))
        is_arth = 'YES' if ARTHROPODA in lin else 'no'
        note = 'long_metazoan_contig_review' if length[s] > 50000 else ''
        if note: review_worthy += 1
        sc.write(f"{i}\t{s}\t{length[s]}\t{tx}\t{name.get(tx,'NA')}\t{is_arth}\t{note}\n")

# ---- summary (to stdout, captured by orchestrator)
print("category\tcontigs\tdisposition")
for c in ['Human','PhiX','Metazoa','Fungi','Plantae','Protozoa','Bacteria_Archaea','Viruses','Unclassified']:
    print(f"{c}\t{cnt.get(c,0)}\t{DISPOSITION.get(c,'?')}")
print(f"RETAINED_total_contigs\t{len(retained)}\t-")
print(f"REMOVED_EXCLUDED_total_contigs\t{len(removed_flagged)}\t-")
print(f"retained_length_bp\t{disp_len['RETAINED']}\t-")
print(f"metazoan_spotcheck_review_worthy\t{review_worthy}\t-")
# Do NOT gate the pipeline on the spot-check: removal is deterministic; human review is deferred to
# RUN_COMPLETE_PENDING_USER_REVIEW. review_worthy>0 is surfaced in the summary, not a HARD_STOP.
sys.exit(0)
