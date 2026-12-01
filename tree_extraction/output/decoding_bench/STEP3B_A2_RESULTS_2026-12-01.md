# Step 3B, corrected design A, gemma (2026-12-01)

**Setup.** This follows the review of design A, in its order: the narrow heading fix, a rerun, then a review of what
remains. Everything else is unchanged:
- gold and pairs;
- the frozen structured bundles;
- the prompt and the decision aggregation;
- the step 3A readers' answers and check v3.

**Two corrections to span selection** (`identity_decision.py`; the spans each one drops or adds are in
`IDENTITY_SEGMENTS2_2026-12-01.txt`, checked before the run):
1. **heading:** a recognised heading's own enumeration marker ("[heading: 5) Nesting patterns]", "## 2.3 | Methods")
   never counts as a code. Numbered list entries are untouched.
2. **rank:** the "meaning (… CODE)" rule, specified before design A's run, had a stray control character where the
   regex word boundary should be, so it never matched in that run. It is repaired. It adds real legends (Uemori's
   "pollinator bees (rank 1)", Vidal's "(0) No" trait rows) and some noise (results sentences ending "(Table 3)").

**The run.** Both versions are recorded per pair, so the heading fix is measured alone. A span identical to one of
design A's keeps that decision, since its prompt is identical: 949 decisions were reused and 114 new spans asked.
Files: `identity_runA2_gemma4_2026-12-01_1750.json` and `STEP3B_A2_ANALYSIS_2026-12-01.txt`.

## 1. Results (audited gold)

| gemma | 3B | A | A + heading fix | A + heading + rank |
|---|---|---|---|---|
| recall | 66% | 87% | 87% | **93%** (153/165) |
| precision | 86% | 79% | 79% | 79% |
| sibling legends accepted | 3/61 | 7/61 | 7/61 | 10/61 |
| other passages accepted | 15/294 | 32/294 | 32/294 | 31/294 |
| same-unit true legends rejected | 18/88 | 1/88 | 1/88 | 1/88 |
| rejections whose own evidence names the column | 50/56 | 8/22 | 8/22 | 8/12 |

**As a gate on the structured gemma reader** (passage level; the span level is worse in every version):

| | C1 | C2 | C3 | C4 | Right removed (codes/rows; same-unit) | Wrong + invented removed |
|---|---|---|---|---|---|---|
| no gate | 78.3% FAIL | FAIL | PASS | 83.3% PASS | – | – |
| A | 74.2% FAIL | PASS | PASS | 82.4% FAIL | 8 / 75; 0 | 7 of 7 |
| A + heading fix | same as A | | | | | |
| **A + heading + rank** | 74.7% FAIL | **PASS** | **PASS** | **82.95% FAIL** (6,500 / 7,836; the bar is 6,504) | **7 / 30; 0** | **7 of 7** |
| perfect judge | 78.3% FAIL | PASS | PASS | 83.3% PASS | 0 | 6 |

## 2. The heading fix changed nothing, and corrects my earlier attribution

In the design A write-up I counted three of gemma's seven accepted sibling legends as heading-number artefacts. That
was wrong. The heading spans were only the first "this column" span my script printed. With them removed, each of
those passages still contains other spans gemma judged "this column":
- **Tonelli t7c13 (nesting patterns):** nest-type items "2. Nest composed of several brood masses …" and "5. Nest
  composed of …", accepted with the target header as evidence.
- **Tonelli t7c14 (nest type):** nesting-pattern items "3. Telecoprid 3", "5. Paracoprid 1" and "7. Paracoprid 3".
- **Tonelli t7c18 (phenology):** nest-type items 2–11, accepted with the evidence "Phenology". That word is the target
  column's header; the legend's own heading is "2) Nest type".

These are semantic association errors between sibling numbered lists, not geometry. A correction has been added to
`STEP3B_A_RESULTS_2026-12-01.md`.

## 3. What remains (gemma, A + heading + rank)

**False accepts: the 10 sibling legends.**

| Case | What gemma accepted | Kind |
|---|---|---|
| Tonelli t7c13, t7c14, t7c18 | the items of a sibling numbered list | **evidence from the target header, not the legend's own heading** |
| Vidal t12c5 (bees' body size) ×3 | the ants' "Body size \| Quantitative \| Mean worker size" block rows | same name, another table's variable |
| Vidal t12c6 (tongue length) | "tongue length (short-tongued bees …)" | a mention that maps no code |
| Guariento t4c7 (Hibernation_Larva) | "Larvae_endophagous: 0 – …" | a sibling legend with the same codes |
| Taillefer t13c8 | "Habitat pref: … M: moist" | the column's header is the failed inheritance "Opomyzidae", so nothing names the target |
| Uemori t3c1 (trophic level) | "Distribution index \| 1. north of Hokkaido …" | a sibling legend with the same codes |

**Lost right decodes: 7 codes, 30 rows, none on same-unit columns.**
- **Ambsperg t0c5 (Nesting group‡), 5 codes:** the reader cited the table note. Its nesting key is marked by "‡", and
  the spans split it into ";" items ("H, hypogeal;"), so the mark that ties the key to the header is not in the span.
  This is a geometry gap: the "‡"/"†" mark is not recognised as a label.
- **Wallon t35c14 (iridescence), 2 codes:** the column shows the failed inherited header "0 (the head of table 34 …)".
  The judge rejects the iridescence legend because nothing shown names the column. This is the header-inheritance
  risk flagged in step 3A.

**Rejections that contradict the evidence:** 8 of 12. Mostly passages whose header is lost or inherited wrongly.

## 4. Where this leaves B

The review asked whether A's remaining errors are evidence interpretation or isolation:
- **Isolation (geometry):** the footnote-mark keys (Ambsperg), plus the two failed header inheritances that leave the
  judge nothing to match (Taillefer, Wallon).
- **Interpretation:** the sibling lists and same-name blocks (Tonelli ×3, Vidal ×4, Guariento, Uemori). In the
  clearest cases gemma's evidence is the target column's header, not anything printed with the legend.

That is the specific failure **B** should test. The model would:
1. first copy the legend's own label (its heading, the label that opens it, its block label or its mark);
2. then decide whether that label names the target column's variable ("this column"), names a different variable
   ("another variable"), or no label is printed ("not established").

Other definitions in the passage would still count for nothing, and the target header would never be accepted as the
legend's label. This tests semantic association. It is not a name match on the evidence: the label must be printed
with the legend.

**Status.** Nothing is adopted. The best configuration so far is the gemma reader with corrected-A gemma as a
passage-level gate:
- C2 and C3 pass, with no same-unit loss;
- C4 misses by 4 rows (82.95% against 83%);
- C1 is 74.7%.

C1 cannot reach 90% by gating; even a perfect judge leaves it at 78.3%.
