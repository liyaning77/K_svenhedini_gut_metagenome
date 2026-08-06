#!/usr/bin/env python3
# READ-ONLY retrospective playback (Work Order §9).
# Validates: "eCAMI only needs to run for sequences with a HMMER hit OR a DIAMOND hit."
# Uses completed Step 12 full results. No new computation over the million-sequence set.
import sys, re, collections

OV   = "/ifs1/User/liyaning/kuanfulong1/production/step12/out/overview.txt"
UNI  = "/ifs1/User/liyaning/kuanfulong1/production/step12/out/uniInput"
ECA  = "/ifs1/User/liyaning/kuanfulong1/production/step12/out/eCAMI.out"

# total sequences eCAMI currently runs over (whole proteome fed to eCAMI)
N_total = sum(1 for l in open(UNI) if l.startswith(">"))

# eCAMI.out genes that actually produced output (for MISSING/FAILED cross-check)
eca_out_genes = set()
with open(ECA) as f:
    next(f, None)
    for line in f:
        g = line.split("\t")[0].split()[0]
        if g: eca_out_genes.add(g)

states = collections.Counter()
lost_genes = []              # eCAMI-only, outside HMMER∪DIAMOND union -> dropped by prefilter
union = 0                    # |HMMER ∪ DIAMOND|  = eCAMI input under prefilter
ge2_total = 0                # genes with #ofTools >= 2 (native ≥2-of-3 set)
ge2_changed = 0
anytool_total = 0           # genes with >=1 tool (overview rows)
anytool_lost = 0
fam_lost = collections.Counter()
FAMRE = re.compile(r'\b(GH|GT|PL|CE|AA|CBM)\d+')

with open(OV) as f:
    header = next(f)
    for line in f:
        c = line.rstrip("\n").split("\t")
        if len(c) < 6: continue
        gene = c[0]
        hmm = c[2] != "-"
        eca = c[3] != "-"
        dia = c[4] != "-"
        ntools = int(c[5])
        anytool_total += 1
        in_union = hmm or dia
        if in_union: union += 1
        if ntools >= 2: ge2_total += 1

        # eCAMI state under the prefilter simulation
        if eca:
            if in_union:
                states["ECAMI_HIT"] += 1                     # retained (gene is in union)
            else:
                states["ECAMI_SKIPPED_BY_PREFILTER"] += 1     # eCAMI-only -> eCAMI would be skipped -> evidence lost
                lost_genes.append(gene)
                anytool_lost += 1
                # would this change a native ≥2-of-3 call? it had ntools==1 (eCAMI only) so no
                if ntools >= 2: ge2_changed += 1
                for m in FAMRE.findall(line): fam_lost[m] += 1
            if gene not in eca_out_genes:
                states["ECAMI_MISSING_OR_FAILED"] += 1
        else:
            if in_union:
                states["ECAMI_RUN_NO_HIT"] += 1               # eCAMI ran (in union) but no hit
            # genes with no tool at all never appear in overview; handled via N_total below

# sequences with NO hit from any tool (eCAMI skipped under prefilter, no output either way)
no_hit = N_total - anytool_total

print("==================== §9 eCAMI-PREFILTER RETROSPECTIVE PLAYBACK (Step 12) ====================")
print(f"total sequences eCAMI ran over (current)      : {N_total:,}")
print(f"overview rows (>=1 tool hit)                  : {anytool_total:,}")
print(f"sequences with NO tool hit                    : {no_hit:,}")
print()
print(f"|HMMER ∪ DIAMOND| = eCAMI input under prefilter: {union:,}")
print(f"projected eCAMI reduction                     : {100*(1-union/N_total):.2f}%  "
      f"({N_total:,} -> {union:,})")
print()
print("---- four explicit eCAMI states ----")
for k in ["ECAMI_HIT","ECAMI_RUN_NO_HIT","ECAMI_SKIPPED_BY_PREFILTER","ECAMI_MISSING_OR_FAILED"]:
    print(f"  {k:32s}: {states[k]:,}")
print()
print("---- CONCORDANCE ----")
print(f"native ≥2-of-3 CAZyme/CGC calls (#ofTools>=2) : {ge2_total:,}")
print(f"  of those CHANGED by prefilter              : {ge2_changed:,}")
ge2_conc = 100.0 if ge2_total==0 else 100*(ge2_total-ge2_changed)/ge2_total
print(f"  ≥2-of-3 concordance                        : {ge2_conc:.4f}%")
print()
print(f"'any-tool' overview calls (#ofTools>=1)       : {anytool_total:,}")
print(f"  LOST by prefilter (eCAMI-only genes)       : {anytool_lost:,}")
at_conc = 100.0 if anytool_total==0 else 100*(anytool_total-anytool_lost)/anytool_total
print(f"  any-tool concordance                       : {at_conc:.4f}%")
print()
print(f"affected sequences (eCAMI-only outside union) : {anytool_lost:,}")
print("affected CAZy classes (family-token counts among lost genes):")
for fam, n in sorted(fam_lost.items(), key=lambda x:-x[1]):
    print(f"    {fam:6s}: {n:,}")

# write the lost-gene list as evidence (read-only artifact in isolated dir)
with open("/ifs1/User/liyaning/kuanfulong1/audit_v19.1/evidence/ecami_only_lost_genes.txt","w") as o:
    for g in lost_genes: o.write(g+"\n")
print(f"\nlost-gene list -> audit_v19.1/evidence/ecami_only_lost_genes.txt ({len(lost_genes):,} genes)")
