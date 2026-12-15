# Case 6 — Brant2021: right values, a name the scorer cannot pair

**Totals:** TP 0, FN 480, spurious in scope 0 (F1 0, which costs 0.0125 of the mean). The run has all 480 values right.

| Stage | What the files show |
|---|---|
| Source (`source_t8.txt`) | Table 8 is an R data frame: 240 specimens of *Halictus ligatus*. The columns include **Intertegular.d** and **Head.w**, plus site covariates (DDG_15, CV_15, income …). |
| Head reader | The names are kept as printed. |
| Column tags (`decisions.json`) | Intertegular.d → trait (0.985); Head.w → trait (0.991). The covariates are also tagged traits; they fall outside the GT's traits, so the scorer ignores them. |
| Meaning step | No definition shape in the text resolves "Head.w" or "Intertegular.d". The names stay as printed (meaning name = column name). |
| Rows written (`rows_written.csv`) | 240 + 240 rows with **exactly the GT's values** (0.125, 0.215 …), statistic "individual". |
| GT | "intertegular distance" and "head width", 240 rows each, one species. |
| Scorer (`scorer.md`) | No trait rename. Name similarity is 0.63 and 0.67, below the matcher's threshold, and the scorer lists both pairs under "UNRESOLVED NEAR-MISSES". Pairing by values needs **≥ 5 shared species**; this paper has 1. The run rows fall outside the GT's traits, so all 480 GT rows are missed. |

**Verdict:** **5, trait identity / remapping (scorer).** The extraction is right, and the loss is entirely the pairing of names.

Two fixes would each recover the paper:
- **In the scorer:** pair by values when a trait has one species but many rows.
- **In the pipeline:** expand R-style dotted names; the old source/ pipeline did this.

Across the 80 papers, "right values under another trait name" costs 0.040 of the mean. 1,864 of those 6,689 rows are traits with fewer than 5 species.
