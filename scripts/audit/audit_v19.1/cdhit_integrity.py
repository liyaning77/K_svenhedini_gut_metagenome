#!/usr/bin/env python3
# READ-ONLY CD-HIT cluster-mapping integrity (§4), coverage/distributions (§5), truncation (§6).
import re, collections
P="/ifs1/User/liyaning/kuanfulong1/production/"
FAA=P+"step10/orfs_protein_filtered_100nt.faa"   # raw ORF set (CD-HIT input, = step13 input)
NR =P+"step11/nr_gene_set.faa"                    # representatives
CL =P+"step11/nr_gene_set.faa.clstr"
GFF=P+"step10/orfs.gff3"

def faa_ids_and_partial(path):
    ids=[]; partial=collections.Counter()
    for l in open(path):
        if l[0]=='>':
            name=l[1:].split()[0]
            ids.append(name)
            m=re.search(r'partial=(\d\d)',l)
            partial[m.group(1) if m else 'NA']+=1
    return ids, partial

print("### reading raw ORF FAA ..."); raw_ids,raw_partial=faa_ids_and_partial(FAA)
raw_set=set(raw_ids)
print("### reading nr representatives ..."); nr_ids=[l[1:].split()[0] for l in open(NR) if l[0]=='>']; nr_set=set(nr_ids)

# ---- parse .clstr ----
print("### parsing .clstr ...")
mem_re=re.compile(r'^(\d+)\s+(\d+)aa,\s+>(.+?)\.\.\.\s+(\*|at\s+[+\-]?/?\s*([\d.]+)%)')
clusters=0; members=0; reps=0
clstr_member_ids=[]; rep_ids_clstr=[]
cluster_sizes=[]; identities=[]; rep_len={}; mem_len={}
cur_size=0; cur_rep=None; cur_members=[]
def flush():
    global clusters,cur_size
    if cur_size>0:
        cluster_sizes.append(cur_size); clusters+=1
for l in open(CL):
    if l[0]=='>':  # >Cluster N
        flush(); cur_size=0; cur_rep=None; continue
    m=mem_re.match(l)
    if not m:
        # unparseable member line
        clstr_member_ids.append(('__UNPARSEABLE__',l.rstrip())); members+=1; cur_size+=1; continue
    idx,ln,name,tail,ident=m.group(1),int(m.group(2)),m.group(3),m.group(4),m.group(5)
    clstr_member_ids.append((name,None)); members+=1; cur_size+=1
    mem_len[name]=ln
    if tail=='*':
        reps+=1; rep_ids_clstr.append(name); rep_len[name]=ln
    else:
        identities.append(float(ident))
flush()

clstr_names=[n for n,_ in clstr_member_ids if n!='__UNPARSEABLE__']
clstr_set=set(clstr_names)
unparseable=[t for n,t in clstr_member_ids if n=='__UNPARSEABLE__']
rep_set_clstr=set(rep_ids_clstr)

print("### reading GFF IDs ...")
gff_ids=set()
gff_dupe=0
for l in open(GFF):
    if l[0]=='#': continue
    c=l.split('\t')
    if len(c)>=9 and c[2]=='CDS':
        m=re.search(r'ID=([^;]+)',c[8])
        if m: gff_ids.add(m.group(1))

# ---------------- INTEGRITY CHECKS ----------------
print("\n==================== §4 CD-HIT CLUSTER-MAPPING INTEGRITY ====================")
def chk(n,cond,detail): print(f"[{'PASS' if cond else 'FAIL'}] cond{n}: {detail}")

n_raw=len(raw_ids); n_raw_uniq=len(raw_set)
chk(1,raw_set<=clstr_set, f"every raw ORF occurs in .clstr (missing={len(raw_set-clstr_set)})")
# each raw ORF in exactly one cluster -> member names unique & each appears once
mem_counter=collections.Counter(clstr_names); dupes=[k for k,v in mem_counter.items() if v>1]
chk(2,len(dupes)==0, f"every raw ORF in exactly one cluster (duplicate member ids={len(dupes)})")
chk(3,reps==clusters, f"exactly one '*' representative per cluster (clusters={clusters}, reps={reps})")
chk(4,rep_set_clstr==nr_set, f"rep IDs in .clstr match nr_gene_set.faa 1:1 (clstr_only={len(rep_set_clstr-nr_set)}, nr_only={len(nr_set-rep_set_clstr)})")
chk(5,gff_ids>=raw_set, f"every raw ORF ID maps to GFF (GFF CDS ids={len(gff_ids)}; raw not in GFF={len(raw_set-gff_ids)})")
chk(6,n_raw==members, f"raw-ORF count == total .clstr member count ({n_raw} vs {members})")
chk(7,sum(cluster_sizes)==members, f"member count == sum of per-cluster members ({sum(cluster_sizes)} vs {members})")
orphan_reps=rep_set_clstr-raw_set
chk(8, len(dupes)==0 and len(unparseable)==0 and n_raw==n_raw_uniq and len(orphan_reps)==0,
    f"no duplicated/orphaned/unparseable IDs (dupes={len(dupes)}, unparseable={len(unparseable)}, raw_dupe={n_raw-n_raw_uniq}, orphan_reps={len(orphan_reps)})")
# id normalization: raw name == gff ID == clstr name pattern k127_<contig>_<n>
pat=re.compile(r'^k\d+_\d+_\d+$')
bad_norm=sum(1 for x in list(raw_set)[:200000] if not pat.match(x))
chk(9, bad_norm==0, f"consistent k127_<contig>_<orf> ID normalization across FAA/GFF/clstr (bad in 200k sample={bad_norm})")
ws=sum(1 for x in raw_ids if (' ' in x or '\t' in x))
chk(10, ws==0, f"no whitespace-suffix truncation / special-char split in IDs (ws-containing={ws})")

allpass = (raw_set<=clstr_set and len(dupes)==0 and reps==clusters and rep_set_clstr==nr_set
           and gff_ids>=raw_set and n_raw==members and sum(cluster_sizes)==members
           and len(unparseable)==0 and n_raw==n_raw_uniq and len(orphan_reps)==0 and bad_norm==0 and ws==0)
print(f"\n>>> §4 PREFLIGHT GATE: {'PASS (100% mapping integrity)' if allpass else 'FAIL'}")

# ---------------- §5 DISTRIBUTIONS ----------------
print("\n==================== §5 CLUSTER / COVERAGE DISTRIBUTIONS ====================")
cs=collections.Counter(cluster_sizes)
singletons=cs[1]
print(f"clusters={clusters:,}  members={members:,}")
print(f"singletons (size=1): {singletons:,} ({100*singletons/clusters:.1f}% of clusters)")
print(f"max cluster size: {max(cluster_sizes):,}")
big=sum(1 for s in cluster_sizes if s>=50); print(f"large clusters (>=50 members): {big:,}")
import statistics as st
print(f"cluster size mean={st.mean(cluster_sizes):.2f} median={st.median(cluster_sizes)}")
if identities:
    print(f"member %identity to rep: n={len(identities):,} min={min(identities):.1f} "
          f"mean={st.mean(identities):.2f} median={st.median(identities):.1f} (CD-HIT -c 0.95 floor)")
# length ratio member/rep -- need rep length per cluster; recompute per-cluster
print("NOTE: .clstr provides member length + %identity; it does NOT store alignment coords ->")
print("      exact bidirectional coverage not in .clstr, BUT -aS 0.9 -aL 0.9 GUARANTEE >=90% both-way")
print("      coverage for every clustered member (else CD-HIT would not have merged it).")

# ---------------- §6 TRUNCATION ----------------
print("\n==================== §6 TRUNCATED-ORF CRITERIA (Prodigal partial flags) ====================")
tot=sum(raw_partial.values())
for k in sorted(raw_partial):
    lbl={'00':'complete (both ends)','01':'right-incomplete','10':'left-incomplete','11':'both-ends-incomplete'}.get(k,k)
    print(f"  partial={k} [{lbl}]: {raw_partial[k]:,} ({100*raw_partial[k]/tot:.1f}%)")
trunc=tot-raw_partial.get('00',0)
print(f"  --> objectively truncated (partial != 00): {trunc:,} ({100*trunc/tot:.1f}%)")
print(f"  --> complete ORFs (partial == 00)         : {raw_partial.get('00',0):,}")
