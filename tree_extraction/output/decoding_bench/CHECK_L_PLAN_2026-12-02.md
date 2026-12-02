# Check L: the pairing check as a model's decision. Plan and criteria (fixed before any run, 2026-12-02)

**Why.** On grit-only the reader transferred (46/48 raw right), but the checks refused 4 right readings. v4's five
rules, shaped on 20 tuning refusals, recovered none of them. The user (2026-12-02) wants the part of decoding that
is overfitted to the tuning papers to be adaptive, and chose the pairing check. So the regex shapes of checks v1–v4
are replaced by one model call that decides whether the passage pairs this code with this meaning.

**Order (the user's):** the usual tuning papers first, then grit-only. The prompt and the code are frozen before the
tuning run. Nothing is tuned between the tuning run and the grit run; a bug fix would be disclosed. held_b is not
spent.

**Frozen, as before:**
- the readers' recorded answers (step 3A: `base-gemma4-struct_2026-12-01_1256`, `base-granite4.2-struct_2026-12-01_1258`;
  on grit-only, the recorded runs of the one-shot test);
- the structured bundles (rebuilt and asserted equal to each run's recorded bundle);
- gold 2026-12-01 and the grit gold, the A2 gate's recorded decisions, checks v3/v4, `column_reader*.py`.

## 1. Check L

**Code keeps only what is not a judgement of the pairing:**
- the answer is "stated" with a meaning and a quote, and the meaning is not the code itself (a code never goes out as
  a value);
- the quote is printed in the bundle (whitespace and case forgiven): the cited passage first, then the others. Each
  passage is tried as shown, as its whole unit, and with its structural-context markers removed. The passage where
  the quote is printed is the citation from then on; it is the passage A2 judges (the contract of
  `CANDIDATE_CONFIG_2026-12-01.md`).

**The model decides the pairing:**
- one call per answer;
- the verifier is gemma4:e4b-it-qat, at temperature 0;
- it sees the column's codes, the code, the reader's meaning and quote, and the passage where the quote is printed;
- it copies the evidence first, then gives a decision:
  - **"yes"** accepts. Differences of form don't count against an answer: plural, word ending, capitals, a gloss or
    description of the same category kept or left out.
  - These three refuse:
    - **"another code's meaning"**;
    - **"not this meaning"**: only part of the meaning, more than it, or the variable's name;
    - **"not given"**.
  - Abbreviations count only as one item of a printed list that no other item fits as well. A code of parts needs
    one category per part.

**What is not applied:**
- no shape, wording or abbreviation rule of v1–v4;
- the meaning goes out as the reader gave it, with no correction.

**Prompt examples:** made up, and checked against every paper before any call. The run stops if one is printed.

**The candidate:** check L alone. "v3 or L" (L judges only what v3 refuses) is reported as a diagnostic, not a
candidate.

Code: `src/v24/column_verifier.py` (tuning), `src/v24/grit_check_l.py` (grit), runner `src/v24/run_check_l.sh`.

## 2. Tuning: criteria (gemma reader; C1 on the 186 codes with a definition in the bundle)

These are check v4's lines, kept so the two checks are judged alike. Two lines are restated for a model's decision.

| | Criterion | v3 for reference |
|---|---|---|
| **C1** | check L accepts at least **168/186** right readings, ungated | 155 |
| **known wrong answers** | all **15** answers v3 caught as wrong are refused (Guariento, Noriega ×10, Vidal ×4) | 15 |
| **pairing self-test, wrong** | at least **438/442** (99%) wrong pairings refused, every accepted one listed | 442 |
| **pairing self-test, right** | at least **430/442** right pairings accepted | 430 |
| **C2, C3** | no regression relative to v3, ungated and with A2. That means no more wrong codes, wrong rows or hallucinated codes. | ungated 6 codes (1.54%), C3 1; with A2 0, 0 |

**The self-test line is looser than v4's 442/442, and that is fixed here before the run.** A model's judgement is not
a rule fitted to that list. C2 and C3 stay the binding safety lines, and they are not loosened.

**Also reported:**
- C1–C4 against their absolute bars (C1 ≥ 90%, C2 ≤ 3% of codes and ≤ 1.5% of rows, C3 ≤ 2, C4 ≥ 83%), with and
  without A2;
- the 20 refusals of the C1 audit recovered, by mechanism;
- the right readings v3 accepts that L refuses;
- every changed verdict, case by case, with L's decision and evidence;
- the decisions on the self-test;
- calls and seconds;
- the granite reader's answers judged by the same verifier, as a diagnostic.

## 3. grit-only: criteria (blind, totals only; a second use, disclosed)

**This is grit-only's second use.**
- The one-shot test (`GRIT_TEST_PLAN_2026-12-01.md`) used it first.
- Only that test's totals were seen; no paper, code, meaning, quote or case. The check was designed without them.
- What is known in advance: v3 refused 4 right readings, and C4 can reach at most 53% because one code is missing
  from the bundle.

**Procedure:**
- The gold, groups and right-meaning rule are unchanged.
- The recorded grit runs of both readers are judged by check L.
- The A2 decisions are reused, applied to the passage L names.
- Totals only, in the format of `GRIT_TEST_TOTALS_2026-12-01.txt`, for v3, L and "v3 or L", with and without A2.

**Check L passes on grit-only (gemma reader, ungated) if all of these hold:**
- C1 ≥ 44/48 (90%);
- C2 passes (≤ 3% of codes and ≤ 1.5% of rows) with no more wrong codes than v3;
- C3 ≤ 2, and no more than v3.

**C4 is reported but is not part of this pass**, because it is capped at 53% by retrieval, which this check can't
change.

**Also reported:**
- with A2;
- raw right;
- L's decisions in total;
- the "printed term, pairing not established" codes L accepts, and how many are right by the GT term. That group
  counts in no criterion.

## 4. Decision

Nothing is adopted on these results alone. If check L passes both §2 and §3, it becomes the candidate pairing check in
place of v3, and adopting it is the user's decision. If a line fails, it is reported as it is, with no repair and no
second grit run.

## Addendum (2026-12-02, after the gemma run and before the granite run): granite4.2:8b as the verifier

**What changes.** At the user's request, the same check is run with granite4.2:8b as the verifier in place of gemma.

**What stays the same:**
- the prompt (`PROMPT_L`), schema and code (only the model and the file names change; the tag is `-granite4.2`);
- the answers and bundles judged;
- the criteria of section 2.

**What this is:**
- gemma's run failed on its own: it said "yes" to almost everything (`CHECK_L_RESULTS_2026-12-02.md`);
- this run tests whether a different model judges the pairing;
- granite reads its own answers here as well (the granite reader's), and that is reported apart.

**grit-only:** run only if every line of section 2 passes with granite. If not, it stays unspent.
