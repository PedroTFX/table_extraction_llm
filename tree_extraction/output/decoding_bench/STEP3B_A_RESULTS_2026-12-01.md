# Step 3B, design A: one legend within a passage (2026-12-01)

**Setup.** Design A follows the review of 3B. The question moves from the whole passage to one legend span inside
it. Everything else is as in 3B:
- the same 536 pairs and gold (as fixed, and audited);
- the frozen structured bundles;
- the step 3A readers' answers and check v3;
- temperature 0, one model at a time.

**Spans.** They are cut by geometry, in code (`identity_decision.py segments`):
- a label that opens a key ("2. Colony population: 1, …", "overwintering stage: E = …");
- each structural-context block;
- otherwise sentences and ";" items, never cut after an enumeration number or inside brackets.

The spans checked by eye before the run are in `IDENTITY_SEGMENTS_2026-12-01.txt`; three geometry faults were fixed
then.

**The call.** A span is asked about if it prints one of the column's codes next to a word, as "CODE (meaning)" or as
"meaning (… CODE)". Each such span is one call (963 per model). The whole passage is shown with the span marked, and
the prompt says that other definitions in the passage are evidence neither for nor against it. A passage with no such
span is asked about whole. The pair is "this column" if any span is.

**Files:** runs `identity_runA_{gemma4,granite4.2}_2026-12-01_*.json`; analysis `step3b_a_analysis_2026-12-01.py` →
`STEP3B_A_ANALYSIS_2026-12-01.txt`.

## 1. The decision (audited gold; the pre-registered gold gives the same picture)

| | 3B gemma | **A gemma** | 3B granite | **A granite** |
|---|---|---|---|---|
| recall: true legends judged "this column" | 109/165 (66%) | **143/165 (87%)** | 99/165 (60%) | **149/165 (90%)** |
| precision | 86% | 79% | 80% | **64%** |
| sibling legends accepted | 3/61 | 7/61 | 4/61 | 13/61 |
| other passages accepted | 15/294 | 32/294 | 20/294 | 72/294 |
| **same-unit true legends rejected** | 18/88 | **1/88** | 23/88 | 8/88 |
| rejections whose own evidence names the column | 50/56 | **8/22** | 37/66 | 15/16 |

**Asking about one legend removes most of 3B's failure.** The passages that define several variables are no longer
rejected wholesale: Arnan's list, Teder's and Taillefer's keys, Forrest's Lecty table. Rejections that contradict the
model's own evidence fall from 50 to 8 for gemma. Same-unit controls are almost never rejected.

> **Correction (later the same day, `STEP3B_A2_RESULTS_2026-12-01.md`).** The heading-number spans below were not the
> cause of gemma's three Tonelli false accepts. With them removed, the same passages still contain sibling-list
> items that gemma judged "this column", so the pair-level results are unchanged. Also, the "meaning (… CODE)" rule
> listed above never matched in this run: a stray control character stood where the word boundary should be. This
> run's spans are therefore those of the next-to-word and "CODE (meaning)" rules only.

**The cost is precision.** The models now accept more spans that are not this column's legend.
- **Geometry artefacts:** a heading's own number read as a code. "[heading: 5) Nesting patterns]" was asked about for
  code 5 of the nest-type column, and "2) Nest type" for phenology. These are 3 of gemma's 7 accepted siblings.
- **Real sibling legends:**
  - gemma: Guariento's Larvae_endophagous, Taillefer's Habitat pref, Uemori's distribution index, Vidal's "tongue
    length (short-tongued …)";
  - granite: also Tonelli's depth and distance legends, Guariento's Hibernation_Imago and Diurnal_activity, and
    Vidal's fire-recency categories (p60) for 'rec' and 'pol'.
- **Topical text about the variable:** gemma 32, granite 72.

granite's remaining rejections still mostly contradict its evidence (15/16).

## 2. The gate on the step 3A readers' accepted outputs

| Reader | Judge (level) | C1 right/198 | C2 | C3 | C4 rows right | Right removed (codes/rows; same-unit) | Wrong + invented removed |
|---|---|---|---|---|---|---|---|
| gemma | none (3A) | 155, 78.3% FAIL | 6, 1.54% FAIL | 1 PASS | 83.3% PASS | – | – |
| gemma | 3B gemma | 131, 66.2% FAIL | PASS | PASS | 76.8% FAIL | 24 / 514; 9 | 7 |
| gemma | **A gemma (passage)** | 147, 74.2% FAIL | **0 PASS** | **0 PASS** | 82.4% FAIL | **8 / 75; 0** | **7 of 7** |
| gemma | A gemma (span) | 143, 72.2% FAIL | PASS | PASS | 81.9% FAIL | 12 / 111; 0 | 7 |
| gemma | **A granite (passage)** | 150, 75.8% FAIL | **0 PASS** | 1 PASS | **83.1% PASS** | 5 / 17; 3 | 6 of 7 |
| gemma | A granite (span) | 146, 73.7% FAIL | PASS | PASS | 82.7% FAIL | 9 / 50; 4 | 6 |
| gemma | perfect | 155, 78.3% FAIL | PASS | PASS | 83.3% PASS | 0 | 6 |
| granite | none (3A) | 134, 67.7% FAIL | 3, PASS | PASS | 71.0% FAIL | – | – |
| granite | A granite (passage) | 127, 64.1% FAIL | 3, PASS | PASS | 70.4% FAIL | 7 / 47; 5 | 0 |

**Against the review's criterion** (reduce wrong-variable decodes without sacrificing right same-unit decodes):
- **A gemma, as a gate on the gemma reader, meets it:**
  - it removes all seven wrong or invented decodes: Vidal 'rec'/'pol' ×6 and Fiedler's "obligate";
  - it removes no same-unit right decode.
- **Its cost:** 8 right decodes elsewhere, 75 rows, which leaves C4 at 82.4%, 0.6 points short:
  - Ambsperg's nesting group (5 codes, cited passage p31);
  - Vidal seeds '0.0';
  - Wallon's iridescence 0/1 (the caption also defines other variables).
- **A granite as the gate:** C2, C3 and C4 all pass, with only 17 right rows lost. But that rests on luck: granite
  judges Vidal's fire-category passage p60 to be 'rec'/'pol', and the wrong decodes were removed only because the
  reader cited the other printing (p123). It is not a safe gate.
- **Gating at the span that holds the reader's quote** is worse than at the passage, for both judges: it removes more
  right decodes.
- **The granite reader** gains nothing: it had only 3 wrong decodes, and its own gate removes 7 right ones.

## 3. What A's remaining errors are (the review's question before B)

- **Isolation (geometry), not interpretation:**
  - heading numbers read as code pairings (Tonelli ×3 for gemma);
  - one gap the other way: Uemori2022's text rank items inside a continuation block are not singled out (noted
    before the run).
- **Interpretation:**
  - accepting topical text or a sibling legend, which is mostly granite (72 other passages, 13 siblings);
  - rejecting while quoting evidence that names the column, which is mostly granite too (15 of 16).
  - For gemma both are much smaller (32 others, 4 real siblings; 8 contradictions).

So for gemma, A fixes the unit of judgement, and what is left is mostly a precision problem plus a few geometry
artefacts. For granite, A turns a cautious judge into a permissive one; its decisions still contradict its own
evidence. B (deciding from the evidence) addresses that contradiction directly, but would need the three-way
distinction the review set out (explicit identity / another variable / insufficient), not a name match.

## 4. Status

**Nothing is adopted.** The closest configuration is the structured gemma reader with design A's gemma judge as a
passage-level gate:
- C2 and C3 pass, with no same-unit loss;
- C4 falls short by 0.6 points;
- C1 (74.2%) remains far from 90%.

**Not done:**
- spans exclude heading markers (a geometry fix, which would mean re-running A);
- design B;
- compositional codes;
- C1 in general;
- the independent confirmation on unseen papers.
