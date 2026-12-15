# Case 5 — Eckert2023: a decoder decision error with the right legend entry offered

**Paper totals:** TP 914, FN 355, spurious in scope 366 (F1 about 0.72). Two columns of table 4 are the case:

| Column | GT rows | Matched | Missed |
|---|---|---|---|
| Forage strategy | 129 | 30 | 99 |
| Habitat position | 228 | 71 | 157 |

Each missed value also leaves a spurious row: the same species and trait, carrying the code.

| Stage | What the files show |
|---|---|
| Source (`source_t4.txt`) | The cells hold abbreviations: "GenForager", "Pred", "Sap"; "Soil", "Litter", "Veg". |
| Legend (`decode.json`, passage u23) | "Abbreviations: GenForager = Generalist forager, Pred = Predator, Sap = Saprovore, Soil = soil-dweller, Litter = litter-dweller, Veg = vegetation-dweller." It is offered to both columns, with an explicit entry for every code. |
| Head reader / tags / relevance | Both columns are named as printed, tagged traits and kept. |
| Decoder: QK "code or a word?" | **GenForager: code 0.474 / word 0.526** (a near coin flip) → kept. Pred: code 0.945 → "Predator". Sap: code 0.972 → "Saprovore". **Litter: word 0.999** → kept. **Soil: word 0.995** → kept. Veg: code 0.958 → "vegetation-dweller". |
| Rows written | "GenForager", "Litter" and "Soil" are written as printed. The others are decoded. |
| GT | Generalist forager, Litter-dweller, Soil-dweller … |
| Scorer | Same species and trait, other value. It counts one miss and one spurious row (in scope) for each. |

**Verdict:** **3, decoding (a nimble decision).**
- The right entry was offered for every code, and nimble answered "a word" for three of them.
- The QK question asks whether the cell is "a word written out that the paper explains". "Litter" and "Soil" *are* English words, so the question invites "word" even though the paper defines them as abbreviations.
- Across the 80 papers, cases like this, nimble wrong with the right entry offered, cost about 0.005 of the mean (`DECODE_gemma_80.txt`). Eckert is the largest QK "word" case, at 198 rows.
