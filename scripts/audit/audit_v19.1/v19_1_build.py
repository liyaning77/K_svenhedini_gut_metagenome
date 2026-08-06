#!/usr/bin/env python3
# Production v19.1 reconstruction. Given a workdir with uniInput + hmmer.out + diamond.out +
# eCAMI.out(union) + tf-1/tf-2/stp/tp.out and a --cluster GFF, faithfully rebuild run_dbcan's
# overview + CGC using the union-prefiltered eCAMI, and emit the frozen >=2-of-3 catalogue + 4-state.
import sys, os, json, re, collections
from dbcan.utils.CGCFinder import cgc_finder
from dbcan.utils.simplify_cgc import simplify_output

W=sys.argv[1].rstrip("/")+"/"; GFF=sys.argv[2]
def rd(p): return open(W+p).read().splitlines()

# ---------- parse per-tool ----------
dia_genes=[]; diamond_fams={}
L=rd("diamond.out")
for i in range(1,len(L)):
    r=L[i].split("\t"); dia_genes.append(r[0]); diamond_fams[r[0]]=r[1].strip("|").split("|")[1:]
hmm_genes=[]; hmmer_fams={}
L=rd("hmmer.out")
for i in range(1,len(L)):
    r=L[i].split("\t"); g=r[2]; hmm_genes.append(g)
    fam=r[0].split(".")[0]+"("+r[7]+"-"+r[8]+")"
    hmmer_fams.setdefault(g,[]).append(fam)
eca_genes=[]; eCAMI_fams={}
L=rd("eCAMI.out")
for i in range(1,len(L)):
    r=L[i].split("\t"); fid=r[0].split(' ')[0] if ' ' in r[0] else r[0]
    subfam=r[2].split('|'); fam=r[1].split(':')
    ec=[n.split(":")[0] for n in subfam if '.' in n]
    eca_genes.append(fid)
    d=eCAMI_fams.setdefault(fid,{"fam_name":[],"ec_num":[]}); d["fam_name"].append(fam[0]); d["ec_num"]=ec

def uniq(seq):
    s=set(); return [x for x in seq if not (x in s or s.add(x))]
hset=set(hmm_genes); dset=set(dia_genes); eset=set(eca_genes)

# ---------- overview.txt (faithful to run_dbcan L586-632) ----------
all_genes=uniq(hmm_genes+eca_genes+dia_genes)
ge2=0; anytool=0; classcount=collections.Counter(); FAMRE=re.compile(r'\b(GH|GT|PL|CE|AA|CBM)\d+')
with open(W+"overview.txt","w") as fp:
    fp.write("Gene ID\tEC#\tHMMER\teCAMI\tDIAMOND\t#ofTools\n")
    for gene in all_genes:
        csv=[gene]; nt=0
        if gene in eset and eCAMI_fams[gene]["ec_num"]: csv.append("|".join(eCAMI_fams[gene]["ec_num"]))
        else: csv.append("-")
        if gene in hset: nt+=1; csv.append("+".join(hmmer_fams[gene]))
        else: csv.append("-")
        if gene in eset: nt+=1; csv.append("+".join(eCAMI_fams[gene]["fam_name"]))
        else: csv.append("-")
        if gene in dset: nt+=1; csv.append("+".join(diamond_fams[gene]))
        else: csv.append("-")
        csv.append(str(nt)); line="\t".join(csv)
        fp.write(line+"\n"); anytool+=1
        if nt>=2:
            ge2+=1
            for m in FAMRE.findall(line): classcount[m]+=1   # m is the class group (GH..CBM); no [:2] truncation

# ---------- frozen >=2-of-3 catalogue ----------
with open(W+"cazyme_ge2_catalogue.tsv","w") as o:
    o.write("Gene ID\tHMMER\teCAMI\tDIAMOND\t#ofTools\n")
    for gene in all_genes:
        nt=int(gene in hset)+int(gene in eset)+int(gene in dset)
        if nt>=2:
            o.write("\t".join([gene,
                "+".join(hmmer_fams.get(gene,["-"])) if gene in hset else "-",
                "+".join(eCAMI_fams[gene]["fam_name"]) if gene in eset else "-",
                "+".join(diamond_fams.get(gene,["-"])) if gene in dset else "-",
                str(nt)])+"\n")

# ---------- CGC (>=2-of-3 cazyme, faithful L298-452) ----------
tf=set(); tp=set(); stp=set(); tf_genes={}; tp_genes={}; stp_genes={}
for fn,pre,col in [("tf-1.out","DBD-Pfam|",2),("tf-2.out","DBD-SUPERFAMILY|",2)]:
    for line in open(W+fn):
        r=line.rstrip().split('\t'); tf.add(r[2]); v=pre+r[0]
        tf_genes[r[2]]=(tf_genes[r[2]]+","+v) if r[2] in tf_genes else v
for line in open(W+"tp.out"):
    r=line.rstrip().split('\t'); tp.add(r[0])
    tp_genes[r[0]]=(tp_genes[r[0]]+","+r[1]) if r[0] in tp_genes else r[1]
for line in open(W+"stp.out"):
    r=line.rstrip().split('\t'); stp.add(r[2]); v="STP|"+r[0]
    stp_genes[r[2]]=(stp_genes[r[2]]+","+v) if r[2] in stp_genes else v
# build cazyme_genes precisely from raw tool family sets used by CGC (L303-333)
cazyme_genes={}
for i in range(1,len(rd("diamond.out"))):
    r=rd("diamond.out")[i].split("\t"); cazyme_genes.setdefault(r[0],set()).update(set(r[1].strip("|").split("|")[1:]))
for i in range(1,len(rd("hmmer.out"))):
    r=rd("hmmer.out")[i].split("\t"); cazyme_genes.setdefault(r[2],set()).add(r[0].split(".hmm")[0])
for i in range(1,len(rd("eCAMI.out"))):
    r=rd("eCAMI.out")[i].split("\t"); fid=r[0].split(' ')[0] if ' ' in r[0] else r[0]
    cazyme_genes.setdefault(fid,set()).add(r[1].split(':')[0])
cazyme = hset.intersection(eset).union(hset.intersection(dset), dset.intersection(eset))
cgc_gff=W+"cgc.gff"
with open(GFF) as f, open(cgc_gff,"w") as out:
    for line in f:
        if line.startswith("#"): continue
        row=line.rstrip().split("\t")
        if len(row)<9 or row[2]!="CDS": continue
        notes={}
        for x in row[8].strip().rstrip(";").split(";"):
            t=x.split("=")
            if len(t)>=2: notes[t[0]]=t[1]
        if "ID" not in notes: continue
        gene=notes["ID"]
        if gene in cazyme: row[2]="CAZyme"; row[8]="DB="+"|".join(cazyme_genes[gene])
        elif gene in tf:  row[2]="TF";  row[8]="DB="+tf_genes[gene]
        elif gene in tp:  row[2]="TC";  row[8]="DB="+tp_genes[gene]
        elif gene in stp: row[2]="STP"; row[8]="DB="+stp_genes[gene]
        else: row[8]=""
        row[8]+=";ID="+gene
        out.write("\t".join(row)+"\n")
cgc_finder(cgc_gff, 2, 'tp', W+"cgc.out")
try: simplify_output(W+"cgc.out")
except Exception as e: print("simplify_cgc warn:",e)

summary=dict(overview_rows=anytool, ge2_cazyme=ge2, cgc_count=sum(1 for l in open(W+"cgc.out") if l.strip()=="+++++"),
             hmmer=len(hset), diamond=len(dset), ecami_union=len(eset),
             cazyme_consensus=len(cazyme), tf=len(tf), tc=len(tp), stp=len(stp),
             class_counts=dict(classcount))
json.dump(summary, open(W+"v19_1_summary.json","w"), indent=2)
print(json.dumps(summary, indent=2))
