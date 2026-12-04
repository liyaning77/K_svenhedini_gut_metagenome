# CAZy family-to-substrate mapping — methods & decision notes

**Organism / project:** *Kronopolites svenhedini* gut metagenome (`kuanfulong1`), SOP v19.1.
**Current deliverables:** [Online Resource 8 workbook](../online_resources/Online_Resource_08_CAZy_family_substrate_mapping_unified.xlsx) and [companion TSV](../online_resources/Online_Resource_08_CAZy_family_substrate_mapping_unified.tsv).
**Builder:** `build_cazy_mapping.py` (this folder). Run with
`/ifs1/User/liyaning/.conda/envs/bigscape/bin/python3 build_cazy_mapping.py`.

## 1. Why this table exists

Family membership alone does **not** determine substrate. Many CAZy families are polyspecific
(e.g. GH5 spans endoglucanase / mannanase / β-glucosidase) or act on more than one biological
substrate (e.g. GH18 chitin can be fungal cell wall, arthropod/other chitin, or peptidoglycan-related).
The manuscript therefore cannot infer a dietary substrate from the family label; it needs an
explicit, auditable inclusion/exclusion rule. This table makes that rule visible for **every** family
that entered the substrate analysis — both the ones shown in the main-text substrate panel and the
ones deliberately withheld.

## 2. Source files (verbatim, unchanged)

| Field group | Source file | MD5 | Notes |
|---|---|---|---|
| Substrate decisions (all columns except n_genes) | `figures_v5_1_final_audit_caption_fix/data/cazy_family_substrate_map.v3.tsv` | `f22c160a9b4026d15b9a7cb83229d097` | byte-identical across figure v5 and v5.1 (per `SOURCE_OUTPUT_MANIFEST_V5_1.tsv`) |
| Per-family gene counts (`n_genes_in_catalogue`) | `figures_v5_1_final_audit_caption_fix/data/cazyme_family_counts_v2.tsv` | (see manifest) | same counts plotted in Figure 4B / S4 |

The decision fields (`functional_category`, `substrate_module`, `evidence_strength`,
`catalytic_or_binding_role`, `dietary_relevance`, `non_exclusive_membership`, `main_text_eligible`,
`evidence_source`, `reviewer_note`) are **copied verbatim** from the frozen `.v3` source table.
No substrate assignment, evidence strength, or reason string was created or altered in this task.

## 3. Operational definition of "high-confidence"

A family is flagged `high_confidence = YES` only when **all** of the following hold in the source table:

1. `functional_category == "Plant/fungal substrate degradation-associated"`
2. `evidence_strength == "high"`
3. `catalytic_or_binding_role == "catalytic"` (catalytic degradation evidence, not binding-only)
4. `main_text_eligible == "TRUE"`

This is exactly the predicate `figlib_v5_1.py::draw_fig4c()` uses to build the Figure 4C main panel,
so the table and the figure are guaranteed consistent. **19** families meet it.

Binding-only modules (CBMs such as CBM2, CBM13, CBM67) can carry high *binding* evidence but are not
standalone catalytic degradation evidence, so they are high_confidence = no and are excluded from the
main-text substrate panel even when their substrate is a plant polysaccharide.

## 4. Inclusion / exclusion rule (the `inclusion_decision` column)

- **INCLUDED (main-text substrate panel, Fig 4C):** `main_text_eligible == TRUE` — 30 families.
  These are aggregated to coarse substrate classes (Pectin; Hemicellulose xylan/arabinan/mannan;
  Cellulose; Plant galactosides; Other plant/fungal) and drawn in Figure 4C. Families are counted
  once per coarse class.
- **EXCLUDED (from main-text substrate panel):** `main_text_eligible == FALSE` — 30 families.
  Reason categories (from `functional_category`):
  - *Microbial cell-envelope and peptidoglycan turnover* (GH23, GH24, CBM50, CE4, CE11, GT51, GT9,
    GT28) — bacterial envelope metabolism, not diet.
  - *Glycan biosynthesis* (GT2, GT4, GT1) — biosynthetic, not plant-litter degradation.
  - *Broad or multi-substrate activity* (GH1, GH4, GH20, GH29, GH38, GH92, GH95, GT119, CBM32, CBM91)
    — substrate not resolvable to plant cell wall / diet without ambiguity (host-glycan overlap etc.).
  - *Starch/glycogen processing, intracellular or ambiguous* (GT35, GH77, GH31) — α-glucan storage
    metabolism, not dietary plant-cell-wall degradation. (GH13 and CBM48 are starch/glycogen but
    remain main-text-eligible as the α-amylase/α-glucan story.)
  - *Binding-only plant modules* (CBM2, CBM13, CBM67) — binding potential only.
  - *Unclassified-within-class labels* (GH0, GT0) — dbCAN placeholder labels, not named families;
    supplementary only.

## 5. Substrate-ambiguity notes (the `reason_and_substrate_ambiguity_note` column)

The per-family `reviewer_note` string is carried through verbatim and documents the specific
ambiguity for each family. Key main-text-relevant cases:

- **GH18 (chitin):** medium evidence; chitin can be fungal cell wall, arthropod/other chitin, or
  peptidoglycan-related — **not** definitive fungal-cell-wall degradation alone. Deliberately **not**
  reintroduced as a main-text substrate category (see Figure 4C caption in `CAPTIONS_V5_1.md`).
- **GH5 (cellulose/mannan, broad):** clan GH-A, plant-cell-wall-centred but polyspecific — included
  as high-confidence plant/fungal but flagged broad.
- **CE15 (glucuronoyl esterase):** linked to lignin-carbohydrate-complex processing; does **not**
  indicate complete lignin degradation.
- **GH2 / GH31:** broad multi-substrate glycosidases; provisional plant link only.

## 6. Reconciliation

- Families in table: **60** (32 plant/fungal-degradation-associated, 10 broad/multi-substrate,
  8 envelope/peptidoglycan, 5 starch/glycogen, 3 glycan-biosynthesis, 2 unclassified labels).
- INCLUDED (main-text): **30**; EXCLUDED: **30**.
- `high_confidence = YES`: **19**.
- The main-text substrate panel (Fig 4C) is explicitly labelled *provisional* in the artwork and
  caption; this table is the documented mapping that panel refers to.
