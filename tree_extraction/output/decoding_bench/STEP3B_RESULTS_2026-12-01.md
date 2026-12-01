# Step 3B: a separate legend → column decision (2026-12-01)

**Setup.**
- **Inputs:** the frozen structured bundles of step 3A.
- **The decision:** one call per (column, passage) pair, 536 pairs. The model sees the column (header with its
  provenance, caption, values, example rows) and the passage with its context. It never sees a reader's answer. It
  answers "this column" / "another variable" / "not established" and copies its evidence.
- **Gold classes:** fixed and committed before the run (`identity_pairs_2026-12-01.json`; by-eye sibling labels in
  `identity_labels_2026-12-01.json`).
- **Audit after the run:** a by-eye check of the disagreements (`identity_labels_audit_2026-12-01.json`, 10 pairs,
  every negative pair of those columns checked). These are passages that, as shown, define this column too: Arnan
  p34's "5. Brood cycle: …", Tonelli's table-5 block holding "Nesting patterns 2/5 (…)", and Wallon captions naming
  ActDay/FoodPl and the colour categories.
- **Code and files:** `src/v24/identity_decision.py`; runs `identity_run_{gemma4,granite4.2}_2026-12-01_*.json`;
  analysis `step3b_analysis_2026-12-01.py` → `STEP3B_ANALYSIS_2026-12-01.txt`.

## 1. The decision on its own

| | gemma4:e4b | granite4.2:8b |
|---|---|---|
| recall: true legends judged "this column" (audited gold) | 109/165 (66%) | 99/165 (60%) |
| precision | 86% | 80% |
| sibling legends accepted | 3/61 | 4/61 |
| other passages accepted (topical text about the variable) | 15/294 | 20/294 |
| true legends judged "another variable" | 54 | 37 |
| true legends judged "not established" | 2 | 29 |

The pre-registered gold gives recall 65% / 61% and precision 79% / 77%. The full matrices are in the analysis file.

**Why right legends are rejected:**
1. **The decision contradicts the model's own evidence.** Of gemma's 54 rejections, 50 quote words that name this
   column. For example, Forrest's "Lecty (oligolectic or polylectic)" for the column "Lecty" got "another variable".
   For granite it is 37 of 37.
2. **Passages that define several variables.** In 37 of those 50 (gemma) and 26 of 37 (granite), the passage defines
   this column and others: Arnan's numbered list of 14 traits, Taillefer's supplement keys, Tonelli's table-5 block.
   A whole-passage question invites "another variable" there.

**Same-unit controls are not safe.** The gate removes 5–9 right accepted decodes on columns whose variable is named
with the legend. Footnote marks (Ambsperg ×5) are lost to granite.

## 2. The gate on the step 3A readers' accepted outputs

| Reader | Judge | C1 (right/198) | C2 wrong codes, rows | C3 | C4 rows right | Right removed (codes/rows) | Wrong + invented removed |
|---|---|---|---|---|---|---|---|
| gemma | none (3A) | 155, 78.3% FAIL | 6, 1.54% FAIL | 1 | 83.3% PASS | – | – |
| gemma | gemma | 131, 66.2% FAIL | 0 PASS | 0 | 76.8% FAIL | 24 / 514 | 7 / 244 |
| gemma | granite | 135, 68.2% FAIL | 0 PASS | 1 | 81.1% FAIL | 20 / 172 | 6 / 121 |
| gemma | **perfect (gold)** | 155, 78.3% FAIL | **0 PASS** | 1 | **83.3% PASS** | **0** | 6 / 121 |
| granite | none (3A) | 134, 67.7% FAIL | 3, 0.78% PASS | 0 | 71.0% FAIL | – | – |
| granite | granite | 118, 59.6% FAIL | 0 PASS | 0 | 68.9% FAIL | 16 / 158 | 3 / 61 |
| granite | **perfect (gold)** | 134, 67.7% FAIL | 0 PASS | 0 | 71.0% FAIL | **0** | 3 / 61 |

## 3. Against the review's criterion

The criterion: does it materially reduce wrong-variable decodes without sacrificing right same-unit decodes?
**With the models as judges: no.** The gate removes every wrong-variable decode (C2 passes), but it also removes 12–24
right decodes, including 5–9 on same-unit columns, so C1 and C4 fall.

**A perfect passage-level judge would work.** It removes all six wrong decodes (Vidal 'rec'/'pol') and no right
ones. That would put the structured gemma reader at C2, C3 and C4 PASS, with C1 at 78.3% still failing. So the
association of legend to column is the right lever. What fails is the model's judgement of it, mainly:
- on passages that define several variables;
- with decisions that contradict the model's own quoted evidence.

This points, as the review anticipated, toward a structural association rather than a plain classifier. Two possible
designs, untested:
- ask about the legend span inside a passage rather than the whole passage;
- derive the decision from the evidence (does it name this column's header or label) instead of the stated label.

**Limit noted before the run:** Fiedler's note defines the region columns (binary) and the obligacy legend in one
passage, so a passage-level gate cannot remove gemma's "obligate". gemma's own judge removed it anyway.

**Not done:** C1 remains unsolved by any variant; compositional codes; independent confirmation on unseen papers.
Nothing is adopted.
