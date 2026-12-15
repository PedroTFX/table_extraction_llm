# Case 4 — Viza2023: the source's representation differs from the GT's

**Totals:** TP 0, FN 1,695, spurious in scope 672 (F1 0, which costs 0.0125 of the mean).

| Stage | What the files show |
|---|---|
| Source (`source_t7.txt`) | Table 7 is a fuzzy-coded trait matrix. Each trait is a group of category columns with an affinity score per species (0 / 0.25 / 0.33 / 0.5 / 1). For example, **Flight Season** = FSW, FSp, FSu, FSA (winter, spring, summer, autumn); **Body size** = BS, BM, BL (<40, 40–60, >60 mm); **Dispersion behaviour** = DBM, DBP, DBD, DBH, DBE. |
| Head reader | Two head rows: the group names ("Flight Season") and the category codes ("FSW"). Column names join them: "Flight Season FSW". |
| Tags / kind / relevance (`decisions.json`) | Each category column is tagged a trait (p ~0.96–0.98) and kept. Table kind is traits. |
| Rows written (`rows_written.csv`) | One row per species × category column, with the score as its value. For example: "Flight Season FSW" = 0.25, "Flight Season FSp" = 0.25. |
| Decoder (`decode.json`) | Legend passage u0 is offered. Only the cells "1.0" have records; the scores are not codes with meanings. |
| GT (`gt_rows.csv`) | One trait per group. Its values are the categories with a score above zero: Flight Season = Spring, Summer (201 rows for 84 species; 82 of the 84 have 2 or more seasons). Body Length is one class per species ("> 60"). |
| Scorer (`scorer.md`, `spurious.csv`) | By name, the scorer renames **one** category column of each group to the GT trait ("Flight Season FSA" → "Flight Season", "Dispersion behaviour DBD" → "Dispersion Behaviour"). Those columns' scores then count as spurious in scope (672 rows, every one "value differs"). The other category columns fall outside the GT's traits. All GT rows are missed. |

**Verdict**
- **4, source vs GT representation:** the source prints category-by-column scores, while the GT lists the category names whose score is above zero. No pipeline stage folds a group of category columns into one trait. That fold is plan 05 (category groups), which is held back.
- The 672 spurious rows are a by-product. The scorer pairs one category column with the folded GT trait (**5, scorer / remapping**).
- No role or decoding error: every column is read and kept, and the scores are written as printed.
- Guariento2020 is the decoding-flavoured version of this case. Its 0/1 columns were written Yes/No by the yes/no layer where the GT has the legend's meanings, and its generic S1 key (codes 0/0.5/1 for ~20 variables) was pooled into ~25 options per code (`DECODE_gemma_80.txt`).
