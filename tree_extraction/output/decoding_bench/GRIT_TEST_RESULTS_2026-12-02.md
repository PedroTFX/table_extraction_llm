# One-shot unseen test on grit-only: results (2026-12-02)

**Setup.** The procedure is `GRIT_TEST_PLAN_2026-12-01.md`, frozen before any run (6cbf2653). One bug was fixed
before the run (a63444df, a KeyError); it does not change the procedure.
- Run once on the remote, blind. Only the totals below were read (`GRIT_TEST_TOTALS_2026-12-01.txt`).
- No gold repair, exclusion or tuning after the run.
- **Stopping rule:** the candidate (gemma reader + check v4 + A2) must pass C1–C4.

**One disclosure about the gold.** 116 of the 253 inventory codes were set apart as "a second trait read from a table
column already used". When the GT key maps two traits to the same column, the code keeps the first trait in
alphabetical order. This rule was in the frozen code committed before any run, but not spelled out in the plan's
text. It was not changed after the run.

## 1. The gold's accounting (codes / rows)

| Group | Codes | Rows | Counts in |
|---|---|---|---|
| inventory | 253 (21 papers, 51 coded columns) | | |
| set apart: second trait on a used column | 116 | – | – |
| **definition in the bundle** | **48** | 768 | C1, C2, C4 |
| definition missing from the bundle | 1 | **678** | C2, C4 |
| no printed definition | 13 | 3,578 | C3 |
| printed term, pairing not established | 70 | 1,404 | none |
| compositional | 5 | 60 | none |

Of the 48 codes in the bundle, 22 sit in multi-variable passages. The bundles of all columns match the A2 pairs.

## 2. Results

**Gemma reader:** raw readings right (before any check) on the definitions in the bundle: **46/48 (95.8%)**.

| Configuration | C1 (48) | C2 | C3 | C4 (1,446 rows) |
|---|---|---|---|---|
| v3 | 42 (87.5%) FAIL | 0 PASS | 1 PASS | 631 (43.6%) FAIL |
| v3 + A2 | 37 (77.1%) FAIL | 0 PASS | 1 PASS | 616 (42.6%) FAIL |
| v4 | 42 (87.5%) FAIL | 0 PASS | 1 PASS | 631 (43.6%) FAIL |
| **v4 + A2 (candidate)** | **37 (77.1%) FAIL** (44 needed) | 0 PASS | 1 PASS | **616 (42.6%) FAIL** |

- **A2** removes **5 right decodes (15 rows)**, all in multi-variable passages. It removes no wrong one, because no
  wrong or wrong-variable decode was accepted at all.
- **v4** changes nothing in C1–C4. It newly accepts only 3 codes from the "pairing not established" group, which
  counts in no criterion.

**Granite reader (diagnostic):** raw readings right 41/48 (85.4%).

| Configuration | C1 | C2 | C3 | C4 |
|---|---|---|---|---|
| v3 / v4 | 32 (66.7%) | 0 | 3 FAIL | 41.0% |
| v3 / v4 + A2 | 27 (56.2%) | 0 | 3 FAIL | 40.0% |

A2 removes 5 right decodes for granite too, all in multi-variable passages.

## 3. What it shows

**The candidate fails on unseen papers, so the tuning pass (168/186) does not transfer:**
- C1: 37/48 against the 44 needed.
- C4: 42.6% against 83%.

**The reader transfers. The checker and the gate do not add to it:**
- **Reader:** gemma's raw readings are 95.8% right (46/48). On the tuning set they were 94.1% (175/186: the 11 model
  errors of the C1 audit).
- **Check v4:** its five rules were shaped on gemma's 20 tuning refusals and find no target here. Both checks refuse
  4 right readings (46 raw right, 42 accepted), and v4 recovers none of them.
- **A2:** here it has nothing wrong to remove, so it only costs right decodes: 5 codes, every one in a multi-variable
  passage. That is the risk the review named, a legend that decodes one column correctly while sitting with others.
- **C2:** 0 for every configuration. On grit-only there were no wrong-variable readings like the Wallon and Vidal
  ones of the tuning set.

**C4 is not reachable on this gold.** One code whose definition is missing from the bundle holds 678 of C4's 1,446
rows. Even a perfect reading of all 48 codes in the bundle gives at most 768/1,446 (53%). This is a retrieval miss
on one large column. The criterion is reported as fixed, not re-based. For information only: on the codes in the
bundle, rows right are 616/768 (80.2%) with A2 and 631/768 (82.2%) without.

**Limits of this test, stated as fixed:**
- C1 rests on 48 codes, where one code is 2.1 points.
- The gold is blind and partial: 116 codes set apart, 70 with no established pairing.
- "Right" is judged automatically by the GT's words, so a right reading worded differently from the GT counts as
  wrong. With C2 at 0, that did not show up as wrong accepts.

## 4. Status

- **The candidate is not adopted.** v4 + A2 fails C1 and C4 on the unseen set.
- **v3 stays the baseline.**
- **Not done:** no diagnosis of the 4 refusals or the 5 A2 removals. Looking at them case by case would break the
  blind rule for grit-only, and blind counts by reason were not part of the plan.
