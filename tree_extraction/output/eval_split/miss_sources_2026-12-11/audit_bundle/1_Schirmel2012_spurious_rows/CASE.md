# Case 1 — Schirmel2012: the largest spurious-row case

**Paper totals (gemma run, tables only):** TP 184, FN 11, spurious in scope 506. That puts F1 near 0.42. Spurious rows cost this paper 0.0071 of the mean, the largest such cost in the 80 papers.

| Stage | What the files show |
|---|---|
| Source (`source_t1.txt/.html`) | Table 1 has two sections. **Carabid beetles** has the trait columns Body size [mm], Dispersal and Feeding. Further down, a row **Spiders** starts a second section with its own trait headings: **Body size [mm], Ballooning, Hunting**. |
| Head reader (`head_reader.json`) | Head rows 0–2. The column names come from the beetle section: col 6 "life-history traits Body size [mm]", col 7 "Dispersal", col 8 "Feeding". The Spiders heading row is read as a body row. |
| Tags / kind / relevance (`decisions.json`) | Cols 6–8 are tagged as traits and the species column as species. Nothing is dropped. |
| Rows written (`rows_written.csv`) | Every species row gives 3 rows, spiders included. A spider's **Ballooning** value ("very common", "uncommon") is written as **"Dispersal"**, and its **Hunting** value ("wanderer") as **"Feeding"**. |
| GT (`gt_rows.csv`) | 65 carabid species × 3 traits = 195 rows. **No spider is in the GT.** |
| Scorer (`scorer.md`, `spurious.csv`) | A run row is spurious in scope when the GT has its trait name. The spider rows carry "Body size", "Dispersal" and "Feeding", all GT names, so 495 of the 506 spurious rows are spiders. The other 11 are value differences. |

**The 11 value differences**
- 9 are the cell "collembola" against the GT's "collembola specialist". The trait-definition table prints the category as "Collembola specialist"; the data table prints "collembola".
- 2 are GT errors. Chlaenius tristis is printed **flying** (the GT says flightless), and Harpalus solitaris is printed **phytophagous** (the GT says generalist).

**Verdict**
- **1, read / extract.** A mid-table section heading that redefines the columns isn't taken as new column names. As a result the spiders' Ballooning and Hunting values go out under the beetle names.
- **4, source vs GT representation.** The GT leaves out the spider half of the table. Even correctly named, the spiders' "Body size" rows (165 of the 495) would still count as spurious, because the GT has that trait for beetles only.
- **4 / GT error** for the 11 value differences.
- No decoding or role decision is involved.
