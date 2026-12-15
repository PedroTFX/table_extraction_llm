# Organism-column options (2026-12-14 / 15): tag-only tests, nothing adopted

Cao2024 writes 0 rows because `column_tree.organism_candidates()` (code filter: >= 30% binomials or >= 50%
single capitalised words) never offers its 'Species' column (genera, tribes, '-type' names). Only
'Locomotion' was offered, and nimble took it over 'none' at 0.98. Cao + Renoz2020 make up 0.025 of
the 0.338 loss on the 80 tuning papers; Renoz's tables are transposed, so a column pick can't fix them.

All runs: frozen v24 tags, run with `E2E_PC=run3`, through a `sitecustomize.py` hook (env-switched).
Each is compared with the 12-11 tags through v4 (`organism_tree.decide_table`, `compare_orgq.py`).
Remote scratch with the full roots: `~/model_tests/orgfilter`.

| Test | Hook | Tables changed | Picks changed | Species change after v4 | GT rows |
|---|---|---|---|---|---|
| cell_shape before the organism question (nimble judges Latin) | `orgq_nodes.py`, `E2E_ORGQ=1` | 103 | 54 | 10 | Cao +79 species; Braschler/Gibb group junk removed |
| repeat, unchanged (10 papers) | none | 0 | 0 | 0 | none |
| 'none' reworded, same meaning | `role_nodes.apply_noneword`, `E2E_NONEWORD=1` | 12 | 5 | 1 | none |
| Stage A role question per text column | `role_nodes.py`, `E2E_ROLE=1` | 111 | 66 | 8 | Cao +79; Kratschmer t10/t11 lose full names for 'taxa_abbrev' (137 matched rows at risk) |

Shared leaks: Vidal t1 (coded species plus 4 metadata rows), Gathof t4 ('Hoverflies', 'Wild bees'), and
Renoz t0 (gene names). None of them has GT rows. Kratschmer's full-name column is named from the plot block's row
labels ('Plot ID Month Phenological date...'): the S1 sheets stack a plot block above the species block,
and the species header row 'Species/Traits' is left out of column 1's name. The code filter and the
reorder read cells, so they keep it.

Files: `probe_cell_shape.*` (nimble vs the filter on 491 offered columns), `ORGQ_COMPARE.*`, `CMP_role.*`,
`CMP_noneword.json`, `COLGT.json` (GT rows behind every changed column, from `col_gt.py`), and
`*_paths.jsonl` (every nimble answer). `org_nodes.py` / `run_org.sh` hold the rejected regex-widening variant.

Next step, if the user wants it: the table step and scoring for the reorder on its ~31 changed papers.
