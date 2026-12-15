# Scorer path — Noriega2023

Repeatable scorer: source/evaluate.py evaluate(..., semantic=True, use_llm=False). Steps:
1. remap_pred_species: a run species name becomes a GT name it matches (species_match: same words; one-word names must be equal).
2. remap_pred_types (trait_name_matcher.build_type_map, deterministic passes only): a run trait name becomes a GT name by name similarity, or by values (match_types_by_values: >= 5 shared species, >= 80% of them sharing a value, a 0.2 margin over the runner-up).
3. match_rows: a GT row is matched by a run row with the same normalized species | trait | value (normalize_value: lower case, spaces, a closing full stop, numbers folded), then numbers at the shorter precision.
4. partition_extra: an unmatched run row is spurious in scope when the GT has its trait name, else outside.

Paper totals: TP 29114, FN 5923, spurious in scope 130, outside the GT's traits 37673.

## Species renames (run -> GT) touching the case
- none

## Trait renames (run -> GT)
- 'Elytra length (mm)' -> 'Elytra Length'  (case trait)
- 'Head length (mm)' -> 'Head Length'
- 'Head width (mm)' -> 'Head Width'  (case trait)
- 'Metatiba length (mm)' -> 'Metatiba length'
- 'Pronotum height (mm)' -> 'Pronotum Height'
- 'Pronotum length (mm)' -> 'Pronotum Length'
- 'Pronotum width (mm)' -> 'Pronotum Width'
- 'Protibia length (mm)' -> 'Protibia Length'
- 'Protibia width (mm)' -> 'Protibia Width'
- 'Biomass morph' -> 'Biomass'  (case trait)
- 'mTL morph' -> 'Metatibia Length'

Matcher notes:
- [semantic] matched by values: 'mTL morph' -> 'Metatibia Length'

## Case traits
- 'Biomass': GT rows 3169, matched 157, missed 3012; GT species 269 (value pairing needs >= 5); run rows under this exact name after renames: 287
- 'Body Mass': GT rows 287, matched 0, missed 287; GT species 287 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Head Width': GT rows 287, matched 0, missed 287; GT species 287 (value pairing needs >= 5); run rows under this exact name after renames: 3189
- 'Elytra Length': GT rows 287, matched 0, missed 287; GT species 287 (value pairing needs >= 5); run rows under this exact name after renames: 3189
- 'Relocation Size': GT rows 287, matched 0, missed 287; GT species 287 (value pairing needs >= 5); run rows under this exact name after renames: 0

## The scorer's coverage table (excerpt)

```
measurementType COVERAGE
  measurementType                                  gt  pred   note
  dry weight (grams) of whole individual after 72h in a 60oc oven    0  3159   PRED-ONLY
  reloc.size behav                                  0   287   PRED-ONLY
  biomas                                           10    10   
  biomass                                        3169   287   Δ-2882 (split?)
  body mass                                       287     0   GT-ONLY
  dung relocation strategy                          0 31890   PRED-ONLY
  el morph                                          0   287   PRED-ONLY
  elytra length                                  3476  3189   Δ-287 (split?)
  head length                                    3476  3189   Δ-287 (split?)
  head width                                     3476  3189   Δ-287 (split?)
  pronotum height                                3476  3189   Δ-287 (split?)
  hl morph                                          0   287   PRED-ONLY
  hw morph                                          0   287   PRED-ONLY
  metatiba length                                3189  3148   Δ-41 (split?)
  metatibia length                                287   287   
  pronotum length                                3476  3189   Δ-287 (split?)
  protibia length                                3476  3189   Δ-287 (split?)
  ph morph                                          0   287   PRED-ONLY
  pl morph                                          0   287   PRED-ONLY
  ptl morph                                         0   287   PRED-ONLY
  ptw morph                                         0   287   PRED-ONLY
  pw morph                                          0   287   PRED-ONLY
  mtl                                               0    41   PRED-ONLY
  pronotum width                                 3476  3189   Δ-287 (split?)
  protibia width                                 3476  3189   Δ-287 (split?)
  relocation size                                 287     0   GT-ONLY

  UNRESOLVED NEAR-MISSES (similar wording, NOT credited — these cost you both a miss and a spurious row)
    gt 'relocation size'                  vs pred 'reloc.size behav'                 sim=0.74

SCORES BY CATEGORY
  category        P      R     F1     TP    FP    FN   key
  core        0.996  0.831  0.906  29114   130  5923   id+type+value
             (37673 more spurious row(s) set aside as out-of-scope; strict P would be 0.435)
  tags        0.000  0.000  0.000      0 29244 350
```
