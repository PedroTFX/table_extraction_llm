# Scorer path — Schirmel2012

Repeatable scorer: source/evaluate.py evaluate(..., semantic=True, use_llm=False). Steps:
1. remap_pred_species: a run species name becomes a GT name it matches (species_match: same words; one-word names must be equal).
2. remap_pred_types (trait_name_matcher.build_type_map, deterministic passes only): a run trait name becomes a GT name by name similarity, or by values (match_types_by_values: >= 5 shared species, >= 80% of them sharing a value, a 0.2 margin over the runner-up).
3. match_rows: a GT row is matched by a run row with the same normalized species | trait | value (normalize_value: lower case, spaces, a closing full stop, numbers folded), then numbers at the shorter precision.
4. partition_extra: an unmatched run row is spurious in scope when the GT has its trait name, else outside.

Paper totals: TP 184, FN 11, spurious in scope 506, outside the GT's traits 0.

## Species renames (run -> GT) touching the case
- none

## Trait renames (run -> GT)
- 'life-history traits Body size' -> 'Body size'  (case trait)
- 'life-history traits Dispersal' -> 'Dispersal'  (case trait)

## Case traits
- 'Body size': GT rows 66, matched 66, missed 0; GT species 66 (value pairing needs >= 5); run rows under this exact name after renames: 231
- 'Dispersal': GT rows 66, matched 65, missed 1; GT species 66 (value pairing needs >= 5); run rows under this exact name after renames: 231
- 'Feeding': GT rows 63, matched 53, missed 10; GT species 63 (value pairing needs >= 5); run rows under this exact name after renames: 228

## The scorer's coverage table (excerpt)

```
measurementType COVERAGE
  measurementType                                  gt  pred   note
  body size                                        66   231   Δ+165 (split?)
  dispersal                                        66   231   Δ+165 (split?)
  feeding                                          63   228   Δ+165 (split?)

SCORES BY CATEGORY
  category        P      R     F1     TP    FP    FN   key
  core        0.267  0.944  0.416    184   506    11   id+type+value
  tags        0.000  0.000  0.000      0   690   195   basis+id+type+value+stat+sex+stage
             (F1 -0.416 vs previous)
```
