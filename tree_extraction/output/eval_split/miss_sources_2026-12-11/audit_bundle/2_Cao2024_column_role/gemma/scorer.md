# Scorer path — Cao2024

Repeatable scorer: source/evaluate.py evaluate(..., semantic=True, use_llm=False). Steps:
1. remap_pred_species: a run species name becomes a GT name it matches (species_match: same words; one-word names must be equal).
2. remap_pred_types (trait_name_matcher.build_type_map, deterministic passes only): a run trait name becomes a GT name by name similarity, or by values (match_types_by_values: >= 5 shared species, >= 80% of them sharing a value, a 0.2 margin over the runner-up).
3. match_rows: a GT row is matched by a run row with the same normalized species | trait | value (normalize_value: lower case, spaces, a closing full stop, numbers folded), then numbers at the shorter precision.
4. partition_extra: an unmatched run row is spurious in scope when the GT has its trait name, else outside.

Paper totals: TP 0, FN 421, spurious in scope 0, outside the GT's traits 0.

## Species renames (run -> GT) touching the case
- none

## Trait renames (run -> GT)
- none

## Case traits
- 'Functional feeding guild': GT rows 79, matched 0, missed 79; GT species 79 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Body size': GT rows 79, matched 0, missed 79; GT species 79 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Locomotion': GT rows 79, matched 0, missed 79; GT species 79 (value pairing needs >= 5); run rows under this exact name after renames: 0

## The scorer's coverage table (excerpt)

```
measurementType COVERAGE
  measurementType                                  gt  pred   note
  body size                                        79     0   GT-ONLY
  functional feeding guild                         79     0   GT-ONLY
  locomotion                                       79     0   GT-ONLY
  mentum ratio                                     52     0   GT-ONLY
  mentum type                                       1     0   GT-ONLY
  plate type                                       62     0   GT-ONLY
  teeth type                                       58     0   GT-ONLY
  ventral type                                     11     0   GT-ONLY

SCORES BY CATEGORY
  category        P      R     F1     TP    FP    FN   key
  core        0.000  0.000  0.000      0     0   421   id+type+value
  tags        0.000  0.000  0.000      0     0   421   basis+id+type+value+stat+sex+stage
             (F1 +0.000 vs previous)
```
