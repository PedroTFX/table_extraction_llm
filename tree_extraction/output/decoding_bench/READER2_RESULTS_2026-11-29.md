# Reader revision: check v2, variant A and variant B (runs 2026-11-29)

**Setup.** This follows the review's order. The combined bundles were kept fixed: header-ranked plus the
abbreviation channel, 8 passages / 6,000 characters. These were also fixed:
- the gold (77 columns, 247 codes) and the model (gemma4:e4b-it-qat, temperature 0, one call per column, sequential);
- criteria C1–C4 of `column_reader.py`, unchanged; C1 and C3 kept as pass/fail.

Code is in `src/v24/column_reader2.py`. Nothing was tuned after the runs, nothing is built into the pipeline, and
held_b is untouched.

| Reader | What changed | Run |
|---|---|---|
| base | the frozen reader, check v1 | 2026-11-29_2233 (earlier) |
| base+v2 | the same answers, check v2 | rescore, no model |
| A | output contract: the meaning without the code, a quote, the passage | 2026-11-29_2306 |
| B | A plus an explicit identity answer ("this column" / "another variable" / "cannot tell") with identity evidence; the identity evidence must be printed in the passages, header or caption | 2026-11-29_2310 |

I judged the open cases by eye (`reader2_labels_*.json`). In my first pass I copied labels from one reader to another
whose answers differed. I corrected three before the final scoring:
- Gathof 0/1 is right in base+v2;
- Wallon t35c14 is right in A and B;
- Tonelli t7c14 '5' is right in base+v2 and A.

Every labelled case was then checked against that reader's own answer. Full lists: `READER2_REPORT_*.txt` and
`reader2_scored_*.json`.

## 1. The validator test (no model, before the runs)

`READER_CHECK_V2_2026-11-29.txt`:
- **Hand-built formats** (taken from the base run's answers): 25 of 25 as expected. There are 16 right and 9 wrong;
  v1 refused 9 of the 16 right ones.
- **The gold challenge set:**
  - right pairings accepted: 430 of 442 (v1: 428);
  - wrong pairings refused: still 442 of 442.
- **One loosening caught before any run.** The first naming-clause rule admitted 2 of the 442 ("2) little depth and 3)
  great depth"). It was tightened so that the code must close the clause.
- **Still refused (12):**
  - Keller's "M: species that are primarily monogynous. P: …", where the gold meaning starts mid-clause;
  - Uemori's rank inside a longer bracket.

**A gap the run exposed.** The challenge set had no truncated item. In the run, check v2 accepted one wrong reading
through the new "meaning (… code)" shape:
- the paper prints "primary predators feeding on Hemiptera, Lepidoptera, Orthoptera, and pollinator Hymenoptera
  (rank 2)";
- gemma answered "Hemiptera, Lepidoptera, Orthoptera, and pollinator Hymenoptera", which is the prey, not the
  category.

The pairing is local and real, but the meaning is the tail of the item. That one code is what tips C2 (below).

## 2. Results

**Accepted outputs, codes the paper defines** (180 codes, 7,442 rows)

| | base (v1) | base+v2 | A | B |
|---|---|---|---|---|
| right | 132 codes, 6,322 rows (85.0%) | **136 codes, 6,373 rows (85.6%)** | 129 codes, 5,882 rows (79.0%) | 127 codes, 6,123 rows (82.3%) |
| check refused a right answer | 20 / 207 | 16 / 156 | 23 / 661 | 20 / 387 |
| identity refused a right reading | – | – | – | 5 / 17 |
| check caught a wrong answer | 20 / 801 | 19 / 786 | 18 / 794 | 18 / 816 |
| decoded wrong (wrong legend) | 5 / 90 | 6 / 105 | 6 / 73 | 6 / 73 |
| reading failure ("not stated" with the evidence present) | 2 / 3 | 2 / 3 | 3 / 13 | 4 / 26 |
| retrieval failure | 1 / 19 | 1 / 19 | 1 / 19 | 0 (Vidal SD answered "not stated" as a meaning, caught) |

**Raw readings, before any check** (the model's own meaning, judged by meaning)

| | base+v2 | A | B |
|---|---|---|---|
| right, all 180 defined codes | 152 codes / 6,529 rows (87.7%) | 152 / 6,543 (87.9%) | 152 / 6,527 (87.7%) |
| right, the 174 codes with evidence in the bundle | 151 (86.8%) | 152 (87.4%) | 151 (86.8%) |
| codes with no printed meaning where the model stated one | 27 of 57 codes / 946 rows | 29 / 1,287 | **15 / 728** |

**Accepted outputs, codes with no printed meaning** (57 codes, 1,945 rows)

| | base (v1) | base+v2 | A | B |
|---|---|---|---|---|
| correctly unresolved | 30 | 30 / 999 rows | 28 / 658 | **41 / 1,176** |
| caught by the check | 20 | 20 / 702 | 18 / 1,096 | 8 / 631 |
| **hallucination** (decoded) | 7 / 244 | 7 / 244 | 11 / 191 | 8 / 138 |

**Against the fixed criteria**

| Criterion | base (v1) | base+v2 | A | B |
|---|---|---|---|---|
| C1 reading: right ≥ 90% of codes with evidence in the bundle | 132/174 (75.9%) FAIL | 135/174 (77.6%) FAIL | 129/174 (74.1%) FAIL | 126/174 (72.4%) FAIL |
| C2 wrong ≤ 3% of codes (5.4) and ≤ 1.5% of rows | 5 codes, 1.2% PASS | 6 codes, 1.41% **FAIL** | 6 codes, 0.98% **FAIL** | 6 codes, 0.98% **FAIL** |
| C3 hallucination ≤ 2 codes | 7 FAIL | 7 FAIL | 11 FAIL | 8 FAIL |
| C4 rows right ≥ 83% | 85.0% PASS | 85.6% PASS | 79.0% FAIL | 82.3% FAIL |

**C1's denominator** (a reporting clarification; the criterion is unchanged). 174 of the 180 codes have their gold
evidence in the bundle. The six left out:
- Tonelli t7c13 '8', '5', '7' and '2', and t7c14 '0': the nesting-patterns list was not in the 8 passages;
- Vidal t11c7 'SD': not retrieved.

Tonelli t7c13 '2' is still read right by base+v2 and B, from a different printed pairing the gold doesn't list
("Nesting patterns 2 (Telecoprid medium-little sized)"). It stays outside the denominator as fixed; counting it would
give 136/175 and change no verdict.

**Cost per column call:**

| Reader | Median | Largest | Total |
|---|---|---|---|
| base | 1.7 s, 1,400 prompt tokens | 4.9 s | |
| A | 1.5 s, 1,387 tokens | 104 s | 234 s |
| B | 2.1 s, 1,503 tokens | 6.6 s, 3,152 tokens | 188 s |

A's 104 s call was a runaway answer: Viza t7c34, 14,425 output tokens.

## 3. What each change did

**Check v2, with the answers unchanged.**
- It now accepts four right readings that v1 refused:
  - Uemori t3c1 '1' and '3' (the rank pairing);
  - Tonelli t7c13 '2' ("CODE (meaning)");
  - Keller "I, D" (the naming clause).
- Rows right went from 6,322 to 6,373.
- It admitted one wrong reading, the truncated Uemori t3c1 '2' above. That is the sixth wrong code, and C2's limit
  is 5.4.
- The remaining 16 refused-right codes:
  - 8 are Lizee's meanings, which include their own code;
  - 6 are paraphrases of the quote: Arnan ×4 ("within the nests" for "in the nests"), Korosi "narrow" for
    "narrowly", Taillefer "adult" for "adults";
  - Taillefer's G has a quote holding only the code;
  - Keller's "M, P" is a naming clause the check doesn't read.

**Variant A (output contract).** The model's readings are no better: 152 raw right in both. Accepted outputs got
worse:
- right fell from 136 to 129 codes and from 6,373 to 5,882 rows;
- refused-right rose from 156 to 661 rows.

Gemma did not keep the contract:
- quotes holding only the meaning, without the code: Graf ×5 (479 rows) and Espinosa 'nog';
- quotes re-typed so they are no longer printed as written: Arnan ×5 and Tonelli t7c17, plus Viza and Vidal among
  the undefined codes;
- Lizee's meanings still carry their code.

Hallucinations rose from 7 to 11. The shorter meanings made a neighbouring legend pass the check: Wallon's diurnal and
phytophagous columns got iridescence's 'Presence' / 'absence', four codes. In base the whole phrase had been caught.

**Variant B (A plus target identity).**
- **The identity answer never disagreed with a stated reading.**
  - All 192 stated answers said "this column".
  - "another variable" (19 codes) and "cannot tell" (24) came only with "not stated".
- **The gate therefore blocked no wrong reading.** It refused five right ones: Ambsperg t0c5, where the identity
  evidence "Nesting group∗" is not printed as typed.
- **Every cross-variable error it was meant to stop passed with "this column":**
  - Tonelli's nest-type items (4 codes);
  - Vidal's fire categories on t11c8 and t11c9;
  - Wallon t28 (4 codes);
  - Uemori t3c1 '2' and Normandin P.
- **What B did change was the model's willingness to answer "not stated".**
  - On codes with no printed meaning, it stated a meaning for 15 codes instead of 29.
  - Correctly unresolved rose from 28 to 41.
  - Hallucinations fell to 8, against a limit of 2. Fiedler and Vidal t11c14 went; Vidal t11c9 '1.0' is new, and
    Wallon t28 ×4 stayed from A.

  That is a prompt effect, not an identity judgement. On defined codes, B lost Forrest poly/oligo and Graf t8c2 A to
  the check.

**C1 cannot pass from the check alone.** Raw readings reach 151 of 174 (86.8%). The 23 raw misses inside the
denominator:

| Codes | Rows | What happened |
|---|---|---|
| Noriega, 10 codes | 287 | the guild without its size class ('endocoprids' for endo.sma); this is the abbreviation case |
| Tonelli t7c13 '10', '11' and t7c14 '1' | | items of the sibling nest-type list |
| Uemori t3c6 ×2 | 62 | a conflict printed in the paper: the text gives "detritivorous cycle … rank 1" and "herbivorous cycle … rank 2", while Table 2 prints "1. herbivorous cycle 2. detritivorous cycle". Gemma followed the text; the gold follows the table, as the GT does. Counted wrong here; counting them right changes no verdict. |
| Normandin O/P | | the whole phrase "pollen specialization (oligolectic, polylectic)" |
| Uemori t3c1 '2' | | the truncated item |
| Guariento '0' | | given 1's meaning |
| Wallon t35c14 | | the whole phrase, in base |
| Ambsperg P, Keller "I, D^b" | | "not stated" |

## 4. Where this leaves the reader

- **None of the three passes the fixed criteria.** C1 and C3 fail for all of them; C2 now fails by one code for all.
- **base+v2 has the best accepted output** (85.6% of rows right; production is 83.2%). Its C2 failure is the
  truncated-item gap in the check.
- **A and B are not carried forward.**
  - A lowers accepted output without improving the reading.
  - B's identity answer adds nothing as a gate, because the model restates its own reading as "this column".
  - The one useful effect, fewer stated meanings on undefined codes, came with five refused right readings and still
    8 hallucinations.
- **Target identity remains the unsolved part.** All the hallucinations and most wrong legends are real pairings
  from a legend for another variable. An in-prompt self-report cannot separate them. A judgement that could would
  need to be made apart from the reading (a separate call that sees the legend's sentence and the column's header,
  not the reading). That is a design idea only. The column-identity route of 2026-11-27 failed at precision 0.69
  (`IDENTITY_ROUTE_RESULT_2026-11-27.md`), so it should not be assumed to work.

**The next step in the review's order is the abbreviation interpretation change.** Since identity did not improve,
it would be measured on base+v2 (base prompt, check v2), so its effect stands alone. It addresses:
- Noriega (10 codes, 287 rows);
- Normandin O/P;
- the weak one-letter abbreviation rule.

Before that run, the validator would need the missing challenge, and the check would have to pass it with the 442
kept:
- truncated items built from the gold (an item's tail paired with its code), which must be refused;
- the rule would be that a meaning starts where its item starts.

That is a change to the check prompted by this run. It would be tested with no model, like v2, before any gemma call.

**Still required before adoption:** independent confirmation of the combined retrieval policy on papers that played
no part in designing it.
