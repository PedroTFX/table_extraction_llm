# Why the reader keeps failing: model limit or missing text? (2026-11-30)

**Scope.** The 30 codes that block the reader:
- the 23 reading misses inside C1's denominator, where gemma's own reading is wrong or "not stated" with the gold
  evidence in the bundle;
- the 7 hallucinations.

They are taken from base+v3 (base prompt, check v3).

**Method.** For each failing column I rebuilt exactly what gemma saw: the same bundle as the run (verified), the same
prompt, the header and example rows. Then gemma4:e4b was asked again three ways:
- **B0:** the same prompt. All 30 answers repeat exactly, so the failures are deterministic, not noise.
- **B1:** only the passage(s) holding the gold evidence (the reading misses).
- **B2:** the passage gemma had quoted removed (the hallucinations).

Files: script `reader_diag_2026-11-30.py`, full log `reader_diag_2026-11-30.txt`. Prompts are on the remote in
`~/decode_diag_2026-11-30/`. No model was tuned and nothing was changed in the pipeline.

**A bigger model could not be tried.** Both nimble tags on the remote (9B) and tev1 accept only yes/no decision
calls ("does not support chat"), and gemma4:e2b is smaller. Testing a larger reader means downloading a new model.

## The answer: mostly the text is there; the model picks the wrong passage

| # | What happens | Codes | Rows | Who |
|---|---|---|---|---|
| 1 | **The right text is in the bundle; gemma picks a look-alike legend for another variable.** Given the right passage alone, it reads every one right. | 6 | 551 | Guariento '0' (378 rows), Fiedler '1' (123), Tonelli t7c13 '10' '11', t7c14 '1', Uemori t3c1 '2' |
| 2 | **The right text is present; gemma can't make the inference, even with the passage alone.** | 12 | 331 | Noriega ×10, Normandin O/P |
| 3 | **The meaning is not printed for this column; gemma fills in from the only numbered legend.** | 6 | 121 | Vidal t11c8, t11c14 |
| 4 | **The paper prints two opposite keys.** | 2 | 62 | Uemori t3c6 |
| 5 | **The column has no header (upstream).** | 2 | 13 | Wallon t35c14 (and t28c5 / t28c11 in A and C) |
| 6 | **The code is printed glued to a mark.** | 2 | 3 | Ambsperg "†P", Keller "I, D^b" |

**1. A look-alike legend for another variable.** This is selection under distraction, not inability to read.
- **Guariento '0':** the bundle holds eight "0 – … ; 1 – …" legends, one per variable. Gemma gave '0' the meaning of
  '1' from the right legend. Alone, that legend is read right.
- **Fiedler:** the passage says regions are "noted as a binary variable" and that obligacy is "in another column".
  Gemma still took "obligate (1) or not (0)" for the column headed 'Palaearctic'.
- **Tonelli t7c13 ('Nesting patterns'):**
  - gemma read items from the nest-type list, which is numbered 1–11 too;
  - the bundle also holds rows that name the column itself: "Nesting patterns 8 (Paracoprid with small body size
    …)", "Nesting patterns 5 (…)";
  - the section headings ("## 5) Nesting patterns") are separate units, apart from their lists.
- **Tonelli t7c14 '1':** gemma misaligned the numbered list when the nest-depth and distance legends ("0=…; 1=…")
  sat next to it.
- **Uemori t3c1 '2':** gemma chose the page-split prose over the table row "2. primary predators".

**2. An inference gemma can't make.** This is a real reading limit of the 4B model.
- **Noriega:** alone, gemma answered "endocoprids (dwellers) combined with the average body size of each species". It
  understands that the size is part of the code but does not resolve sma / med / big to small / medium / large.
- **Normandin:** alone, it answered "not stated" for P and O, though "pollen specialization (oligolectic,
  polylectic)" is the passage.

**3. A meaning that is not printed.** The paper maps the numbers in a supplement table it does not print.
- The headers are the data's own abbreviations, 'rec' and 'pol'.
- The fire-recency categories are printed twice. Removing one passage, gemma took the other.
- The example rows show ant species ("Amblyopone gaetulica -> 1.0"). A fire-recency category describes a plot, not a
  species, and the 4B model does not use that clue. The right answer is "not stated".

**4. Opposite keys.** The text has detritivorous = rank 1; Table 2 has "1. herbivorous cycle". Gemma followed the
text. Given the table alone, it reads both codes right. Neither reading is wrong as reading; the paper contradicts
itself.

**5. A missing header.** The column's header is just "1" (a continuation table that prints none). With no identity,
gemma takes the caption's iridescence legend. With the caption removed, it says "not stated" (B2, Wallon t28).

**6. A glued mark.** The value carries a mark the legend doesn't: the dagger in "†P", and "^b". Gemma says "not
stated" even alone. These are upstream value-cleaning cases.

## Vidal2023 after adding its supplement S2 (same day)

**What was done.**
- The user supplied `Vidal2023_S2.docx`. It was copied to the remote and MinerU rebuilt `Vidal2023_full.md` (S2
  appended after S1).
- The old part of the markdown is byte-identical, so Vidal's table numbers are unchanged. The new files were copied
  back to this PC; nothing is committed on either machine.
- S2's Table S3 (ants) and Table S4 (bees) print every Vidal trait code:
  - foraging strategy: (1) Individual, (2) Group, (3) Collective;
  - worker polymorphism: (1) Low, (2) Medium, (3) High;
  - diurnality: (1) Non-strictly diurnal (NSD), (2) Strictly diurnal (SD);
  - seeds / insects / sugary liquids: (0) No, (1) Yes;
  - bee nesting site 0–3, body size 0–3, tongue length 1–2.

**The gold.** All 25 Vidal codes now have a printed meaning (they were undefined or conventions). The retest used an
in-memory revision; the shared gold file is unchanged (`vidal_retest_2026-11-30.py`, `NEW`).

**Retest:** the base prompt with check v3, gemma4:e4b, with the combined bundle rebuilt on the new markdown
(`vidal_retest_2026-11-30.txt`). The 15 open cases are judged by eye: all wrong.
- **Now right:** diurnality NSD and SD, and liquids '0'.
- **Still wrong:** gemma still gives the fire-recency categories to 'rec' (t11c8) and 'pol' (t11c14). They now count
  as decoded wrong (6 codes, 121 rows) instead of hallucinations.
- **Retrieval brought in few of S3/S4's rows:**
  - for 'rec' and 'pol', no S3/S4 row at all;
  - for the other columns, only each trait's first row. The later categories sit on rows of their own ("(1) Yes",
    "(2) Group") with no trait name.

| Benchmark, base+v3 | before | after (Vidal with S2, revised gold) |
|---|---|---|
| C1 right, codes with evidence in the bundle | 135 / 174 (77.6%) FAIL | 138 / 182 (75.8%) FAIL |
| C2 decoded wrong | 5 codes, 0.95% of rows PASS | **11 codes (limit 6.1), 2.43% of rows FAIL** |
| C3 hallucinations | 7 FAIL | **1 (Fiedler) PASS** |
| C4 rows right (bar: production's 83% on the old gold) | 85.6% PASS | 81.7% FAIL |

Production's own rate on the revised gold has not been computed. The 83% bar was measured on the old gold.

**Probe: Tables S3/S4 given directly, no retrieval** (`vidal_probe_2026-11-30.txt`).
- Given only the trait's own rows, gemma reads 14 of the 24 codes it was given; given the whole table, 12.
- 'rec' gets Individual / Group / Collective and 'pol' gets Low / Medium / High, so those two fail on retrieval, not
  reading.
- But it says "not stated" for seeds, sugary liquids, body size and tongue length in at least one condition, even
  with exactly the right rows. That is unreliable reading of this multi-row layout.

**So for Vidal:** the missing document was real. Adding it turns its 6 hallucinations into decoded-wrong codes until
retrieval brings Table S3/S4's rows into the bundle. Even then, gemma's reading of continuation rows is not reliable.

## What this means

- **Is the text really present?** For 22 of the 30 codes, yes: groups 1, 2, 4 and 6. For 6 codes it is not (Vidal),
  and for 2 the column's identity is lost upstream (Wallon).
- **Is it the model's limit?** Partly, in two different ways:
  - **Distraction (group 1, 551 rows, the largest by rows).** Gemma reads the right legend correctly when it is
    alone, but picks a look-alike one among eight passages. It also ignores explicit identity clues in the text:
    "in another column", a row literally named "Nesting patterns 8", species-level example rows. A larger model
    would likely do better here, but that can't be tested with the models on the remote.
  - **Inference (group 2, 12 codes).** Composing "endo.sma" or mapping a letter to one of two named categories
    fails even with the passage alone. This is a firmer 4B limit.
- **Not the model** (groups 4–6, 6 codes, 78 rows): a paper contradiction, upstream headers and marks on values.
- **Why identity fixes have failed so far.** In-prompt identity (variant B) and the pairing check both look at one
  reading at a time. The failures in group 1 come from choosing among several real legends. B1 shows that when the
  choice is removed, the reading is right. A design that judges each candidate legend on its own before reading
  (one passage per question) would target exactly this. That is only a hypothesis from this diagnostic, not a
  tested result; the column-identity route of 2026-11-27 (precision 0.69) is a caution.
