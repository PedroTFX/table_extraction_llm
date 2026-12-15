# Scorer path — Cao2024

Repeatable scorer: source/evaluate.py evaluate(..., semantic=True, use_llm=False). Steps:
1. remap_pred_species: a run species name becomes a GT name it matches (species_match: same words; one-word names must be equal).
2. remap_pred_types (trait_name_matcher.build_type_map, deterministic passes only): a run trait name becomes a GT name by name similarity, or by values (match_types_by_values: >= 5 shared species, >= 80% of them sharing a value, a 0.2 margin over the runner-up).
3. match_rows: a GT row is matched by a run row with the same normalized species | trait | value (normalize_value: lower case, spaces, a closing full stop, numbers folded), then numbers at the shorter precision.
4. partition_extra: an unmatched run row is spurious in scope when the GT has its trait name, else outside.

Paper totals: TP 78, FN 343, spurious in scope 80, outside the GT's traits 79.

## Species renames (run -> GT) touching the case
- none

## Trait renames (run -> GT)
- none

## Case traits
- 'Functional feeding guild': GT rows 79, matched 78, missed 1; GT species 79 (value pairing needs >= 5); run rows under this exact name after renames: 79
- 'Body size': GT rows 79, matched 0, missed 79; GT species 79 (value pairing needs >= 5); run rows under this exact name after renames: 79
- 'Locomotion': GT rows 79, matched 0, missed 79; GT species 79 (value pairing needs >= 5); run rows under this exact name after renames: 0

## The scorer's coverage table (excerpt)

```
measurementType COVERAGE
  measurementType                                  gt  pred   note
  body size                                        79    79   
  functional feeding guild                         79    79   
  locomotion                                       79     0   GT-ONLY
  mentum ratio                                     52     0   GT-ONLY
  mentum type                                       1     0   GT-ONLY
  morphological type                                0    79   PRED-ONLY
  plate type                                       62     0   GT-ONLY
  teeth type                                       58     0   GT-ONLY
  ventral type                                     11     0   GT-ONLY

  UNRESOLVED NEAR-MISSES (similar wording, NOT credited — these cost you both a miss and a spurious row)
    gt 'plate type'                       vs pred 'morphological type'               sim=0.69

SCORES BY CATEGORY
  category        P      R     F1     TP    FP    FN   key
  core        0.494  0.185  0.269     78    80   343   id+type+value
             (79 more spurious row(s) set aside as out-of-scope; strict P would be 0.329)
  tags        0.000  0.000  0.000      0   158   421   basis+id+type+value+stat+sex+stage
             (79 more spurious row(s) set aside as out-of-scope; strict P would be 0.000)
             (F1 -0.269 vs previous)
```
