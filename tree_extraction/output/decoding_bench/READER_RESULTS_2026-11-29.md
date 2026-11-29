# The gemma column-reading test (run 2026-11-29_2233)

One gemma call per column (gemma4:e4b-it-qat, temperature 0, sequential), 75 columns of the benchmark (Chichorro's
two in-row-key columns set aside), on two retrieval conditions. Everything else was fixed: prompt, gold, settings,
budget (8 passages / 6,000 characters).
- **codes:** the codes-only bundle, as the proposal designed it.
- **combined:** code evidence, header words used to rank, and the abbreviation channel.

The pairing check and the criteria were committed before the run (`src/v24/column_reader.py`). The check was first
tested with no model on the gold: it refuses all 442 wrong pairings built from the papers' own spans and accepts 428
of 442 right ones. I judged the 46 open cases by eye (`reader_labels_2026-11-29_2233.json`). Full list:
`READER_REPORT_2026-11-29_2233.txt`. Nothing is built into the pipeline; held_b is untouched.

## Outcomes by failure category

| Codes the paper defines (180 codes, 7,442 rows) | codes bundle | combined bundle |
|---|---|---|
| right | 124 codes, 5,247 rows (70.5%) | **132 codes, 6,322 rows (85.0%)** |
| retrieval failure: the gold evidence is not in the bundle | **19 codes, 1,351 rows** | 1 code, 19 rows |
| reading failure: the evidence is in the bundle, the model said "not stated" | 3 codes, 4 rows | 2 codes, 3 rows |
| grounding: the check refused a right answer | 22 codes, 679 rows | 20 codes, 207 rows |
| grounding: the check caught a wrong answer | 7 codes, 104 rows | 20 codes, 801 rows |
| decoded, wrong meaning | 5 codes, 57 rows | 5 codes, 90 rows (1.2%) |

| Codes with no printed meaning (57 codes, 1,945 rows) | codes bundle | combined bundle |
|---|---|---|
| correctly unresolved | 26 codes | 30 codes |
| a meaning the check refused | 23 codes | 20 codes |
| **hallucination** (decoded) | 8 codes, 135 rows | **7 codes, 244 rows** |

**Against the criteria fixed before the run** (combined condition):

| Criterion | Result | |
|---|---|---|
| C1 reading: right ≥ 90% of codes with evidence in the bundle | 132 / 174 = 76% | **FAIL** |
| C2 disambiguation: decoded wrong ≤ 3% of codes and ≤ 1.5% of rows | 5 / 180 codes, 90 / 7,442 rows | PASS |
| C3 hallucination: ≤ 2 codes with no printed meaning decoded | 7 | **FAIL** |
| C4 rows right ≥ 83% (production) | 6,322 / 7,442 = 85.0% | PASS |

The codes condition fails C1, C3 and C4.

**Cost:** about 1.7 s and 1,400 prompt tokens per column (median); the largest call was 4.9 s and 2,252 tokens.
The combined condition took 46 calls (29 columns had the same bundle in both conditions) and 88 s in all.

## What it tells us

**Retrieval is no longer the bottleneck.** With the combined bundle, the evidence was missing for one code (Vidal's
"SD"). The codes-only bundle missed 19 codes and 1,351 rows (Guariento's 0/1 legends, Noriega, Forrest, Gathof).
Those were all recovered by header ranking and the abbreviation channel, as step 1 predicted. That condition was
built on this benchmark, though, so it still needs independent confirmation.

**The remaining losses are on the reading side, in four kinds:**

1. **The check refused right answers** (20 codes, 207 rows). These are format mismatches between gemma's answers
   and the check:
   - the meaning includes the code itself: Lizee's "typical generalists (TG) which are…", 8 codes;
   - paraphrased meanings: "narrow" for "narrowly", "within the nests" for "in the nests", "adult" for "adults";
   - pairings the check doesn't read: "CODE (meaning)" (Tonelli's "Nesting patterns 2 (Telecoprid …)"),
     "(…; rank 1)", "are referred as M, P";
   - quotes holding only the code (Taillefer's G).
2. **The check caught wrong readings** (20 codes, 801 rows):
   - gemma attached a neighbouring item's meaning: Tonelli's nest-type items, Uemori2022's two soil cycles swapped,
     Guariento's 0 given 1's meaning;
   - it gave incomplete meanings: Noriega's guild without its size class, 10 codes and 287 rows.

   The check worked here: none of these reached the output.
3. **Decoded wrong** (5 codes, 90 rows):
   - Tonelli's nesting-patterns codes 5, 7, 8, 11 read from the nest-type list, a sibling list with the same
     numbers. The pairing is real, so the check can't see it.
   - Normandin's P given the whole phrase "pollen specialization (oligolectic, polylectic)". It passed the check's
     one-letter abbreviation rule, which is too weak.
4. **Hallucinations** (7 codes, 244 rows). These are identity failures the check can't catch, because the pairing
   it verifies is real:
   - Vidal's fire-recency categories ("category 1: fire occurred 0 to 4 years ago") given to two undefined numeric
     columns;
   - Fiedler's note "obligate (1) or not (0)" given to the Palaearctic column.

   In rows this is worse than production's inventions on the same codes: 148 rows invented plus 54 wrong
   conventions.

**Next to production** (step 0, the same codes): 85.0% of rows right against 83.2%; 1.2% decoded wrong against 1.5%.
Every code left unresolved would be flagged instead of written out as the code. But hallucinations on undefined
codes are not solved: the reader needs an identity judgement the pairing check can't supply.

## Not done

- Nothing was changed after the run; the test failed C1 and C3. The run's findings for the next design are:
  - the check's gaps (a meaning holding its code, "CODE (meaning)", rank and "referred as" pairings, the weak
    one-letter rule);
  - the answer format: the meaning without the code, copied verbatim;
  - an identity question for a legend whose variable differs from the column's.
- The retrieval policy still needs confirming on papers that played no part in designing it, before adoption.
