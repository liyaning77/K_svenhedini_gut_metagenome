#!/usr/bin/env python3
# v19 Step 28 DRAFT figure generation. Reads FROZEN tables from manifest/ (no hardcoded values);
# produces draft main figures (1-5) + key supplementary as PDF/PNG for USER REVIEW/polish.
# Each figure is independent and SKIPS gracefully if its input table is absent (a not-yet-produced
# step). Authored before real outputs existed -> VALIDATE against real tables; final aesthetic and
# scientific-caption polish is the user's. Usage: make_figures.py <manifest_dir> <out_dir>
import sys, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

MAN, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
captions = []
made, skipped = [], []

def path(name): return os.path.join(MAN, name)
def have(name): return os.path.exists(path(name)) and os.path.getsize(path(name)) > 0
def save(fig, stem, caption):
    fig.savefig(os.path.join(OUT, stem + '.pdf'), bbox_inches='tight')
    fig.savefig(os.path.join(OUT, stem + '.png'), dpi=150, bbox_inches='tight')
    plt.close(fig); made.append(stem); captions.append(f"**{stem}** — {caption}")
def skip(stem, why): skipped.append(f"{stem}: {why}")

# ---- Figure 1: dataset-size / read-pair depletion + assembly + catalogue ----
try:
    if have('step0_manifest_table_completed.tsv'):
        d = pd.read_csv(path('step0_manifest_table_completed.tsv'), sep='\t')
        fig, ax = plt.subplots(1, 2, figsize=(11, 4))
        ax[0].bar(d.iloc[:,0].astype(str), d.iloc[:,1]); ax[0].set_ylabel('read pairs')
        ax[0].set_title('Read-pair depletion'); ax[0].tick_params(axis='x', rotation=30, labelsize=7)
        rows = []
        for t in ['step7_assembly_statistics.tsv','gene_catalogue_stats.tsv']:
            if have(t):
                s = pd.read_csv(path(t), sep='\t')
                rows += [f"{r.iloc[0]}: {r.iloc[1]}" for _, r in s.iterrows()]
        ax[1].axis('off'); ax[1].set_title('Assembly + gene-catalogue stats')
        ax[1].text(0.02, 0.98, "\n".join(rows[:16]) or "(pending)", va='top', family='monospace', fontsize=8)
        fig.suptitle('Figure 1 (DRAFT) — Workflow & dataset-size summary')
        save(fig, 'Figure1_dataset_summary', 'Panel A read-pair depletion; Panel B assembly+catalogue stats. From frozen tables.')
    else: skip('Figure1_dataset_summary', 'step0_manifest_table_completed.tsv missing')
except Exception as e: skip('Figure1_dataset_summary', f'error {e}')

# ---- Figure 2: taxonomic composition (Kaiju contig taxonomy) ----
try:
    if have('kaiju_contig_taxonomy.tsv'):
        k = pd.read_csv(path('kaiju_contig_taxonomy.tsv'), sep='\t')
        fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
        if 'phylum' in k.columns:
            vc = k['phylum'].replace('', 'unresolved').fillna('unresolved').value_counts().head(12)
            ax[0].barh(vc.index[::-1], vc.values[::-1]); ax[0].set_title('Phylum (contig count)'); ax[0].tick_params(labelsize=7)
        if 'genus' in k.columns:
            vg = k['genus'].replace('', 'unresolved').fillna('unresolved').value_counts().head(10)
            ax[1].barh(vg.index[::-1], vg.values[::-1]); ax[1].set_title('Top 10 genera'); ax[1].tick_params(labelsize=7)
        fig.suptitle('Figure 2 (DRAFT) — Taxonomic composition (Kaiju, NCBI nomenclature)')
        save(fig, 'Figure2_taxonomy', 'Panel A phylum; Panel B top genera. NCBI/Kaiju; GTDB-Tk is MAG-only (see Fig 3).')
    else: skip('Figure2_taxonomy', 'kaiju_contig_taxonomy.tsv missing (Step 20 pending)')
except Exception as e: skip('Figure2_taxonomy', f'error {e}')

# ---- Figure 3: MAG recovery/quality ----
try:
    if have('mag_qc_summary.tsv'):
        m = pd.read_csv(path('mag_qc_summary.tsv'), sep='\t')
        if len(m) and 'completeness' in m.columns and 'contamination' in m.columns:
            fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
            c = m['tier'].map({'High':'tab:green','Medium':'tab:orange','Low':'tab:red'}) if 'tier' in m.columns else 'tab:blue'
            ax[0].scatter(m['completeness'], m['contamination'], c=c, s=20)
            ax[0].axvline(90, ls='--', c='grey'); ax[0].axhline(5, ls='--', c='grey')
            ax[0].set_xlabel('Completeness %'); ax[0].set_ylabel('Contamination %'); ax[0].set_title('MAG completeness vs contamination')
            if 'tier' in m.columns:
                tv = m['tier'].value_counts(); ax[1].bar(tv.index, tv.values); ax[1].set_title('MAG quality tiers')
            fig.suptitle('Figure 3 (DRAFT) — MAG recovery & quality')
            save(fig, 'Figure3_MAG_quality', 'Panel A completeness vs contamination (dashed = 90/5); Panel B quality tiers. Unlabeled = high-completeness/low-contamination.')
        else: skip('Figure3_MAG_quality', 'mag_qc_summary empty (0 MAGs) or columns missing')
    else: skip('Figure3_MAG_quality', 'mag_qc_summary.tsv missing (Step 22 pending)')
except Exception as e: skip('Figure3_MAG_quality', f'error {e}')

# ---- Figure 4: CAZyme composition (dbCAN catalogue) ----
try:
    ov = None
    for cand in ['dbcan_catalogue_overview.tsv','dbcan_cazyme_gene_table.tsv']:
        if have(cand): ov = path(cand); break
    if ov:
        import re, collections
        # CANONICAL catalogue = Step12 non-redundant genes, >=2-of-3 consensus (v19 rule).
        # Count classes per gene where #ofTools>=2 (last col); classes deduped per gene; no CBM->CB truncation.
        classes = collections.Counter(); ge2_genes = 0
        FAMRE = re.compile(r'\b(GH|GT|PL|CE|AA|CBM)\d+')
        with open(ov) as fh:
            fh.readline()  # header: Gene ID  EC#  HMMER  eCAMI  DIAMOND  #ofTools
            for line in fh:
                c = line.rstrip('\n').split('\t')
                if len(c) < 6: continue
                try: ntools = int(c[-1])
                except ValueError: continue
                if ntools < 2: continue                      # >=2-of-3 consensus ONLY (canonical)
                ge2_genes += 1
                for fam in set(FAMRE.findall('\t'.join(c[2:5]))): classes[fam] += 1  # HMMER/eCAMI/DIAMOND cols
        if classes:
            fig, ax = plt.subplots(figsize=(6,4))
            k = sorted(classes); ax.bar(k, [classes[x] for x in k])
            ax.set_title('CAZyme class distribution (>=2-of-3, %d nr genes)' % ge2_genes)
            fig.suptitle('Figure 4 (DRAFT) — CAZyme composition')
            save(fig, 'Figure4_CAZyme', 'CAZyme class distribution over the canonical non-redundant catalogue (Step12 nr_gene_set, >=2-of-3 consensus, %d genes). NOT the Step13 assembly-level raw-ORF count. Substrate groups + phylum contribution on review.' % ge2_genes)
        else: skip('Figure4_CAZyme', 'no CAZyme classes parsed')
    else: skip('Figure4_CAZyme', 'dbCAN overview missing (Step 12 pending)')
except Exception as e: skip('Figure4_CAZyme', f'error {e}')

# ---- Figure 5: CGC/PUL + intact BGCs ----
try:
    if have('bgc_merged_calls.tsv'):
        b = pd.read_csv(path('bgc_merged_calls.tsv'), sep='\t')
        fig, ax = plt.subplots(figsize=(7,4))
        if 'status' in b.columns:
            intact = b[b['status']=='intact']
            col = 'bgc_class' if 'bgc_class' in intact.columns else b.columns[3]
            vc = intact[col].value_counts().head(12)
            ax.barh(vc.index[::-1], vc.values[::-1]); ax.set_title('Intact BGC classes (main text = intact only)'); ax.tick_params(labelsize=7)
        fig.suptitle('Figure 5 (DRAFT) — CGC/PUL + intact BGCs')
        save(fig, 'Figure5_BGC', 'Intact-only BGC class distribution. CGC/PUL counts (assembly-wide vs MAG, independent) to be added from step13/23 on review.')
    else: skip('Figure5_BGC', 'bgc_merged_calls.tsv missing (Step 25 pending)')
except Exception as e: skip('Figure5_BGC', f'error {e}')

# ---- captions + provenance ----
with open(os.path.join(OUT, 'FIGURE_CAPTIONS_DRAFT.md'), 'w') as f:
    f.write("# Draft figure captions (v19 Step 28) — FOR USER REVIEW/POLISH\n\n")
    f.write("All values read from frozen manifest tables; no hardcoded numbers. Figures are drafts;\n")
    f.write("final aesthetic and scientific-caption polish is the user's.\n\n")
    for c in captions: f.write("- " + c + "\n")
    f.write("\n## Figures skipped (input not yet produced)\n")
    for s in skipped: f.write("- " + s + "\n")
print(f"made={len(made)} skipped={len(skipped)}")
for s in made: print("MADE", s)
for s in skipped: print("SKIP", s)
