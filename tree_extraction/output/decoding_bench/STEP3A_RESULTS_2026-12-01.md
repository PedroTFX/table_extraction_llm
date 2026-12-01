# Step 3A: the same readers on structured bundles (2026-12-01)

**Question.** Does restoring the structural relations improve reading, before any new identity decision?

**Setup.**
- The input is the only thing that changed: the structured bundles of `source_structure.py`, whose six rules were
  frozen before the run.
- **Prompt:** the base prompt (`column_reader.PROMPT`), unchanged.
- **Check:** check v3, unchanged. It now also finds a quote printed in a passage's structural context; for flat
  passages it behaves exactly as before.
- **Settings:** the same budget (8 passages / 6,000 characters, context counted), temperature 0, one call per column,
  sequential, one model at a time.
- **Header:** a column of a continuation table shows the inherited header with its source ("IngestFood (the head of
  table 24, which this table continues)").
- **Gold and baseline:** gold 2026-12-01, 201 codes / 7,836 rows, with Uemori2022 t3c6 "conflicting" and scored apart.
  The flat runs of 2026-11-30 were rescored on the same gold.

**Corrections.** Raw readings are judged by meaning, with the audit's corrections applied to every run:
- a legend's whole phrase given as the meaning is wrong;
- 'no/yes' given for one code is wrong;
- another item that happens to hold the gold's words is wrong (granite's "Winter, spring and summer" for "3. Spring").

**Files:**
- runs: `reader2_base-{gemma4,granite4.2}-struct_2026-12-01_*.json`;
- labels: `reader2_labels_*-struct_*.json`;
- comparison: `step3a_compare_2026-12-01.py` → `STEP3A_COMPARE_2026-12-01.txt`.

held_b is untouched.

## 1. Results

| 201 codes, 7,836 rows | gemma flat | **gemma structured** | granite flat | **granite structured** |
|---|---|---|---|---|
| **accepted: right** | 139 codes / 82.4% of rows | **155 / 83.3%** | 121 / 68.9% | **134 / 71.0%** |
| accepted: decoded wrong | 12 codes / 2.57% | **6 / 1.54%** | 6 / 1.31% | **3 / 0.78%** |
| check refused a right answer | 20 / 213 rows | 22 / 359 | 27 / 1,533 | 31 / 1,532 |
| check caught a wrong answer | 18 / 837 | 15 / 787 | 3 / 32 | 3 / 30 |
| reading failure ("not stated" with the evidence in the bundle) | 6 | 3 | 29 | 30 |
| retrieval failure | 6 | **0** | 15 | **0** |
| **raw: right** | 155 codes / 84.4% | **175 / 87.4%** | 148 / 88.4% | **163 / 90.5%** |
| raw: wrong | 34 / 13.97% | **23 / 12.15%** | 9 / 1.72% | **8 / 1.21%** |
| raw: not stated | 12 / 127 rows | 3 / 39 | 44 / 771 | 30 / 653 |
| hallucinations (codes with no printed meaning) | 1 | 1 | 0 | 0 |

Production on the same rows: 79.8% right, 4.0% wrong.

**Against the fixed criteria:**

| | gemma flat | gemma structured | granite flat | granite structured |
|---|---|---|---|---|
| C1: right ≥ 90% of codes with evidence in the bundle | 138/180 (76.7%) FAIL | 155/198 (78.3%) FAIL | 118/180 (65.6%) FAIL | 134/198 (67.7%) FAIL |
| C1 on raw readings (not a criterion) | 85.6% | 88.4% | 80.6% | 82.3% |
| C2: wrong ≤ 3% of codes and ≤ 1.5% of rows | 12, 2.57% FAIL | 6, 1.54% **FAIL** | 6, 1.31% PASS | 3, 0.78% PASS |
| C3: hallucinations ≤ 2 | 1 PASS | 1 PASS | 0 PASS | 0 PASS |
| C4: rows right ≥ 83% | 82.4% FAIL | **83.3% PASS** | 68.9% FAIL | 71.0% FAIL |

C1's denominator rises from 180 to 198 because 18 more definitions reach the bundle. Right answers had to keep pace
with that, and did: gemma +16 codes, granite +13. C1 still fails for both.

**Cost:** median prompt tokens 1,346 → 1,648 (gemma) and 1,356 → 1,656 (granite), about +22%. Time per call is
unchanged (median 1.5–2.0 s).

## 2. Code by code: what moved

| Raw reading, flat → structured | gemma | granite |
|---|---|---|
| wrong → right | **13** | 6 |
| not stated → right | 7 | **16** |
| not stated → wrong | 2 | 2 |
| right → not stated | 0 | 4 |
| right → wrong | **0** | 3 |

**gemma has no regressions.** Every change is an improvement except Vidal's insects and liquids '0.0', which moved
from "not stated" to the trait's name ("Insects", "Sugary liquids"); the check caught both.

**granite's 7 regressions have three causes:**
- **A failed header inheritance, shown as if reliable** (Taillefer t15c3, 2 codes). The column showed "Opomyzidae (the
  head of table 11, …)", a family label inherited through production's continuation rule. With it, granite gave G the
  specialist's definition and left S unstated. This is the failure the review warned should be marked uncertain, not
  accepted as the column's identity.
- **Ranking inflated by block labels** (Uemori2021 t10c6, 3 codes, 107 rows). The block label "Functional traits |
  Diversity | Trophic level" made five rows of a results table match the header's words. They displaced two definition
  passages. The definition was still passage 1, but granite answered "not stated" for all three codes.
- **An item slip in a now-complete list** (Tonelli t7c13 '7' and '8', t7c18 '3'): granite read the neighbouring item.
  Gemma read the same lists right.

## 3. The cases the review named

**Tonelli, nesting patterns against nest type.** The structured bundle holds items 1–9 and 10–11 of "Nesting patterns"
with their heading, and "0. No-nester" with "Nest type".
- **gemma** now reads all of t7c13 ('5', '7', '8', '10', '11') and t7c14 '0', '1' right. It had taken the nest-type
  list for every one of them; that wrong-legend case is gone.
- **granite** now reads t7c14 '0', '1', '3' right; before, it had taken the nest-depth legend. On t7c13 '7' and '8' it
  slips an item, as above.

**Vidal, named trait blocks.**
- **Fixed, both models:** seeds 0/1 (No, Yes) and the bees' nesting site (Wood, Snail shells, Hives). SD/NSD were
  already right.
- **gemma only:** body size 0–3.
- **granite only:** liquids 0/1.
- **Not fixed:**
  - 'rec' (foraging) and 'pol' (polymorphism): gemma still gives the fire-recency categories; granite stays silent on
    'rec' and gives fire categories for two 'pol' codes. Nothing printed links these abbreviations to their traits
    (the audit's evidence-link problem), and the bundle for 'pol' still lacks its block.
  - tongue length and insects: both models are silent or give the trait's name.

  **After structure, every code gemma decodes wrong is Vidal's 'rec' or 'pol'** (6 codes, 121 rows, 1.54%). They are
  what keeps C2 failing, by 0.04 points.

**Wallon, continuation pages.**
- With the header recovered, gemma reads the iridescence key right: '1' Presence, '0' absence. Before, it gave the
  whole phrase.
- granite now reads CC/PS ('Chewing and cutting', 'Piercing and sucking'), but the check refuses its quote, which
  carries the code in brackets: granite's format problem again.
- On the headerless diel-activity column (0/1), neither model gives the iridescence legend any more. gemma gives
  "Period of activities with Day", the right variable, which the check caught as not a code's meaning; granite stays
  silent.
- Both models still give the iridescence legend to the food column ('FoodPl'): the inherited header names it but
  prints no 0/1 key, so the convention is undefined.

**Uemori2022, page-split definition.** Both models now read '2' as "primary predators feeding on Hemiptera, …". The
cut item is joined across the page break and Table 1. The check refuses the quote, which spans the join, so it
counts as a refused right answer.

**Fiedler and Guariento (siblings).** Unchanged:
- gemma still takes the obligacy note for the Palaearctic '1' (C3's single hallucination) and still gives Guariento '0'
  the meaning of '1';
- granite reads both right or stays silent.

## 4. What this tells us

1. **Restoring the structure improves reading, with the prompt, check and model fixed.**
   - gemma: raw wrong readings fall from 34 to 23 codes, decoded-wrong from 12 to 6, and it passes C4 for the first
     time.
   - granite: raw right rises to 90.5% of rows and decoded-wrong halves (6 → 3).
   - Retrieval failures go to zero for both.

   This supports hypothesis 1: structure was a significant part of the reading failure.
2. **Wrong-variable assignments fall without a stronger model.**
   - Tonelli's sibling lists, Vidal's ants-vs-bees nesting site and the Wallon iridescence case resolve once headings,
     block labels and headers travel with their legends.
   - What remains for gemma is Vidal 'rec'/'pol', where the paper prints no link, and Fiedler/Guariento.

   This supports hypothesis 2, for the cases where a printed relationship exists.
3. **Compositional decoding is unchanged** (Noriega ×10, Normandin ×2): gemma gives half the meaning, granite stays
   silent. This supports hypothesis 3: it is a reading limit that structure does not touch.
4. **The structure has costs:**
   - a failed header inheritance presented as reliable (Taillefer) misled granite;
   - block labels can pull results rows into a bundle (Uemori2021);
   - about 22% more prompt tokens.

   The first two are the review's flagged risks, now observed. They are not fixed here: the rules are frozen for this
   test.
5. **granite's accepted output is still capped by its quote format:** the check refused 1,532 rows of right answers.
   Its raw readings are the best of any run (90.5% of rows right, 1.2% wrong).

## 5. Not done

- **Step 3B:** the separate legend → column decision, scored against the gold's identity records.
- **The flagged structure risks:** marking an inherited header as uncertain when it repeats a section label, and
  keeping block labels out of the ranking.
- **Compositional decoding:** not touched.
- **The independent confirmation** on papers outside the benchmark, still required before adoption.
