#!/usr/bin/env python3
# v19.1 integrity + four-state gate. Exit 0 = PASS (safe to checkpoint); non-zero = BLOCKER.
import sys, json
W=sys.argv[1].rstrip("/")+"/"
def genes_col(p,idx,hdr=True):
    s=set(); f=open(p)
    if hdr: next(f,None)
    for l in f:
        c=l.rstrip("\n").split("\t")
        if len(c)>idx and c[idx]: s.add(c[idx].split()[0])
    return s
H=genes_col(W+"hmmer.out",2); D=genes_col(W+"diamond.out",0); E=genes_col(W+"eCAMI.out",0)
union=set(l.strip() for l in open(W+"union.ids") if l.strip())
total=sum(1 for l in open(W+"uniInput") if l.startswith(">"))

# four states
ECAMI_HIT = len(E & union)
ECAMI_RUN_NO_HIT = len(union - E)
ECAMI_SKIPPED = total - len(union)
# MISSING/FAILED: eCAMI hit genes not in union (should be impossible: eCAMI only saw union.faa),
# or union genes we intended to run but that never reached eCAMI input.
union_faa=set(l[1:].split()[0] for l in open(W+"union.faa") if l.startswith(">"))
ECAMI_MISSING = len((union - union_faa)) + len(E - union_faa)

fails=[]
if E - union:            fails.append(f"eCAMI produced {len(E-union)} genes outside union (unexpected)")
if union - union_faa:    fails.append(f"{len(union-union_faa)} union genes missing from union.faa (extraction)")
if ECAMI_MISSING != 0:   fails.append(f"ECAMI_MISSING_OR_FAILED={ECAMI_MISSING} (must be 0)")
# consensus self-consistency
ge2=set(g for g in (H|D|E) if (int(g in H)+int(g in D)+int(g in E))>=2)
import os
cat=set(l.split("\t")[0] for i,l in enumerate(open(W+"cazyme_ge2_catalogue.tsv")) if i>0)
if ge2 != cat: fails.append(f">=2-of-3 catalogue mismatch: computed {len(ge2)} vs file {len(cat)}")

res=dict(total_orfs=total, union=len(union), HMMER=len(H), DIAMOND=len(D), eCAMI_union=len(E),
         ECAMI_HIT=ECAMI_HIT, ECAMI_RUN_NO_HIT=ECAMI_RUN_NO_HIT,
         ECAMI_SKIPPED_BY_PREFILTER=ECAMI_SKIPPED, ECAMI_MISSING_OR_FAILED=ECAMI_MISSING,
         ge2_cazyme=len(ge2), reduction_pct=round(100*(1-len(union)/total),2), fails=fails)
json.dump(res, open(W+"four_state.json","w"), indent=2)
print(json.dumps(res, indent=2))
if fails:
    print("GATE: FAIL"); sys.exit(1)
print("GATE: PASS")
