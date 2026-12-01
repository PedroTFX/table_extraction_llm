# Step 3B, design B: the legend's own label, then the decision (gemma, 2026-12-01)

**Setup.** This follows the review of corrected A (A2). It tests B as a new association decision, measured on its
own and evaluated as a **replacement** for A2, not as a cascade on top of it. Everything else is unchanged:
- the same 536 pairs and gold (fixed and audited);
- the frozen structured bundles;
- A2's spans ("heading+rank");
- the step 3A readers' answers and check v3;
- gemma4:e4b only, temperature 0.

**The call** (`identity_decision.py run-b`; one call per span, 1,058 calls). The model works in two steps:
1. It copies the label of *this* legend: the label that opens it, the heading or introduction it sits under, its
   block or row label, its table or caption, or a mark it shares with a column header. It copies from the passage
   or its context, never from the column header. It also gives where the label came from and the printed scope,
   meaning words that limit what the label applies to (a group of organisms, a table, a part of the study).
2. It decides from that label and scope only: "this column", "another variable" or "not established".

Other definitions in the passage count for nothing. The reader's proposed meaning is not shown. The three
made-up examples ("Diet: H, herbivore", "Body size of birds", "F, forest; G, grassland") were checked: none is
printed in any paper.

**Files:**
- run: `identity_runB_gemma4_2026-12-01_1801.json`;
- analysis: `STEP3B_B_ANALYSIS_2026-12-01.txt`, from `step3b_a_analysis_2026-12-01.py`, which now writes B to its own
  file and lists the decodes each gate removes;
- diagnostics: `STEP3B_B_DIAGNOSTICS_2026-12-01.txt`, from `step3b_b_diagnostics_2026-12-01.py`.

## 1. The decision: B is worse than A2 on every measure

| gemma, audited gold | A2 | **B** |
|---|---|---|
| recall: true legends judged "this column" | 153/165 (93%) | **144/165 (87%)** |
| precision | 79% | **65%** |
| sibling legends accepted | 10/61 | **24/61** |
| other passages accepted | 31/294 | **52/294** |
| same-unit true legends rejected | 1/88 | **10/88** |
| rejections whose own evidence names the column | 8/12 | **15/21** |

The pre-registered (fixed) gold gives the same picture:
- A2: recall 94%, precision 75%, 16/69 siblings, 1/87 same-unit rejected;
- B: recall 88%, precision 62%, 29/69 siblings, 10/87 same-unit rejected.

## 2. The gate on the step 3A readers (passage level)

| Reader | Judge | C1 right/198 | C2 | C3 | C4 rows right | Right removed (codes/rows; same-unit) | Wrong + invented removed |
|---|---|---|---|---|---|---|---|
| gemma | none (3A) | 155, 78.3% FAIL | 6, 1.54% FAIL | 1 PASS | 83.3% PASS | – | – |
| gemma | A2 | 148, 74.7% FAIL | 0 PASS | 0 PASS | 83.0% FAIL (6,500; the bar is 6,504) | 7 / 30; 0 | 7 of 7 |
| gemma | **B** | 147, 74.2% FAIL | 0 PASS | 0 PASS | **82.4% FAIL** | **8 / 71; 0** | 7 of 7 |
| gemma | perfect | 155, 78.3% FAIL | 0 PASS | 1 PASS | 83.3% PASS | 0 | 6 |
| granite | none (3A) | 134, 67.7% FAIL | 3 PASS | 0 PASS | 71.0% FAIL | – | – |
| granite | A2 | 126, 63.6% FAIL | PASS | PASS | 69.8% FAIL | 8 / 89; 0 | 3 |
| granite | B | 129, 65.2% FAIL | PASS | PASS | 69.9% FAIL | 5 / 84; 0 | 3 |

**What B changes in the gemma reader's output, compared with A2:**
- **It restores Ambsperg's nesting group** (t0c5, 5 codes, 17 rows). But this is not from the ‡ mark; see section 3.
- **It loses Tonelli's nesting patterns** (t7c13, 6 codes, 58 rows, cited p159). The passage carries
  "[heading: 5) Nesting patterns]" in its context, but gemma copied the list items as their own labels, gave the
  source "none", and rejected them.
- **It still loses Wallon's iridescence** (t35c14, 2 codes, 13 rows). The column shows the failed inherited
  header "0".

Neither gate removes a right same-unit decode, and both remove all seven wrong or invented decodes. None of the ten
same-unit legends B rejects is a passage the reader cited for a right decode.

## 3. The review's diagnostic questions

1. **Does B reject Tonelli's nest-type key for the phenology column?** No. For t7c18 p152, gemma copies the right
   label, "2) Nest type", with source "heading or introduction". It then decides "this column" on 5 of the 7 spans.
   B does reject the two other Tonelli sibling cases A2 accepted (t7c13 p151, t7c14 p159). But for the column
   "Nest type" (t7c14) it newly accepts "3) Nest depth", "4) Horizontal nest distance" and the "Nest depth" header cell,
   each with its label copied correctly.
2. **Does it separate the ants' and the bees' body-size keys by scope?** No.
   - The bees' block (t17) is accepted for body_size, which is right.
   - The ants' block (t16r3–r5) is still accepted. The accepting spans carry labels of other variables:
     "Behavioral dominance", "Mean worker size (1.6–10.0)", "Persistence", "Foraging strategy".
   - No t16 span gets a scope naming ants or bees.
   - The same ants' block is newly accepted for nest_site (t12c4, 4 pairs A2 rejected), with the labels "Number of
     nests", "Number of queens", "Foraging strategy", "Insects".
3. **Does it avoid Vidal's tongue-length mention (p67)?** No. It is accepted, with the label "tongue length" and
   the scope "For bees".
4. **Does it keep the multi-variable legends and Ambsperg's ‡ key?**
   - **Multi-variable legends:** yes. True legends in passages that define several variables are accepted 79/82
     (A2 76/82).
   - **Ambsperg:** only by accident.
     - t0c5 p31 is now accepted, through the span "M(O), found in mounds of other termites;", copied as its own
       label.
     - The one "‡" label gemma gave (p37) sits on the † feeding-group key.
     - On two unrelated passages (p10, p82) gemma gave the labels "Nesting group∞" and "Nesting group≡". Neither
       mark is printed there. Both are false accepts.
     - The source "mark shared with the column header" was never chosen, in 1,058 spans.

## 4. Why B fails: the label is copied, but the decision doesn't follow it

**The copying step mostly works:**
- 1,057 of 1,058 spans have a label, and 984 are printed in the passage as shown.
- 26 were copied from the column header, against the instruction. 22 "this column" decisions rest on a label not
  printed in the passage, and 16 of those are on pairs that are not this column.
- Label sources: block or row 361, heading or introduction 283, table or caption 218, none 194, opens the legend 2.
- A scope is given for 582 spans, 419 of them with real content. It is most often a table title, the sentence that
  introduces a list, or a section word ("Persistence"). On Vidal's two trait tables it is empty for 207 of 230 spans
  of the ants' table and 42 of 70 of the bees' table, and it never names ants or bees.

**The decision does not depend on the copied label, in either direction:**
- **Accepted although the label names another variable:**
  - Vidal: "Foraging strategy" and "Insects" for body_size, and "Number of nests" for nest_site;
  - Tonelli: "2) Nest type" for Phenology, and "3) Nest depth" for Nest type.
- **Rejected although the label names the column:**
  - McCune: "Functional groups consist of insectivores (I) …", judged "another variable" for the column "Functional
    group";
  - Heiva: "… for each functional group …", judged "not established" for the column "FG".
- **When no label sits with the span, gemma copies the item itself as the label.** It then decides "another
  variable" or "this column", rarely "not established". Examples:
  - Derhe: "P = pasture", 5 same-unit passages rejected;
  - Cao: "Collector-gatherers (CG)" and "CG", 3 rejected;
  - Tonelli: p159's items, rejected although the heading is in the context;
  - Ambsperg: "M(O) …", accepted.

So asking for the label first does not make gemma4:e4b reason from the label. In A2, gemma's sibling accepts used
the target header as evidence. In B, the copied label is right in the clearest of those cases (Tonelli phenology),
and the decision ignores it.

## 5. Status

**Nothing is adopted.** B is not a better association decision than A2:
- lower precision;
- more than twice the sibling accepts;
- ten times the same-unit rejections;
- as a gate, C4 82.4% against A2's 83.0%.

The best configuration is still the gemma reader with A2 as a passage-level gate:
- C2 and C3 pass, with no same-unit loss;
- C4 is 4 rows short;
- C1 is 74.7%.

C1 is the larger blocker, and gating cannot fix it: a perfect judge leaves it at 78.3%.

**What this points to, not run:**
- **A two-call split of B.** The copying step mostly works and the decision step ignores it. So a second call could
  see only the copied label, its source and scope, and the column (header, caption, values), without the passage.
  B's run already holds the copied labels, so only that decision call would be new (1,058 short calls). This would
  show whether gemma can make the association once nothing else is in view. Its ceiling is set by the copying
  errors above: items copied as labels, Tonelli p159, the invented Ambsperg marks.
- **The reader (C1).** Separately, the gate question can rest at A2.

**Still open:** compositional codes, and the independent confirmation on unseen papers.
