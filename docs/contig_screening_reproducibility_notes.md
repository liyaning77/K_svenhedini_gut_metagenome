# Contig-level screening — database manifest & reproducibility notes

**Project:** *Kronopolites svenhedini* gut metagenome (`kuanfulong1`), SOP v19.1, Step 8.
**Deliverables (this folder):** `database_manifest.tsv`, `contig_disposition_log.tsv`, these notes.
**Builder:** `build_task1.py` — regenerates both TSVs from the live Step-8 artifacts.

## 1. Workflow summary

Step 8 screens the 734,281 assembly contigs ≥500 bp (`production/step7/canonical_contigs_500bp.fa`)
with a **two-pass, one-directional precedence** classifier ("Path B"), then applies the v19
disposition table to produce `canonical_contigs_final.fa` — the sole input to all downstream primary
analyses.

**Why Path B (two DBs) instead of one extended DB:** the shared `k2_standard_20240904` has **no
`library/` directory and is root-owned mode 755**, so it cannot be extended in place. Both conditions
independently force the two-pass design. Evidence: `manifest/step8_pathAB_diagnostic.txt`
(MD5 `04e107be06d85891b8e37415545df96f`), verdict logged 2026-07-10T09:11:56Z.

Because `kraken2-build --download-library` was unusable on this host (rsync refused, FTP blocked;
see the network-limits memory), the targeted references were mirrored over HTTPS and added with
`--add-to-library` (user-approved deviation, logged 2026-07-10T07:33:46Z).

## 2. Two-pass command sequence (verbatim, `scripts/run_autonomous_8_29.sh::step_8`, L110-134)

```bash
C500=production/step7/canonical_contigs_500bp.fa
# pass 1 — targeted DB (custom): fungi/protozoa/plant/arthropoda + host/human/phix
kraken2 --db ref/k2_targeted_db          --threads 32                  --output tg.out --report tg.report "$C500"
# pass 2 — k2_standard (bacteria/archaea/viruses), read-only shared DB
kraken2 --db /ifs1/Database/k2_standard_20240904 --memory-mapping --threads 32 --output ks.out --report ks.report "$C500"
# precedence merge
python3 scripts/apply_precedence.py tg.out ks.out > merged_calls.tsv
# disposition (lineage mapping via offline NCBI dump) -> canonical_contigs_final.fa + removed/flagged
python3 scripts/step8_disposition.py merged_calls.tsv \
        /ifs1/Database/taxonomy/nodes.dmp /ifs1/Database/taxonomy/names.dmp \
        "$C500" production/step8 > step8_disposition_summary.tsv
```

kraken2 / kraken2-build version: **Kraken version 2.1.3** (`/share/Software/miniforge3/bin/`).

## 3. Precedence-rule implementation logic

`scripts/apply_precedence.py` (frozen; also embedded in `build_production_classifier.sh`). For each
contig, given the targeted call `t` and the k2_standard call `k`:

1. if `t` is classified and taxid ≠ 0 → **source = targeted**, use the targeted taxid;
2. else if `k` is classified and taxid ≠ 0 → **source = k2_standard**, use the k2_standard taxid;
3. else → **unclassified** (taxid 0).

So the **targeted DB governs** (host/human/PhiX/metazoa/fungi/plantae/protozoa always win when they
fire); the **k2_standard call is a fallback** used only where the targeted DB is silent — which is
exactly where bacteria/archaea/viruses live, since the targeted DB contains no bacteria. This is a
deliberately one-directional rule, not a confidence comparison.

**Validation:** Check 6 validated the rule on **60 real production contigs**
(`manifest/check6_precedence_validation.tsv`): fungal/eukaryotic contigs resolve via `targeted`;
bacterial contigs resolve via `k2_standard` or stay unclassified, never via `targeted`. Tally logged
2026-07-16T02:55:17Z: targeted=26, k2_standard=19, unclassified=15 → **Check 6 PASS**
(`manifest/check6_verdict.tsv`). A per-category self-test also required ≥0.90 correct classification
for all 7 added categories before the verdict.

## 4. Disposition table (v19) and result

`step8_disposition.py` maps each merged taxid to its NCBI lineage and applies:

| Category | Lineage taxid | Disposition |
|---|---|---|
| Human | 9606 | REMOVED |
| PhiX | 2886930 | REMOVED |
| Metazoa (incl. Arthropoda) | 33208 | REMOVED (top-10 longest spot-checked) |
| Fungi | 4751 | EXCLUDED → `removed_or_flagged` |
| Plantae (Viridiplantae) | 33090 | EXCLUDED → `removed_or_flagged` |
| Protozoa | — | RETAINED, excluded from bacterial summary |
| Bacteria / Archaea | 2 / 2157 | RETAINED |
| Viruses | 10239 | RETAINED for QC only |
| Unclassified | — | RETAINED by default |

Result (all traceable to `production/step8/`):

- Input contigs ≥500 bp: **734,281**
- REMOVED: Human 1,637; PhiX 0; Metazoa 764
- EXCLUDED: Fungi 23,693; Plantae 80,217
- RETAINED: Bacteria/Archaea 363,775; Viruses 1,581; Protozoa 0; Unclassified 262,614
- **RETAINED total = 627,970** (615,092,205 bp) → `canonical_contigs_final.fa`
- **REMOVED/EXCLUDED total = 106,311** (627,970 + 106,311 = 734,281 ✓)
- Metazoan spot-check (deferred human review): `production/step8/step8_metazoan_spotcheck.tsv`;
  8 flagged review-worthy (>50 kb metazoan-called contigs).

Per-contig winning-classifier split over all 734,281 contigs (`merged_calls.tsv`):
targeted 127,275; k2_standard 367,093; unclassified 239,913. (The disposition categories differ from
this split because several targeted-DB hits are host/human/euk, and the RETAINED bacteria come from
the k2_standard fallback pass.)

## 5. Database fingerprint

- Targeted DB: `ref/k2_targeted_db`, footprint **184G** post-`--clean`;
  `hash.k2d` MD5 **a1c20500cf20fd77f23e689d3623505d**. Built 2026-07-11→2026-07-15 from **1,010
  reference FASTAs** (673 fungi + 129 protozoa + 202 plant + 3 arthropoda + host + human + PhiX).
- k2_standard: `/ifs1/Database/k2_standard_20240904`, build date 2024-09-04 (files mtime 2025-01-10),
  used read-only.

## 6. Missing / non-recoverable metadata (searched)

- **NCBI taxonomy dump release date** for `/ifs1/Database/taxonomy`: MISSING. The dump was copied into
  the build (`build_production_classifier.sh` L46-48) but its own release date/version was never
  logged. Searched: `manifest/step8_prod_classifier_provenance.tsv`, `manifest/provenance_master.FROZEN.tsv`,
  `scripts/build_production_classifier.sh`. The dump is described only as "offline NCBI dump".
- **Per-assembly accession lists** for the 673 fungi / 129 protozoa / 202 plant genomes are present as
  `ref/k2_targeted_src/{fungi,protozoa,plant}_assembly_summary.txt` (and per-library `targets.tsv`);
  only the arthropod set is individually enumerated in the provenance log (3 named GCF accessions).
  The assembly_summary MD5s are logged, so the exact accession lists remain reproducible from those files.
