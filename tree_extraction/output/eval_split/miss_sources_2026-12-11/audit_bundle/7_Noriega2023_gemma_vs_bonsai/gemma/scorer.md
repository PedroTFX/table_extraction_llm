# Scorer path — Noriega2023

Repeatable scorer: source/evaluate.py evaluate(..., semantic=True, use_llm=False). Steps:
1. remap_pred_species: a run species name becomes a GT name it matches (species_match: same words; one-word names must be equal).
2. remap_pred_types (trait_name_matcher.build_type_map, deterministic passes only): a run trait name becomes a GT name by name similarity, or by values (match_types_by_values: >= 5 shared species, >= 80% of them sharing a value, a 0.2 margin over the runner-up).
3. match_rows: a GT row is matched by a run row with the same normalized species | trait | value (normalize_value: lower case, spaces, a closing full stop, numbers folded), then numbers at the shorter precision.
4. partition_extra: an unmatched run row is spurious in scope when the GT has its trait name, else outside.

Paper totals: TP 34617, FN 420, spurious in scope 0, outside the GT's traits 32300.

## Species renames (run -> GT) touching the case
- none

## Trait renames (run -> GT)
- 'pTW morph' -> 'Protibia Width'
- 'pTL morph' -> 'Protibia Length'
- 'mTL morph' -> 'Metatibia Length'
- 'PW morph' -> 'Pronotum Width'
- 'PL morph' -> 'Pronotum Length'
- 'PH morph' -> 'Pronotum Height'
- 'HW morph' -> 'Head Width'  (case trait)
- 'HL morph' -> 'Head Length'
- 'EL morph' -> 'Elytra Length'  (case trait)
- 'Biomass morph' -> 'Body Mass'  (case trait)
- 'PW' -> 'Pronotum width'
- 'PL' -> 'Pronotum length'
- 'PH' -> 'Pronotum height'
- 'HW' -> 'Head width'  (case trait)
- 'EL' -> 'Elytra length'  (case trait)
- 'pTW' -> 'Protibia width'
- 'pTL' -> 'Protibia length'
- 'mTL' -> 'Metatiba length'
- 'HL' -> 'Head length'

Matcher notes:
- [semantic] matched by values: 'pTW morph' -> 'Protibia Width'
- [semantic] matched by values: 'pTL morph' -> 'Protibia Length'
- [semantic] matched by values: 'mTL morph' -> 'Metatibia Length'
- [semantic] matched by values: 'PW morph' -> 'Pronotum Width'
- [semantic] matched by values: 'PL morph' -> 'Pronotum Length'
- [semantic] matched by values: 'PH morph' -> 'Pronotum Height'
- [semantic] matched by values: 'HW morph' -> 'Head Width'
- [semantic] matched by values: 'HL morph' -> 'Head Length'
- [semantic] matched by values: 'EL morph' -> 'Elytra Length'
- [semantic] matched by values: 'Biomass morph' -> 'Body Mass'
- [semantic] matched by values: 'PW' -> 'Pronotum width'
- [semantic] matched by values: 'PL' -> 'Pronotum length'
- [semantic] matched by values: 'PH' -> 'Pronotum height'
- [semantic] matched by values: 'HW' -> 'Head width'
- [semantic] matched by values: 'EL' -> 'Elytra length'
- [semantic] matched by values: 'pTW' -> 'Protibia width'
- [semantic] matched by values: 'pTL' -> 'Protibia length'
- [semantic] matched by values: 'mTL' -> 'Metatiba length'
- [semantic] matched by values: 'HL' -> 'Head length'

## Case traits
- 'Biomass': GT rows 3169, matched 3159, missed 10; GT species 269 (value pairing needs >= 5); run rows under this exact name after renames: 3159
- 'Body Mass': GT rows 287, matched 287, missed 0; GT species 287 (value pairing needs >= 5); run rows under this exact name after renames: 287
- 'Head Width': GT rows 287, matched 287, missed 0; GT species 287 (value pairing needs >= 5); run rows under this exact name after renames: 3476
- 'Elytra Length': GT rows 287, matched 287, missed 0; GT species 287 (value pairing needs >= 5); run rows under this exact name after renames: 3476
- 'Relocation Size': GT rows 287, matched 0, missed 287; GT species 287 (value pairing needs >= 5); run rows under this exact name after renames: 0

## The scorer's coverage table (excerpt)

```
measurementType COVERAGE
  measurementType                                  gt  pred   note
  reloc.size behav                                  0   287   PRED-ONLY
  biomas                                           10    10   
  biomass                                        3169  3159   Δ-10 (split?)
  body mass                                       287   287   
  dung relocation strategy                          0 31890   PRED-ONLY
  elytra length                                  3476  3476   
  head length                                    3476  3476   
  head width                                     3476  3476   
  pronotum height                                3476  3476   
  metatiba length                                3189  3148   Δ-41 (split?)
  metatibia length                                287   287   
  pronotum length                                3476  3476   
  protibia length                                3476  3435   Δ-41 (split?)
  mtl                                               0    41   PRED-ONLY
  pronotum width                                 3476  3476   
  protibia width                                 3476  3435   Δ-41 (split?)
  ptl                                               0    41   PRED-ONLY
  ptw                                               0    41   PRED-ONLY
  relocation size                                 287     0   GT-ONLY

  UNRESOLVED NEAR-MISSES (similar wording, NOT credited — these cost you both a miss and a spurious row)
    gt 'relocation size'                  vs pred 'reloc.size behav'                 sim=0.74

SCORES BY CATEGORY
  category        P      R     F1     TP    FP    FN   key
  core        1.000  0.988  0.994  34617     0   420   id+type+value
             (32300 more spurious row(s) set aside as out-of-scope; strict P would be 0.517)
  tags        0.000  0.000  0.000      0 34617 35037   basis+id+type+value+stat+sex+stage
             (32300 more spurious row(s) set aside as out-of-scope; strict P would be 0.000)
             (F1 -0.994 vs previous)
```
