#!/usr/bin/env python3
import sys
def load(p):
    d={}
    for line in open(p):
        f=line.rstrip("\n").split("\t")
        if len(f)<3: continue
        d[f[1]]=(f[0],f[2])
    return d
tg=load(sys.argv[1]); ks=load(sys.argv[2]); ids=set(tg)|set(ks)
print("seqid\tsource\ttaxid\ttargeted_call\tkstd_call")
for i in sorted(ids):
    t=tg.get(i,("U","0")); k=ks.get(i,("U","0"))
    if t[0]=="C" and t[1]!="0": print(f"{i}\ttargeted\t{t[1]}\t{t[1]}\t{k[1]}")
    elif k[0]=="C" and k[1]!="0": print(f"{i}\tk2_standard\t{k[1]}\t{t[1]}\t{k[1]}")
    else: print(f"{i}\tunclassified\t0\t{t[1]}\t{k[1]}")
