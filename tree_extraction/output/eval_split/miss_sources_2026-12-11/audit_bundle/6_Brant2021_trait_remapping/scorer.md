# Scorer path — Brant2021

Repeatable scorer: source/evaluate.py evaluate(..., semantic=True, use_llm=False). Steps:
1. remap_pred_species: a run species name becomes a GT name it matches (species_match: same words; one-word names must be equal).
2. remap_pred_types (trait_name_matcher.build_type_map, deterministic passes only): a run trait name becomes a GT name by name similarity, or by values (match_types_by_values: >= 5 shared species, >= 80% of them sharing a value, a 0.2 margin over the runner-up).
3. match_rows: a GT row is matched by a run row with the same normalized species | trait | value (normalize_value: lower case, spaces, a closing full stop, numbers folded), then numbers at the shorter precision.
4. partition_extra: an unmatched run row is spurious in scope when the GT has its trait name, else outside.

Paper totals: TP 0, FN 480, spurious in scope 0, outside the GT's traits 1464.

## Species renames (run -> GT) touching the case
- none

## Trait renames (run -> GT)
- none

## Case traits
- 'head width': GT rows 240, matched 0, missed 240; GT species 1 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'intertegular distance': GT rows 240, matched 0, missed 240; GT species 1 (value pairing needs >= 5); run rows under this exact name after renames: 0

## The scorer's coverage table (excerpt)

```
measurementType COVERAGE
  measurementType                                  gt  pred   note
  cv 15                                             0   240   PRED-ONLY
  ddg 15                                            0   240   PRED-ONLY
  cv 16                                             0   240   PRED-ONLY
  ddg 16                                            0   240   PRED-ONLY
  intertegular.d                                    0   240   PRED-ONLY
  intertegular distance                           240     0   GT-ONLY
  head.w                                            0   240   PRED-ONLY
  head width                                      240     0   GT-ONLY
  q1                                                0    12   PRED-ONLY
  q3                                                0    12   PRED-ONLY

  UNRESOLVED NEAR-MISSES (similar wording, NOT credited — these cost you both a miss and a spurious row)
    gt 'head width'                       vs pred 'head.w'                           sim=0.67
    gt 'intertegular distance'            vs pred 'intertegular.d'                   sim=0.63

SCORES BY CATEGORY
  category        P      R     F1     TP    FP    FN   key
  core        0.000  0.000  0.000      0     0   480   id+type+value
             (1464 more spurious row(s) set aside as out-of-scope; strict P would be 0.000)
  tags        0.000  0.000  0.000      0     0   480   basis+id+type+value+stat+sex+stage
             (1464 more spurious row(s) set aside as out-of-scope; strict P would be 0.000)
             (F1 +0.000 vs previous)
```
