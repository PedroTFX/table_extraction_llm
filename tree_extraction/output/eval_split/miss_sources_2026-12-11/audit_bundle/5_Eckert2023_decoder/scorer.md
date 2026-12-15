# Scorer path — Eckert2023

Repeatable scorer: source/evaluate.py evaluate(..., semantic=True, use_llm=False). Steps:
1. remap_pred_species: a run species name becomes a GT name it matches (species_match: same words; one-word names must be equal).
2. remap_pred_types (trait_name_matcher.build_type_map, deterministic passes only): a run trait name becomes a GT name by name similarity, or by values (match_types_by_values: >= 5 shared species, >= 80% of them sharing a value, a 0.2 margin over the runner-up).
3. match_rows: a GT row is matched by a run row with the same normalized species | trait | value (normalize_value: lower case, spaces, a closing full stop, numbers folded), then numbers at the shorter precision.
4. partition_extra: an unmatched run row is spurious in scope when the GT has its trait name, else outside.

Paper totals: TP 914, FN 355, spurious in scope 366, outside the GT's traits 526.

## Species renames (run -> GT) touching the case
- none

## Trait renames (run -> GT)
- 'Eye Size' -> 'Eye size'

## Case traits
- 'Forage strategy': GT rows 129, matched 30, missed 99; GT species 128 (value pairing needs >= 5); run rows under this exact name after renames: 130
- 'Habitat position': GT rows 228, matched 71, missed 157; GT species 227 (value pairing needs >= 5); run rows under this exact name after renames: 230

## The scorer's coverage table (excerpt)

```
measurementType COVERAGE
  measurementType                                  gt  pred   note
  body length #2                                    0   130   PRED-ONLY
  colour value #2                                   0   130   PRED-ONLY
  femur length #2                                   0   130   PRED-ONLY
  femur length #3                                   0   130   PRED-ONLY
  body length                                     228   230   Δ+2 (split?)
  colour value                                    129   130   Δ+1 (split?)
  description                                       0     2   PRED-ONLY
  eye size                                        228   230   Δ+2 (split?)
  feeding strategy                                 99   100   Δ+1 (split?)
  femur length                                    129   130   Δ+1 (split?)
  forage strategy                                 129   130   Δ+1 (split?)
  furca development                                99   100   Δ+1 (split?)
  habitat position                                228   230   Δ+2 (split?)
  measurement                                       0     2   PRED-ONLY
  trait                                             0     2   PRED-ONLY

SCORES BY CATEGORY
  category        P      R     F1     TP    FP    FN   key
  core        0.714  0.720  0.717    914   366   355   id+type+value
             (526 more spurious row(s) set aside as out-of-scope; strict P would be 0.506)
  tags        0.000  0.000  0.000      0  1280  1269   basis+id+type+value+stat+sex+stage
             (526 more spurious row(s) set aside as out-of-scope; strict P would be 0.000)
             (F1 -0.717 vs previous)
```
