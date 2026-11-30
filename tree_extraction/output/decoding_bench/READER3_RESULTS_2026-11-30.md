# Step C: the abbreviation change (check v3 and variant C, 2026-11-30)

**Setup.** This is the last step of the review's reader revision. These were all kept fixed:
- the bundles: header-ranked plus the abbreviation channel, 8 passages / 6,000 characters;
- the gold and the model (gemma4:e4b-it-qat, temperature 0, one call per column);
- criteria C1–C4, unchanged.

Code is in `src/v24/column_reader3.py`. Nothing is built into the pipeline, and held_b is untouched. The open cases
were judged by eye, and each label was checked against that run's own answer (`reader2_labels_C_2026-11-30_0005.json`).

| Reader | What changed |
|---|---|
| base+v3 | the base run's answers with check v3: the check's effect alone |
| C | the base prompt with a disciplined abbreviation paragraph, scored with check v3 |

## 1. Check v3 (no model, tested before the run)

Check v3 is check v2 with two changes. The test output is `READER_CHECK_V3_2026-11-30.txt`.

**1. A disciplined abbreviation rule** (the review's change C).
- The meaning must be one category: a whole item of a printed list of two or more siblings, or the only item of a
  bracket.
- No sibling may fit the code's letters as well.
- A heading or a whole description is refused. For P in "pollen specialization (oligolectic, polylectic)", the whole
  phrase and "pollen specialization" are both refused; "polylectic" is accepted.
- Codes of parts are now read. Each part must start exactly one printed word of a list, and the meaning must be
  exactly those words: "endo.sma" = "small endocoprids" from "large, medium, and small paracoprids, telecoprids,
  endocoprids, and kleptocoprids". Check v2 could not read these at all.

**2. An item start for check v2's "meaning (… code)" shape.** A meaning linked this way must start where its item
starts. Tails such as "nesting (…; rank 1)" cut from "below-ground nesting (…)" are refused.

**Tried first and not kept: the item start everywhere.** On the gold it refused 45 more generated tails, but also 7
right pairings. A first item is introduced by ordinary words ("consist of insectivores (I)", "while shredders (Shr)",
"Similarly, species that … are referred as I, D"). Structure alone can't tell an introducer from the cut-off start of
an item.

| Test | v2 | v3 |
|---|---|---|
| v2's hand-built formats | 25 / 25 | 25 / 25 |
| gold: right pairings accepted | 430 / 442 | 430 / 442 |
| gold: wrong pairings refused | 442 / 442 | 442 / 442 |
| generated: whole meanings accepted | 210 / 217 | 210 / 217 |
| generated: tails refused | 249 / 306 | 249 / 306 |
| new hand-built cases | – | 20 / 24 |

The 4 misses in the new cases are known limits:
- two tails linked by the older shapes (Lizee "generalists (TG)", Keller "colonies … referred as M, P");
- Uemori t3c1 '2': its unit starts at "Hemiptera" because a page break splits the paragraph upstream, so the check
  can't see where the item starts;
- Noriega "para.big": "big" is not printed (the paper says "large"), so it can't be established.

## 2. Results

**Accepted outputs, codes the paper defines** (180 codes, 7,442 rows)

| | base+v2 | base+v3 | C |
|---|---|---|---|
| right | 136 codes, 6,373 rows (85.6%) | 136 codes, 6,373 rows (85.6%) | 136 codes, 6,360 rows (85.5%) |
| check refused a right answer | 16 / 156 | 16 / 156 | 15 / 150 |
| check caught a wrong answer | 19 / 786 | 20 / 820 | 20 / 844 |
| decoded wrong | 6 / 105 | **5 / 71** | 6 / 72 |
| reading failure | 2 / 3 | 2 / 3 | 3 / 16 |
| retrieval failure | 1 / 19 | 1 / 19 | 0 (Vidal SD answered with the code itself, caught) |
| raw readings right | 152 / 6,529 | 152 / 6,529 | 151 / 6,510 |

**Codes with no printed meaning** (57 codes)

| | base+v2 | base+v3 | C |
|---|---|---|---|
| correctly unresolved | 30 | 30 | **39** |
| hallucination | 7 / 244 rows | 7 / 244 | 10 / 183 |

**Against the fixed criteria**

| Criterion | base+v2 | base+v3 | C |
|---|---|---|---|
| C1 right ≥ 90% of codes with evidence in the bundle | 135/174 FAIL | 135/174 FAIL | 136/174 (78.2%) FAIL |
| C2 wrong ≤ 3% of codes (5.4) and ≤ 1.5% of rows | 6 codes FAIL | **5 codes, 0.95% PASS** | 6 codes, 0.97% FAIL |
| C3 hallucination ≤ 2 | 7 FAIL | 7 FAIL | 10 FAIL |
| C4 rows right ≥ 83% | PASS | PASS | PASS (85.5%) |

**Cost of C:** 1.5 s and 1,447 prompt tokens per column (median), 225 s in all. One runaway call took 100.6 s, as
in variant A.

## 3. What it tells us

- **The check change works as designed.** Normandin's whole-phrase answer for P (34 rows) is now caught, so base+v3
  passes C2 again with no right answer lost.
- **The prompt change did not reach the answers it targeted.**
  - Noriega: gemma still answered "endocoprids" for every endo.* code, quoting "endocoprids (dwellers)". It did not
    use the size list, though that passage was in the bundle.
  - Normandin: gemma still gave the whole "pollen specialization (oligolectic, polylectic)" phrase for both codes.

  Raw readings did not improve (151 against 152 codes right). The check now catches both errors, but the reading
  itself did not change.
- **C's other effects are side effects, mixed:**
  - it said "not stated" more often on undefined codes (39 correctly unresolved against 30);
  - Fiedler's "obligate" hallucination went;
  - Wallon's iridescence 'Presence' / 'absence' came back on the diurnal and phytophagous columns (4 codes), as with
    variant A, so hallucinations rose to 10;
  - one more Tonelli nest-type item was decoded wrong ('10', 1 row).
- **C is not carried forward.** base+v3 (base prompt, check v3) is the best reader so far: 85.6% of rows right
  against production's 83.2%, and C2 and C4 pass. C1 (77.6%) and C3 (7) still fail.

## 4. Where the reader stands after the whole revision

- **Two things block the criteria.**
  1. **Target identity (C3, and most decoded-wrong codes).** All 7 remaining hallucinations, and the Tonelli
     nest-type decodes, are real pairings from a legend for another variable. Neither the pairing check nor an
     in-prompt identity answer (variant B) separates them.
  2. **Reading (C1).** Raw readings reach 87% of the denominator. Even a perfect check can't reach 90% while gemma
     answers Noriega's codes of parts with the guild alone (10 codes) and swaps Uemori's soil cycles (printed both
     ways in the paper).
- **Not done:** the independent retrieval confirmation on papers that played no part in the design. It is still
  required before adoption.
