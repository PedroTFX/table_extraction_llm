# Check v4, offline: results against the fixed criteria (2026-12-01)

**Setup.** Check v4 (`src/v24/column_reader4.py`, commit 1b8c2f4b) is check v3 plus five corrections of an answer's
form. Each corrected answer is judged again by v3's own pairing test. The plan, rules and criteria were fixed before
the run, in `CHECK_V4_PLAN_2026-12-01.md`.

**What was run.** No model and nothing retuned:
- the step 3A readers' frozen answers, rescored;
- the structured bundles, rebuilt and asserted equal to each run's recorded bundle;
- v3 reproduced exactly on the rebuilt bundles, for both readers.

**Files:**
- rescored runs: `reader2_base-{gemma4,granite4.2}-struct_*_v4.json` and their scored files and reports;
- every changed verdict: `CHECK_V4_CHANGES_*.txt`;
- formats, tails and self-test: `READER_CHECK_V4_2026-12-01.txt`;
- criteria, the A2 gate and per-case lists: `CHECK_V4_ANALYSIS_2026-12-01.txt`, from `check_v4_analysis_2026-12-01.py`.

## 1. Against the criteria (gemma reader)

| Criterion | v3 | **v4** | |
|---|---|---|---|
| **C1** (186 codes): at least 168 | 155 (83.3%) | **175 (94.1%)** | **met** |
| v4 accepts everything v3 accepts | – | 0 answers lost | met |
| the 15 wrong answers v3 caught stay refused | – | 15 of 15 refused | met |
| pairing self-test: wrong pairings refused | 442/442 | **442/442** | met |
| pairing self-test: right pairings accepted | 430/442 | 430/442 | met |
| C2, no regression, without A2 | 6 codes, 1.54% | 6 codes, 1.54% | met (unchanged; C2 still fails its own bar without a gate, as before) |
| C2, no regression, with A2 | 0 | 0 | met |
| **C3, no regression, without A2** | 1 | **2** | **not met** |
| C3, no regression, with A2 | 0 | 0 | met |
| granite, same rules | see section 3 | | **not met** (C3 without A2: 0 → 2) |

**By the decision rule fixed before the run, v4 is not carried forward as it stands.** One line fails: the
regression in C3 without a gate. Section 2 gives the cause case by case.

**With the A2 gate, every v4 line passes.** The gemma reader with check v4 and A2 is the first configuration that
passes C1–C4 together:

| gemma reader | C1 (186) | C1 (198) | C2 | C3 | C4 rows right |
|---|---|---|---|---|---|
| v3 | 83.3% FAIL | 78.3% | 6 codes, 1.54% FAIL | 1 PASS | 83.33% PASS |
| v4 | **94.1% PASS** | 88.4% | 6 codes, 1.54% FAIL | 2 PASS | **87.35% PASS** |
| v3 + A2 | 79.6% FAIL | 74.7% | 0 PASS | 0 PASS | 82.95% FAIL |
| **v4 + A2** | **90.3% PASS** (168/186) | 84.8% | **0 PASS** | **0 PASS** | **86.97% PASS** |

C1 with A2 sits exactly on the threshold: 168/186, where at least 168 is required. The gap between 175 and 168 is
the 7 right decodes that A2 removes (Ambsperg's nesting group ×5, Wallon's iridescence ×2).

## 2. Every changed verdict, gemma (23)

**Recovered, all right by eye: 20 of the audit's 20 validator refusals (315 rows).**

| Mechanism (audit) | Rule | Recovered | Output meaning (evidence) |
|---|---|---|---|
| meaning runs past the category | R2 | 10/10, 115 rows | Lizee "typical generalists" etc. (from "… (TG) which are …"); Uemori "below-ground nesting", "above-ground nesting" (rank shape) |
| meaning words altered | R3 | 3/3, 45 rows | "hundreds of workers", "narrowly oligophagous", "adults": the printed words |
| abbreviation with a gloss | R4 | 2/2, 120 rows | Forrest "Oligolectic", "Polylectic" (one cell of the table row; no sibling fits) |
| quote not in the cited passage | R1 | 3/3, 17 rows | Tonelli 7 and 9: citation corrected P3 → P1; Uemori t3c1 2: quote found with the context markers removed, P1 |
| printed shape not recognised | R2 (Keller), R5 (Taillefer) | 2/2, 18 rows | Keller "Species that commonly have both monogyne and polygyne colonies" (v2's naming clause after the cut); Taillefer "Generalist" (cut-off code set aside; abbreviation route) |

**Not counted in C1–C4: Uemori2022 t3c6, 2 codes ("conflicting").** R2 now accepts the text's key ("Aculeata feeding
soil animals" for 1). That is the key the species data follow; the gold keeps both keys, as decided earlier.

**Newly accepted and wrong: 1 code.** Wallon2024 t28c5, code 1, a convention column with 20 rows:
- The reader's meaning was the iridescence legend: "Presence ( 1 ) or absence (0) of Iridescence and Cuticle color".
- R2 cut it to "Presence". "Presence ( 1 )" really is a printed pairing, but of another variable.
- v3 had refused it only because the meaning contained the code, not because of its identity.
- A2 removes it; that is why C3 with A2 stays at 0.

## 3. Granite: the same rules, not retuned

| granite reader | C1 (186) | C2 | C3 | C4 |
|---|---|---|---|---|
| v3 | 134 (72.0%) | 3 codes, 0.78% | 0 | 70.95% |
| v4 | 142 (76.3%) | 3 codes, 0.78% | **2** | 73.86% |
| v3 + A2 | 126 (67.7%) | 0 | 0 | 69.82% |
| v4 + A2 | 133 (71.5%) | 0 | 0 | 72.70% |

**Recovered right readings: 8 codes, 228 rows.** All were checked by eye:
- Forrest oligo and poly (R4);
- Heiva "GO" (R1: P2 → P1);
- Tonelli t7c17 "1" = diurnal (R1: P2 → P3);
- Uemori t3c1 "2" (R1, context markers);
- Wallon t28c10 "Chewing and cutting", "Piercing and sucking" (R2);
- Wallon t35c14 "1" = Presence (R2, the iridescence column itself).

**Newly accepted wrong readings: 2 codes, 31 rows.** Both are Wallon t28c5 codes 1 and 0, the same iridescence legend
as gemma's, on the wrong column. Granite's code 0 meaning was "absence (0) of Iridescence and Cuticle color", which
holds no other code. So a guard on form ("the meaning holds no other code") would not catch it: the error is
identity, not pairing. A2 removes both.

The 3 wrong answers v3 caught for granite stay refused, and no answer that v3 accepted is refused by v4.

## 4. Checktest (no model)

- **Hand-built formats of check v2:** 25 of 25 as expected under v4, the same as v3.
- **Check v3's hand-built cases:** 20 of 24, with the same 4 misses as v3 (its known gaps: three tails of the older
  shapes, and "large paracoprids" for "big").
- **v4's adversarial cases:** 10 of 10. These cover R2 cuts that would hold another code's item, near wordings of a
  neighbouring code's meaning, a gloss on the wrong category, and a cut-off code with the wrong category.
- **Generated tails:** whole meanings accepted 243/250 and tails refused 252/311, identical under v3 and v4. No
  verdict differs.
- In the formats listing the last column is v4, although the shared print routine labels it "v3".

## 5. What the failure means, and the decision it needs

**v4 does what it was designed to do.**
- It recovers all 20 of gemma's refused right readings, and 8 of granite's.
- It accepts no wrong pairing: all 442 self-test cases and all 15 caught wrong answers stay refused.
- It removes nothing v3 accepted.

**The only new errors are 3 wrong-variable readings with correct pairings, all from one Wallon legend.** v3 refused
them by accident of form. Without a gate they raise C3 (gemma 1 → 2, granite 0 → 2), which is still within C3's own
bar of 2 or fewer but is a regression the plan forbade. With A2 they are removed, and nothing regresses.

**The decision is yours.** The plan required no C3 regression with and without A2, so v4 is not carried forward as
it stands. Two ways on:
1. **Judge v4 only as part of v4 + A2.** The new errors are identity errors, which the gate exists to remove, and in
   that configuration every line passes. This changes a fixed criterion.
2. **Look for a principled form guard.** None was found: a guard that catches gemma's case misses granite's code 0.

In either case nothing is adopted. The rules were designed after seeing gemma's 20 cases; C1 with A2 sits exactly on
its threshold; and confirmation on unseen papers is still required.
