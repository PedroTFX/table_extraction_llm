# Scorer path — Chichorro2022

Repeatable scorer: source/evaluate.py evaluate(..., semantic=True, use_llm=False). Steps:
1. remap_pred_species: a run species name becomes a GT name it matches (species_match: same words; one-word names must be equal).
2. remap_pred_types (trait_name_matcher.build_type_map, deterministic passes only): a run trait name becomes a GT name by name similarity, or by values (match_types_by_values: >= 5 shared species, >= 80% of them sharing a value, a 0.2 margin over the runner-up).
3. match_rows: a GT row is matched by a run row with the same normalized species | trait | value (normalize_value: lower case, spaces, a closing full stop, numbers folded), then numbers at the shorter precision.
4. partition_extra: an unmatched run row is spurious in scope when the GT has its trait name, else outside.

Paper totals: TP 0, FN 620, spurious in scope 0, outside the GT's traits 0.

## Species renames (run -> GT) touching the case
- none

## Trait renames (run -> GT)
- none

## Case traits
- 'Altitude': GT rows 177, matched 0, missed 177; GT species 91 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Body Size': GT rows 177, matched 0, missed 177; GT species 177 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Dispersal Ability': GT rows 120, matched 0, missed 120; GT species 120 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Microhabitat': GT rows 60, matched 0, missed 60; GT species 60 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Offspring Size': GT rows 52, matched 0, missed 52; GT species 52 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Diet Breadth': GT rows 17, matched 0, missed 17; GT species 17 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Generation Length': GT rows 16, matched 0, missed 16; GT species 16 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Fecundity': GT rows 1, matched 0, missed 1; GT species 1 (value pairing needs >= 5); run rows under this exact name after renames: 0

## The scorer's coverage table (excerpt)

```
measurementType COVERAGE
  measurementType                                  gt  pred   note
  dispersal ability                               120     0   GT-ONLY
  altitude                                        177     0   GT-ONLY
  body size                                       177     0   GT-ONLY
  diet breadth                                     17     0   GT-ONLY
  fecundity                                         1     0   GT-ONLY
  generation length                                16     0   GT-ONLY
  microhabitat                                     60     0   GT-ONLY
  offspring size                                   52     0   GT-ONLY

SCORES BY CATEGORY
  category        P      R     F1     TP    FP    FN   key
  core        0.000  0.000  0.000      0     0   620   id+type+value
  tags        0.000  0.000  0.000      0     0   620   basis+id+type+value+stat+sex+stage
             (F1 +0.000 vs previous)
```
