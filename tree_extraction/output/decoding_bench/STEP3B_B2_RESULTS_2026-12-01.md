# Step 3B, design B in two calls (gemma, 2026-12-01): stop rule not met, A2 frozen

**Setup.** As fixed in `STEP3B_B2_PLAN_2026-12-01.md` (commits 4066f4e3, 61571c0c, 15cc3263) before the run:
- **Call 1** copies the marked legend's label, its source and scope. It sees the passage, not the column.
- **Code** classes the copied label. An empty label, one not printed in the passage, or one of the legend's own
  entries goes to call 2 as "no label printed".
- **Call 2** decides from the label, its role, its scope and the column (header with provenance, caption, values).
  It sees no passage, no entries and no reader answer.
- Same pairs, gold, bundles, A2 spans and readers; gemma4:e4b-it-qat, the same model as A2 and B; one run.
- 677 copy calls and 570 decision calls; repeated copies and identical decision prompts were asked once.

**Files:**
- run: `identity_runB2_gemma4_2026-12-01_1833.json`;
- analysis: `STEP3B_B2_ANALYSIS_2026-12-01.txt`;
- diagnostics: `STEP3B_B2_DIAGNOSTICS_2026-12-01.txt`.

## 1. Against the stop rule

| Measure (gemma reader; audited gold; passage-level gate) | A2 | Two-call B must reach | **Two-call B** | |
|---|---|---|---|---|
| precision | 79% | above 79% | **82%** (63/77) | met |
| sibling legends accepted | 10/61 | fewer than 10 | **3/61** | met |
| same-unit true legends rejected | 1/88 | at most 2 | **48/88** | **not met** |
| wrong + invented decodes removed | 7/7 | 7/7 | 7/7 | met |
| C2, C3 | pass | pass | pass | met |
| C4 rows right | 82.95% | at least 83.0% | **63.2%** | **not met** |
| *recall (reported)* | 93% | – | *63/165, 38%* | |
| *right decodes lost (reported)* | 7 / 30 rows | – | *67 / 1,574 rows (41 same-unit)* | |

**Two-call B misses two lines of the stop rule, by a wide margin.** It is more precise than A2 because it accepts
almost nothing: 77 "this column" pairs against A2's 194. As a gate it removes 67 right decodes (1,574 rows, 41 of
them on same-unit columns), and C1 falls to 44.4%.

**By the rule fixed before the run, work on the association judge stops here. A2 is frozen as the gate, and the next
experiment is C1, the reader.**

## 2. Why: separating the calls breaks each half

**Call 1, without the column, copies container labels instead of the legend's variable label.**
- The source "a mark" was given for 605 of 1,058 spans, almost always for something that is not a mark:
  - a table or figure title ("Table S2.", "Fig. 4.", "Table 1.");
  - a section word ("Persistence", "Ethological");
  - an introduction ("The feeding groups were:", "The following categories were identified:").
- In Vidal's trait blocks the copy is the section "Persistence", not the block's own variable ("Sugary liquids",
  "Diurnality").
- 259 labels are not printed in the passage, mostly the prompt's own location tag copied as the label ("Passage (a
  row of table 24):"). These went to call 2 as "no label printed", as designed.
- One-call B, which saw the column, copied the block's own variable in the same blocks ("Number of nests", "Foraging
  strategy").

**Call 2, without the passage, rejects labels that name the column.** On true legends, a shown label led to "another
variable" 239 times and to "this column" 97 times. Clean failures, where the copy and the role were right:
- "1. Worker polymorphism" (opens the legend), judged another variable for the column "Polymorphism";
- "Nidification", judged another variable for "Nesting site";
- "Trophic specialization", judged another variable for "Feeding habit";
- "Diurnality", judged not established for "diu".

It also judges a table title that does not name the variable ("Table S3", for "Foraging") as "another variable".
Its own definitions make that "not established".

**What did improve:** siblings accepted fell to 3/61, and 8 of A2's 10 sibling accepts are now rejected:
- Tonelli's phenology column now rejects "2) Nest type";
- Guariento's Larvae_endophagous, Taillefer's Habitat pref and Vidal's tongue-length mention are rejected.

Two remain:
- Uemori's "Distribution index", accepted for trophic level;
- Vidal's ants' "Body size" block, accepted for the bees' body size, still with no scope.

But true legends in passages that define several variables fall to 30/82 (A2 76/82). The gain comes from accepting
almost nothing, not from telling legends apart.

## 3. The association-judge line, summed up (gemma, audited gold)

| | recall | precision | siblings accepted | same-unit rejected | gate C4 | right lost (rows) |
|---|---|---|---|---|---|---|
| 3B (whole passage) | 66% | 86% | 3/61 | 18/88 | 76.8% | 514 |
| A | 87% | 79% | 7/61 | 1/88 | 82.4% | 75 |
| **A2 (frozen)** | **93%** | **79%** | **10/61** | **1/88** | **82.95%** | **30** |
| B (one call) | 87% | 65% | 24/61 | 10/88 | 82.4% | 71 |
| B (two calls) | 38% | 82% | 3/61 | 48/88 | 63.2% | 1,574 |

## 4. Status

**Frozen gate: A2 (gemma, passage level, heading+rank spans).**
- C2 and C3 pass, with no same-unit loss.
- C4 is 4 rows short (82.95% against 83%).
- C1 is 74.7%. Gating cannot fix C1: a perfect judge leaves it at 78.3%.

**Nothing is adopted.** The decoding redesign still fails C1, and the independent confirmation on unseen papers has
not been done.

**Next: C1, the reader.** The two-call result is not tuned, and the association judge gets no further variants.
