# Check L (the pairing check as a model's decision): tuning results (2026-12-02)

**Setup.** The plan is `CHECK_L_PLAN_2026-12-02.md`, and the prompt and code were frozen before the run (7680278a).
- **Run:** once on the remote, on the frozen step-3A answers of both readers, plus the gold's pairing self-test.
- **Verifier:** gemma4:e4b-it-qat.
- **Calls:** 215 (gemma's answers), 164 (granite's answers) and 880 (self-test); 7 minutes of model time in all.
- Nothing was changed after the run.
- Files: `CHECK_L_ANALYSIS_2026-12-02.txt` (every changed verdict), `CHECK_L_SELFTEST_2026-12-02.txt`,
  `CHECK_L_CHANGES_<run>.txt`, `checkL_run_*`, `reader2_scored_*_L*.json`.

## 1. Results (gemma reader; C1 on 186 codes)

| Configuration | C1 | C2 wrong codes (rows) | C3 | C4 |
|---|---|---|---|---|
| v3 | 155 (83.3%) | 6 (1.54%) | 1 | 83.33% |
| **check L** | **173 (93.0%)** | **19 (6.46%)** | **15** | 87.54% |
| v3 or L | 174 (93.5%) | 19 (6.46%) | 15 | 87.70% |
| v3 + A2 | 148 (79.6%) | 0 | 0 | 82.95% |
| check L + A2 | 166 (89.2%) | 12 (4.62%) | 3 | 87.16% |

**Criteria fixed before the run:**

| Line | Result | |
|---|---|---|
| C1 ≥ 168/186 | 173 | PASS |
| known wrong answers: all 15 refused | **2/15 refused** | FAIL |
| self-test: wrong pairings refused ≥ 438/442 | **249/442** | FAIL |
| self-test: right pairings accepted ≥ 430/442 | 428/442 | FAIL |
| C2, C3 no regression, ungated | 19 codes / 506 rows (v3 6 / 121); C3 15 (v3 1) | FAIL |
| C2, C3 no regression, with A2 | 12 codes / 362 rows (v3 0 / 0); C3 3 (v3 0) | FAIL |

**Granite reader (diagnostic, same verifier):**
- C1 134 → 153;
- C2 3 → 4 codes;
- C3 0 → 3;
- with A2: C1 144, C2 1, C3 0.

## 2. What it shows

**Check L recovers right readings, but it does not refuse anything.**
- **Recall:** it recovers 21 of the 22 right readings v3 refused (342 of 359 rows). That's every mechanism of the C1
  audit, with no rule shaped on any case.
- **Verdicts on gemma's 215 answers:**
  - "yes" 211;
  - "another code's meaning" 2;
  - "not this meaning" 2.
- **The one answer v3 accepted that L refused was right:** Vidal t12c5 "1.0" = "Small", from `(1) Small`. L gave
  `(2) Medium` as evidence.

**What it accepts:**
- **The same meaning for several codes:** Scalercio t1c8 gets "the first month when adults emerge" for codes 2, 3, 4
  and 5.
- **A meaning the quote doesn't hold:** Vidal t11c10/t11c11 gets "Insects" and "Sugary liquids" for quotes `(0) No` and
  `(1) Yes`.
- **Sentences around undefined codes:** Cao "M3 showed the reverse pattern".
- **A variable's name, or a whole list:** Wallon "Period of activities with Day"; Normandin "pollen specialization
  (oligolectic, polylectic)". The prompt names both of these as refusals.
- **Code-of-parts cases:** Noriega, 10 codes. The prompt also names these as refusals.

**The model finds the pairing but defers to the answer it is shown.** In the self-test it accepted 193 wrong
pairings.
- **In 149 of them, its own evidence shows the code with its right meaning, not the proposed one.**
- Example: for "W = soil", the quote is `S, soil; W, wood`. L's evidence is `W, wood`, and its decision is still "yes".

This is the pattern seen before: a reader's self-reported identity said "this column" for all 192 answers, and in
step 3B the gate's rejections contradicted its own evidence. A yes/no question about a shown answer is not a
judgement for this model.

## 3. Status

- **Check L is not carried forward. v3 stays the baseline**, and v4 + A2 stays the unadopted candidate.
- **grit-only is not run** (plan §4). Its second use is kept for a design that passes the tuning lines.

**A design the evidence points to (not built, not tested): a blind reading.**
- The verifier is not shown the reader's meaning. It reads the code's meaning from the cited passage on its own.
- An answer stands only when the two readings agree.
- Why: the 149 cases show the model finds the right pairing when it isn't steering towards a shown answer.
- It still needs a way to judge agreement that is not a wording rule.
- The self-test (wrong pairings of the form "x = y's meaning") can measure it in about 5 minutes before anything else
  is spent.
