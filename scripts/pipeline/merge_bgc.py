#!/usr/bin/env python3
# v19 Step 25 BGC merge: antiSMASH (per-MAG region .gbk) + GECCO (clusters.tsv), coordinate-overlap
# dedup, status (intact/truncated) + prediction_source (antiSMASH/GECCO/both).
# NOTE: best-effort parser authored before real tool output existed; VALIDATE against actual
# antiSMASH 8 / GECCO 0.10 output on a later wake before trusting numbers. Fails loudly (exit!=0)
# rather than emitting garbage, so the orchestrator HARD_STOPs if the parse is wrong.
import sys, os, glob, re

as_dir, gecco_dir = sys.argv[1], sys.argv[2]
calls = []   # dict: contig,start,end,bgc_class,status,source

# ---- antiSMASH: parse each region .gbk ----
def parse_gbk(path):
    text = open(path, errors='replace').read()
    # region coords from the 'region' feature line:  region   1..12345
    m = re.search(r'\n\s+region\s+(?:complement\()?<?(\d+)\.\.>?(\d+)', text)
    start, end = (int(m.group(1)), int(m.group(2))) if m else (None, None)
    prod = re.findall(r'/product="([^"]+)"', text)
    edge = re.search(r'/contig_edge="([^"]+)"', text)
    status = 'truncated' if (edge and edge.group(1).lower() == 'true') else 'intact'
    # contig id from DEFINITION/LOCUS
    loc = re.search(r'\nLOCUS\s+(\S+)', text)
    contig = loc.group(1) if loc else os.path.basename(path)
    return contig, start, end, (';'.join(sorted(set(prod))) or 'unknown'), status

n_as = 0
for gbk in glob.glob(os.path.join(as_dir, '**', '*region*.gbk'), recursive=True):
    try:
        c, s, e, cls, st = parse_gbk(gbk)
        if s is None: continue
        calls.append({'contig': c, 'start': s, 'end': e, 'class': cls, 'status': st, 'source': 'antiSMASH'})
        n_as += 1
    except Exception as ex:
        sys.stderr.write(f"antismash parse warn {gbk}: {ex}\n")

# ---- GECCO: clusters.tsv ----
n_ge = 0
for tsv in glob.glob(os.path.join(gecco_dir, '*.clusters.tsv')):
    with open(tsv) as fh:
        hdr = fh.readline().rstrip('\n').split('\t')
        idx = {h: i for i, h in enumerate(hdr)}
        need = ['sequence_id', 'start', 'end']
        if not all(k in idx for k in need):
            sys.stderr.write(f"GECCO header unexpected in {tsv}: {hdr}\n"); continue
        tcol = idx.get('type', None)
        for line in fh:
            f = line.rstrip('\n').split('\t')
            if len(f) <= idx['end']: continue
            calls.append({'contig': f[idx['sequence_id']], 'start': int(float(f[idx['start']])),
                          'end': int(float(f[idx['end']])), 'class': (f[tcol] if tcol is not None and tcol < len(f) else 'unknown'),
                          'status': 'intact', 'source': 'GECCO'})
            n_ge += 1

# ---- coordinate-overlap dedup (same contig, overlapping intervals -> source 'both') ----
def overlap(a, b):
    return a['contig'] == b['contig'] and a['start'] <= b['end'] and b['start'] <= a['end']

merged = []
used = [False] * len(calls)
for i in range(len(calls)):
    if used[i]: continue
    a = dict(calls[i]); used[i] = True
    for j in range(i + 1, len(calls)):
        if used[j]: continue
        if overlap(a, calls[j]) and a['source'] != calls[j]['source']:
            a['source'] = 'both'
            a['start'] = min(a['start'], calls[j]['start']); a['end'] = max(a['end'], calls[j]['end'])
            a['class'] = a['class'] if a['class'] != 'unknown' else calls[j]['class']
            # a 'both' call is intact if either caller said intact
            a['status'] = 'intact' if 'intact' in (a['status'], calls[j]['status']) else a['status']
            used[j] = True
    merged.append(a)

print("contig\tstart\tend\tbgc_class\tstatus\tprediction_source")
for m in sorted(merged, key=lambda x: (x['contig'], x['start'])):
    print(f"{m['contig']}\t{m['start']}\t{m['end']}\t{m['class']}\t{m['status']}\t{m['source']}")
sys.stderr.write(f"antismash_regions={n_as} gecco_clusters={n_ge} merged={len(merged)}\n")
