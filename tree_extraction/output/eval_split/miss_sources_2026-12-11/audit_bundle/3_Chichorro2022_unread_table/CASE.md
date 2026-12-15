# Case 3 — Chichorro2022: a table that is never read

**Totals:** TP 0, FN 620 (F1 0, which costs 0.0125 of the mean). Frozen v24 scored 0 as well.

| Stage | What the files show |
|---|---|
| Source (`source_t9.txt/.html`) | Table 9 is a dataset table: **881 grid rows × 113 columns**. It has a two-row head: the first row holds variable groups (BODY_SIZE, OFFSPRING_SIZE …) and the second holds field names (_FINAL, proxy, unit_or_levels, resolution, comments, reference). All the GT species are its rows. |
| Head reader (`head_reader.json`) | **No entry for table 9.** The table is beyond the head reader's size, so it is skipped. |
| Tags / kind / relevance / rows | None exist: table 9 never enters the plan (`decisions.json`: `in_plan: false`). |
| GT (`gt_rows.csv`) | 620 rows over 8 traits (Altitude, Body Size, Dispersal Ability …), taken from the "_FINAL" columns. |
| Scorer | All 620 rows are "species not in run". |

**Verdict**
- **1, read / extract:** MinerU read the table, but the head reader skips it, so no later stage ever sees it.
- Plan 7 (`head_wide.py`) exists for tables this size. A revised head_wide reading table 9 in a scratch root took the paper from 0 to 0.185 (memory `chichorro-wide-table`). That reading is not in production.
- Even when read, the GT takes only the "_FINAL" field of each variable group. The table's layout (variable × field) is itself a representation the pipeline would have to fold.
