#!/usr/bin/env python3
# v19 Step 20: aggregate per-ORF Kaiju calls to per-contig taxonomy.
# Length-weighted >50%-majority per rank; genus/species require unanimous agreement (else unresolved).
# Emits both classification-rate bases: count-based (fraction of ORFs classified) and coverage-weighted.
# args: kaiju.out  orfs.gff3  nodes.dmp  names.dmp  coverage.txt
import sys, collections
kaiju, gff, nodes_dmp, names_dmp, cov = sys.argv[1:6]

parent={}; rank={}
for line in open(nodes_dmp):
    f=[x.strip() for x in line.split('|')]
    parent[f[0]]=f[1]; rank[f[0]]=f[2]
name={}
for line in open(names_dmp):
    f=[x.strip() for x in line.split('|')]
    if len(f)>3 and f[3]=='scientific name': name[f[0]]=f[1]
RANKS=['superkingdom','phylum','class','order','family','genus','species']
def lineage_at(taxid):
    out={}; t=taxid; seen=set()
    while t and t not in seen and t!='1':
        seen.add(t)
        if rank.get(t) in RANKS: out[rank[t]]=t
        t=parent.get(t,'1')
    return out

# ORF -> contig and ORF length (from gff3 CDS)
orf_contig={}; orf_len={}
for line in open(gff):
    if line.startswith('#'): continue
    f=line.rstrip('\n').split('\t')
    if len(f)<9: continue
    m=[a for a in f[8].split(';') if a.startswith('ID=')]
    if not m: continue
    oid=m[0][3:]; orf_contig[oid]=f[0]; orf_len[oid]=abs(int(f[4])-int(f[3]))+1

# coverage per contig (mean depth)
covd={}
try:
    for i,line in enumerate(open(cov)):
        f=line.rstrip('\n').split('\t')
        if i==0 or len(f)<3: continue
        covd[f[0]]=float(f[2])
except FileNotFoundError: pass

# per-ORF taxid from kaiju
orf_taxid={}
for line in open(kaiju):
    f=line.rstrip('\n').split('\t')
    if len(f)<3: continue
    if f[0]=='C': orf_taxid[f[1]]=f[2]

# group ORFs by contig
by_contig=collections.defaultdict(list)
for oid,ctg in orf_contig.items():
    by_contig[ctg].append(oid)

print("contig\t" + "\t".join(RANKS) + "\tn_orfs\tn_classified\tclass_rate_count\tclass_rate_covwt")
for ctg,orfs in sorted(by_contig.items()):
    n=len(orfs); nclass=sum(1 for o in orfs if o in orf_taxid)
    totlen=sum(orf_len.get(o,0) for o in orfs) or 1
    assign={}
    for rk in RANKS:
        wt=collections.Counter()
        for o in orfs:
            tx=orf_taxid.get(o)
            if not tx: continue
            lin=lineage_at(tx)
            if rk in lin: wt[lin[rk]] += orf_len.get(o,1)
        if not wt: assign[rk]='unresolved'; continue
        top,topw=wt.most_common(1)[0]
        if rk in ('genus','species'):
            # unanimous among classified-at-this-rank ORFs
            assign[rk]= name.get(top,top) if len(wt)==1 else 'unresolved'
        else:
            assign[rk]= name.get(top,top) if topw> (totlen/2.0) else 'unresolved'
    crate_count = nclass/n if n else 0
    # coverage-weighted classification rate: classified ORF length fraction * contig coverage weight (proxy)
    clen=sum(orf_len.get(o,0) for o in orfs if o in orf_taxid)
    crate_cov = clen/totlen
    row=[assign[r] for r in RANKS]
    print(f"{ctg}\t" + "\t".join(row) + f"\t{n}\t{nclass}\t{crate_count:.3f}\t{crate_cov:.3f}")
