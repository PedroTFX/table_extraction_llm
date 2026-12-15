# Scorer path — Viza2023

Repeatable scorer: source/evaluate.py evaluate(..., semantic=True, use_llm=False). Steps:
1. remap_pred_species: a run species name becomes a GT name it matches (species_match: same words; one-word names must be equal).
2. remap_pred_types (trait_name_matcher.build_type_map, deterministic passes only): a run trait name becomes a GT name by name similarity, or by values (match_types_by_values: >= 5 shared species, >= 80% of them sharing a value, a 0.2 margin over the runner-up).
3. match_rows: a GT row is matched by a run row with the same normalized species | trait | value (normalize_value: lower case, spaces, a closing full stop, numbers folded), then numbers at the shorter precision.
4. partition_extra: an unmatched run row is spurious in scope when the GT has its trait name, else outside.

Paper totals: TP 0, FN 1695, spurious in scope 672, outside the GT's traits 3192.

## Species renames (run -> GT) touching the case
- none

## Trait renames (run -> GT)
- 'Oviposition habitat OF' -> 'Oviposition Habitat'
- 'Altitudinal distribution AH' -> 'Distribution'
- 'Diapause DY' -> 'Diapause'
- 'Dispersion behaviour DBD' -> 'Dispersion Behaviour'  (case trait)
- 'Flight Season FSA' -> 'Flight Season'  (case trait)
- 'Flight behaviour FBF' -> 'Flight Behaviour'
- 'Voltinism NC0' -> 'Voltinism'
- 'Water Quality WE' -> 'Water Quality'

## Case traits
- 'Flight Season': GT rows 201, matched 0, missed 201; GT species 84 (value pairing needs >= 5); run rows under this exact name after renames: 84
- 'Body Length': GT rows 84, matched 0, missed 84; GT species 84 (value pairing needs >= 5); run rows under this exact name after renames: 0
- 'Dispersion Behaviour': GT rows 113, matched 0, missed 113; GT species 84 (value pairing needs >= 5); run rows under this exact name after renames: 84

## The scorer's coverage table (excerpt)

```
measurementType COVERAGE
  measurementType                                  gt  pred   note
  diapause directions of absence                    0    84   PRED-ONLY
  altitudinal distribution al                       0    84   PRED-ONLY
  altitudinal distribution am                       0    84   PRED-ONLY
  river zonation (altitudinal distribution)        84     0   GT-ONLY
  dispersion behaviour dbe                          0    84   PRED-ONLY
  dispersion behaviour dbh                          0    84   PRED-ONLY
  dispersion behaviour dbm                          0    84   PRED-ONLY
  dispersion behaviour dbp                          0    84   PRED-ONLY
  dispersion behaviour                            113    84   Δ-29 (split?)
  flight behaviour                                 84    84   
  body size bl                                      0    84   PRED-ONLY
  body size bm                                      0    84   PRED-ONLY
  body size bs                                      0    84   PRED-ONLY
  body length                                      84     0   GT-ONLY
  vegetation at the breeding site                 110     0   GT-ONLY
  distribution dc                                   0    84   PRED-ONLY
  distribution df                                   0    84   PRED-ONLY
  diapause                                         84    84   
  distribution                                     84    84   
  distribution dr                                   0    84   PRED-ONLY
  iberian peninsula range (distribution relative to the iberian peninsula)   83     0   GT-ONLY
  resistance drh                                    0    84   PRED-ONLY
  resistance drl                                    0    84   PRED-ONLY
  drought resistance                               84     0   GT-ONLY
  flight season fsp                                 0    84   PRED-ONLY
  flight season fsu                                 0    84   PRED-ONLY
  flight season fsw                                 0    84   PRED-ONLY
  flight season                                   201    84   Δ-117 (split?)
  habitat ha                                        0    84   PRED-ONLY
  habitat hl                                        0    84   PRED-ONLY
  habitat hpd                                       0    84   PRED-ONLY
  habitat hpl                                       0    84   PRED-ONLY
  habitat hr                                        0    84   PRED-ONLY
  habitat hs
```
