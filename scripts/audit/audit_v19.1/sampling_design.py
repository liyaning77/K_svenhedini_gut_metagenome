#!/usr/bin/env python3
# §8 Stratified sampling DESIGN + candidate list (DESIGN ONLY — no validation launched).
# Draws a launch-ready pilot cohort for the eCAMI-prefilter validation from the COMPLETED Step 12
# results (only fully-annotated set available while Step 13 HMMER is still running).
import random, re, collections
SEED=1337; random.seed(SEED)
P="/ifs1/User/liyaning/kuanfulong1/production/step12/out/"
OV=P+"overview.txt"; UNI=P+"uniInput"
OUT="/ifs1/User/liyaning/kuanfulong1/audit_v19.1/pilot_candidate_list.tsv"

# per-gene truncation + length from uniInput headers
meta={}
for l in open(UNI):
    if l[0]=='>':
        name=l[1:].split()[0]
        m=re.search(r'partial=(\d\d)',l)
        meta[name]=('complete' if (m and m.group(1)=='00') else 'truncated')

FAMRE=re.compile(r'\b(GH|GT|PL|CE|AA|CBM)\d+')
genes={}   # gene -> dict
for l in open(OV):
    if l.startswith("Gene ID"): continue
    c=l.rstrip("\n").split("\t")
    if len(c)<6: continue
    g=c[0]; h=c[2]!="-"; e=c[3]!="-"; d=c[4]!="-"; nt=int(c[5])
    fams=set(FAMRE.findall(l))
    # multidomain if HMMER column lists >1 domain (has '+') or >1 distinct family
    multidom = ('+' in c[2]) or (len(fams)>1)
    in_union = h or d
    if e and in_union:        state="ECAMI_HIT"
    elif e and not in_union:  state="ECAMI_SKIPPED_BY_PREFILTER"   # <- the one risk mode
    elif in_union and not e:  state="ECAMI_RUN_NO_HIT"
    else:                     state="OTHER"
    genes[g]=dict(state=state, trunc=meta.get(g,'unknown'), fams=fams,
                  multidom=multidom, nt=nt, ge2=(nt>=2))

# ---- strata definitions ----
def frameA(g,r): return f"A:{r['state']}|{r['trunc']}"                 # eCAMI-state x truncation
def frameB(g,r): return [f"B:{f}" for f in r['fams']]                  # CAZy family (multi-membership)
def frameC(g,r):                                                       # interaction-risk stress cohort
    tags=[]
    if r['state']=="ECAMI_SKIPPED_BY_PREFILTER" and r['multidom']: tags.append("C:eCAMIonly_x_multidomain")
    if r['state']=="ECAMI_SKIPPED_BY_PREFILTER" and r['trunc']=='truncated': tags.append("C:eCAMIonly_x_truncated")
    if r['multidom'] and ({'PL','AA'} & r['fams']): tags.append("C:multidomain_x_rareFamily")
    return tags

# population counts per stratum
popA=collections.Counter(); popB=collections.Counter(); popC=collections.Counter()
membersA=collections.defaultdict(list); membersB=collections.defaultdict(list); membersC=collections.defaultdict(list)
for g,r in genes.items():
    a=frameA(g,r); popA[a]+=1; membersA[a].append(g)
    for b in frameB(g,r): popB[b]+=1; membersB[b].append(g)
    for c in frameC(g,r): popC[c]+=1; membersC[c].append(g)

# quotas: A ~ up to 25/stratum, B ~ up to 30/family, C ~ up to 20/cohort ; total target 300-500
def draw(members, pop, cap, frame):
    picks={}
    for st,ids in members.items():
        n=min(cap,len(ids)); sel=random.sample(ids,n)
        for g in sel:
            picks.setdefault(g,dict(sources=[],strata=[]))
            picks[g]['sources'].append(frame); picks[g]['strata'].append(st)
            picks[g]['_ip']=picks[g].get('_ip',[])+[ (st,n,pop[st]) ]
    return picks

pa=draw(membersA,popA,25,"frameA")
pb=draw(membersB,popB,30,"frameB")
pc=draw(membersC,popC,20,"frameC_interaction")

# dedup: union of selected genes; a gene keeps ALL its sources/strata; interaction cohort flagged
allsel={}
for src in (pa,pb,pc):
    for g,info in src.items():
        d=allsel.setdefault(g,dict(sources=[],strata=[],ip=[]))
        d['sources']+=info['sources']; d['strata']+=info['strata']; d['ip']+=info['_ip']

rows=[]
for g,d in allsel.items():
    r=genes[g]
    # inclusion prob = 1-(prod(1-n/N)) across strata it was drawn in; weight = 1/ip
    prob=1.0
    for st,n,N in d['ip']: prob*= (1 - n/N) if N>0 else 1
    ip=1-prob; w=1.0/ip if ip>0 else 0
    interaction = any(s.startswith("frameC") for s in d['sources'])
    rows.append((g, ";".join(sorted(set(d['sources']))), "|".join(sorted(set(d['strata']))),
                 r['state'], r['trunc'], "multidomain" if r['multidom'] else "single",
                 ";".join(sorted(r['fams'])) or "-", r['nt'],
                 f"{ip:.4f}", f"{w:.2f}", "INTERACTION_EXCLUDE_FROM_WEIGHTED_AGG" if interaction else "population"))

rows.sort(key=lambda x:(x[10],x[3]))
with open(OUT,"w") as o:
    o.write("sample_id\tgene_id\tframes\tstrata\tecami_state\ttruncation\tdomain_arch\tcazy_families\tn_tools\tinclusion_prob\tanalysis_weight\tcohort_role\n")
    for i,rw in enumerate(rows,1):
        o.write(f"PILOT{i:04d}\t"+"\t".join(map(str,rw))+"\n")

print(f"seed={SEED}")
print(f"total unique pilot candidates: {len(rows)}")
print(f"  interaction-risk (excluded from weighted agg): {sum(1 for r in rows if r[10].startswith('INTER'))}")
print(f"  population (weighted): {sum(1 for r in rows if r[10]=='population')}")
print("frameA strata (eCAMI-state x truncation) pop counts:")
for st in sorted(popA): print(f"    {st:48s} pop={popA[st]:,}")
print("frameB CAZy-family pop counts:")
for st in sorted(popB): print(f"    {st:12s} pop={popB[st]:,}")
print("frameC interaction cohorts pop counts:")
for st in sorted(popC): print(f"    {st:36s} pop={popC[st]:,}")
print(f"\ncandidate list -> {OUT}")
