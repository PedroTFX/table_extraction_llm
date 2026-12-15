# Where the extraction loses rows — gemma end-to-end run, 2026-12-11

> **Superseded figures.** The exact, exclusive accounting, the corrected figures and seven cases traced from source cell to scorer are in `audit_bundle/README.md`. That accounting sums exactly to 0.3377.
>
> Corrections to this file:
> - Column tags are 0.033, and decisions (tags plus later layers) are 0.040, not 0.034 and 0.041.
> - Noriega's Bonsai loss is the scorer's name pairing, not the statistic.
> - The rounded table below sums to about 0.34.

Run: nimble decides, gemma4:e4b reads text, property_check run 3 (`~/model_tests/e2e_pc3/root_gemma`).
Tables only (`full_run_v24`), 80 tuning papers (Harmon2013 and Normandin2017 left out), repeatable scorer.
Mean F1 0.662, so the loss to the mean is **0.338**. There are 26,449 missed GT rows.

## How it was traced (no model)

1. **Re-assembly.** The run's tables were re-assembled from its saved answers, in a copy of its root (`stage_assemble`, code only). A hook writes each row's source cell into the row: table, column, grid row, raw cell, value written. All 82 CSVs came out identical to the run's own.
2. **Scoring.** The re-assembled rows went through the repeatable scorer. The trace keeps the scorer's own missed GT rows, and its run rows after it renames species and traits.
3. **Tracing each missed GT row to the first stage that lost it.** For each GT trait, the trace finds:
   - the run trait whose values agree with it species by species, better than chance;
   - otherwise the paper's source column (exact cells, or codes that map one-to-one onto the GT values);
   - or a group of category columns.

   Then it checks what the run did with that cell, row, column and table: the tags, kind, relevance, plan and rows written.
4. **Decoder records.** For value misses, the trace reads the decoder's saved record of the cell:
   - the legend entries offered;
   - nimble's code-or-word answer (QK);
   - nimble's choice among the entries.

Loss shares are exact: in each paper a missed row costs 1/(2TP+FN+FP) of that paper, and each paper is 1/80 of the mean.

Scripts and full reports are in this folder: `miss_trace.py`, `miss_report.py`, `decode_diag.py`, `REPORT_gemma_80.txt`, `DECODE_gemma_80.txt`.

## Where the 0.338 goes

| Where the loss comes from | Loss | Main papers |
|---|---|---|
| Spurious rows (FP), not traced here | 0.073 | Schirmel, Kovacs2010, Oliveira, Keller, Viza |
| **Approach / scope:** prose papers. Their rows come from the prose step; this trace covers tables only | 0.038 | Xu, Xia, Ustjuzhanin |
| **Approach / scope:** value or species only in the text | 0.010 | McCune, Taillefer, Torok |
| **Approach / scope:** GT value not printed as the GT writes it (derived, other spelling, layout) | 0.019 | MacDonald, Pessoa, McCravy, Lichtenberg |
| **Approach / scope:** the GT folds category columns into one trait (0/1 or score per category, species × category matrices) | 0.025 | Guareschi, Viza, Wallon, MacDonald, Odanaka |
| **Naming / scoring:** the run has the right values under another trait name | 0.040 | Brant, Mirzaee, Tran, Oliveira, Camargo, Tsai |
| **Decisions (nimble):** column tags | 0.034 | Cao, Renoz, Mirzaee, Kratschmer, Taillefer |
| **Decisions (nimble):** later layers drop a tagged column | 0.007 | Tran, Guareschi |
| **Table layout (MinerU / head reader)** | ~0.017 | Chichorro, Weber, Taillefer |
| **Species step** (one-species papers, rows without a species) | ~0.015 | Luo, Taillefer, Vidal |
| **Decoding:** codes left as codes, wrong meanings | 0.027 | Viza, Kratschmer, Vidal, Uemori, Tonelli |
| **Same meaning, other form:** legend wording vs GT wording, lists kept in one cell, marks, GT typos | 0.025 | Wijas, Kovacs2008, Keller, Wallon |
| Other numbers, other values, fewer copies | ~0.010 | Kovacs2008, Scalercio, Tsai |

Reassigned by hand from the automatic labels:
- **Luo2023 (0.0125):** from "column tags" to "species step". Its table has no species column because the paper has a single species.
- **Weber2023 t5 (0.003):** from "species step" to "table layout". It is a two-column continuation page whose second column lost its name and was tagged none.

## Decoding in detail (0.027, plus 0.010 of wording)

| Cause | Loss |
|---|---|
| The legend list had no entry for the code, so the decoder never saw the cell | 0.0106 |
| Only another variable's entries were offered: code kept 0.0044, wrong meaning written 0.0038, "word" 0.0006 | 0.0088 |
| No legend passage reached the column | 0.0012 |
| **The right entry was offered and nimble did not take it:** QK "a word, not a code" 0.0029; kept the code 0.0018 (mostly Guariento); chose another entry 0.0001 | 0.0048 |
| The yes/no layer wrote 0/1 as Yes/No where the GT has the legend's meaning | 0.0020 |
| Decoded, but the entry is worded differently from the GT | 0.0101 |

Where the legend list missed an entry, the papers do print it, mostly inside legend tables or as list items:
- Kratschmer prints `pl= polylectic` in a table cell.
- Vidal prints `(0) Monodomy` in a supplementary table.
- Tonelli prints `0. No-nester` as a list item.

Guariento's S1 key gives codes 0 / 0.5 / 1 a different meaning for each of ~20 variables. QL rejected all 8 passages (0.99 "none"), so each code was offered about 25 labels pooled from every variable:
- For code 1 nimble usually picks the right label.
- For code 0, whose meaning is the negation ("larva on terrestrial plants"), it keeps the code, or takes another variable's meaning.

## Answers to the question

- **Is decoding failing for lack of reasoning?** Mostly no.
  - Decoding is about 8% of the loss.
  - Within it, cases where nimble had the right legend entry in front of it and got it wrong cost about 0.005 of the mean.
  - Most decoding loss is the right entry never reaching the decoder. It is missing from the legend list, or buried among other variables' entries (pooled generic keys).
- **The reader?**
  - **Partly:** the legend list (gemma's reading plus the unit cutting and selection) misses legends printed in tables and list fragments, about 0.02.
  - **The prose reader's papers:** 0.038 in this tables-only view.
  - **Not species names:** a GT species name differing from the run's costs 0.0003.
- **The decision (nimble)?** About 0.045 in all:
  - column tags and later layers: 0.041;
  - the yes/no layer and decoder choices: the rest.

  It is concentrated: one column tag loses a whole paper. Cao2024 lost its species column, tagged as a trait; frozen had it right, so this is drift or the new question. Renoz2020's species column, named "3" by the head reader, was tagged as a date. Smaller cases:
  - Kratschmer's "ITD" was tagged none, while 16 site-abundance columns became traits;
  - Leong's "Habitat" became a locality;
  - Taillefer's family-label column names were tagged as species.
- **A bad approach?** This is the largest share.
  1. **The GT's representation is one the pipeline never produces:**
     - category columns folded into one trait: 0.025;
     - GT values not printed as written: 0.019;
     - trait names taken from captions or definition tables rather than the column header: much of the 0.040 naming share.
  2. **Structures with no stage that handles them:**
     - one-species experiment papers (Luo, Mirzaee, Tran): about 0.03 together;
     - tables too big for the head reader (Chichorro);
     - continuation pages (Weber, Taillefer).
  3. **Scoring:**
     - the repeatable scorer pairs trait names by values only when a trait has at least 5 species. 1,864 of the 6,689 right-values-wrong-name rows fall under that; Brant2021 scores 0 although its 480 values are all right ("Head.w" = "head width").
     - names that carry a group heading ("Dispersal predictor Body length", Raine) or a statistic ("eye length standard deviation", Camargo) are not paired either.

## Limits

- The labels come from rules (value agreement, source-cell search). About 15 cases were checked by hand against the stage answers and the paper text.
  - Borderline traits can swap between "category columns" and "one coded column".
  - Taillefer's "value only in the text" rows are really codes in family tables that were not joined.
- **One run only:** the gemma run, on today's Ollama install. Frozen v24 differs in places (Cao2024).
- **Coverage:** tables only, and the spurious rows (0.073) are not traced.
- **Scorer:** this is the repeatable scorer; the production scorer (use_llm=True) may pair some of the names in "naming / scoring".
