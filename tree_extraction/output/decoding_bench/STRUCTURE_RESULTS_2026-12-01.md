# Source structure: rebuilding the flattened relations, and what reaches the bundle (2026-12-01)

**Scope.** These are steps 1 and 2 of the review's sequence, neither using a model:
1. **Rebuild the relations the extraction flattens.** The units keep their text and provenance; the relations are
   recorded beside them.
2. **Measure, apart:**
   - whether each code's definition reaches the bundle;
   - whether the words naming its variable reach the bundle in the same passage as the definition.

Code is in `src/v24/source_structure.py`. It is not wired into anything. held_b is untouched, and no prompt or model
was involved.

## 1. The relations

Each relation is a general rule; none names a paper.

| Relation | Rule | On the 32 benchmark papers |
|---|---|---|
| **furniture** | running heads, page numbers, download lines: prose printed 3+ times (twice if under 80 characters), or a page-number pattern; a heading counts only at 3+ times | 1,387 units, skipped when looking for a neighbour |
| **heading** | a markdown heading governs the prose after it, up to the next heading | 3,215 units governed |
| **list run** | consecutive body units carrying one enumeration (the next unit starts at the previous unit's last number + 1, across furniture); the body unit before the run is its introduction if it ends with ':' | 7 runs (4 spanning several units), 4 introductions |
| **block** | a table row with empty leading cells belongs to the row those cells inherit from (its anchor); the inherited cells are its label | 269 blocks, 1,542 labelled rows |
| **continued** | a body paragraph that stops on a word continues in the next body paragraph of 40+ characters, skipping furniture and captions | 414 links |
| **header** | a table whose head names no column, with the previous table's width, continues it (production's v12 rule) | 18 tables |

**Checked by eye** (`STRUCTURE_RELATIONS_2026-12-01.txt` lists every link):
- **List runs:** all 7 are right. Tonelli's "0. No-nester" | items 1–11 and items 1–9 | (page break) | 10–11, each
  with its ":" introduction; Arnan's 14 numbered variables across three units.
- **Continuations:** in a sample of 40, 33 are real mid-sentence breaks (including Uemori's rank-2 item across Table
  1). The other 7 land on a table note, a footnote or an affiliation line, adding at most 200 characters of noise.
  The first version of the rule also caught front matter and long download lines; it was tightened before the
  measurement (the furniture and "stops on a word" conditions above).
- **Blocks:** right in the definition tables: Vidal's S3/S4 ("(2) Group" → "Persistence | Foraging strategy |
  Categorical"), Cao's, Gathof's and Forrest's trait tables, Viza's. In long data tables a first-column label can make
  a block of hundreds of rows; the context added to a passage is capped at 600 characters.
- **Continuation headers:**
  - recovered: Wallon tables 25–29 (CC → IngestFood, 1 → ActDay, 1 → FoodPl); Taillefer t8 (Tephritidae → Habitat
    pref, Overwin stage);
  - not recovered: Taillefer t11–17, which inherit "Opomyzidae", because their own first table's head is a family
    label; and Wallon t35, which inherits "0", because table 34 is headless too and its head was read from a data
    row. Production's rule has the same two gaps.

A passage in the bundle now carries its context, marked and capped at 600 characters:
- before it: [heading: …], [introduced by: …], [continues: …], [row of: …];
- after it: [same list: …], [same block: …], [continued by: …].

## 2. What reaches the bundle

Everything else is the same as the readers' runs: the combined channel, 8 passages / 6,000 characters (context
counted in the budget), and the same ranking keys, with codes and header words looked for in the passage with its
context. Gold 2026-12-01; 203 codes with printed meanings. Full lists: `STRUCTURE_COVERAGE_2026-12-01.txt` and
`structure_coverage_2026-12-01.json`.

| | flat units (the readers' runs) | units with their context |
|---|---|---|
| **definition in the bundle** | 182 / 203 codes | **200 / 203** |
| identity words anywhere in the bundle | 60 / 64 columns | 62 / 64 |
| **identity words in the same passage as the definition** | 160 / 203 codes | **198 / 203** |
| characters used, median | 3,241 | 4,362 |

**By how the paper ties legend to column** (the gold's identity kinds):

| Kind | Codes | Definition in the bundle | Identity attached to the definition |
|---|---|---|---|
| named with the legend | 137 | 137 → 137 | 135 → 135 |
| **named in another unit** | 49 | **28 → 46** | **8 → 46** |
| footnote mark | 9 | 9 → 9 | 9 → 9 |
| the meanings name it | 4 | 4 → 4 | 4 → 4 |
| not named | 4 | 4 → 4 | 4 → 4 |

**What changed, by column:**
- **Tonelli t7c13 (nesting patterns):** items 1–9 now reach the bundle with 10–11 and the heading "5) Nesting
  patterns" (definitions for 5, 7, 8 and 2 added).
- **Tonelli t7c14 (nest type):** "0. No-nester" reaches it with items 1–11 and the heading "2) Nest type".
- **Tonelli t7c18 (phenology):** the list carries "7) Phenology".
- **Cao2024 t7c2:** the trait-table rows carry "Functional feeding guild".
- **Vidal2023:**
  - 13 codes' continuation rows now reach the bundle with their trait's name ('(2) Group' as a row of 'Foraging
    strategy', '(1) Yes' of 'Seeds', 'Insects', 'Sugary liquids', the bees' nesting site, body size and tongue
    length);
  - "SD" carries "Diurnality".

**Nothing reached the bundle less often.** Two bundles hold fewer passages (Teder t6c8: 7 → 6; Uemori2022 t3c6: 8 →
6) because context takes room, without losing any definition.

**Still not reached:**
- **Vidal t11c14 ('pol', 3 codes):** no printed word links 'pol' to "Degree of worker polymorphism", so the block
  ranks below the fire-recency passages.
- **Wallon t28c10 (CC, PS):** the definitions arrive, but the variable's name, "Mode of ingestion (IngestFood)", is
  in another table's caption.

Its header is recovered as 'IngestFood', which links the two only by that word.

## 3. What this does and doesn't show

**It shows** that the evidence lost to flattening is recoverable by general structure, not paper rules:
- definition coverage rises from 90% to 99% of codes;
- coverage of the identity words with the definition rises from 79% to 98%;
- for the columns whose name was printed in another unit, it rises from 8 of 49 codes to 46.

**It does not show** that the models will read better with it. Context also lengthens passages (median +35%), and a
heading for a sibling list now travels with that list too. That is what step 3 has to measure:
- a separate legend → column decision, scored against the gold's identity records;
- both models, same-unit columns as controls.

**Also in this revision:** Uemori2022 t3c6's two codes have the status `conflicting` in `gold_2026-12-01.json`. Both
keys are recorded (Table 2's in `meaning`, the text's in `meaning_text`), and scoring reports them apart, as the
review asked, so neither model is penalised for following either key until you decide. The criteria's denominators
become 201 codes and 7,836 rows. The coverage above was measured before this change; those two codes were covered in
both conditions.
