# Decoder misses on tuning, grouped by cause (2026-12-03)

**What this covers.** These are the 99 printed codes (2,291 rows) that production's decoder misses on tuning. They come
from `DECODER_MISSES_2026-12-02.html`:
- **production** is the frozen `full_run_v24`;
- **the codes** are the decode-bench gold of 2026-11-30;
- **out of** 213 printed codes / 8,544 rows.

**How the causes were found.** Production's own decode records (`full_run_v24/decode/<paper>.json`) were read for every
code: which labels the decoder offered the model, and what it chose. No model was run.
- Script: `decoder_miss_mechanism_2026-12-03.py`, run on the remote.
- Grouping: `decoder_miss_groups_2026-12-03.py`.

## How production decodes, and where it breaks

**What production does.** It collects one paper-wide list of "code → label" pairs, wherever the paper prints something
that looks like a pair. Then, for each code in a column, it asks the model to pick one of the labels paired with that
code, or to keep the code.

**The right label is rarely the problem of choice; it is mostly never offered:**
- **Choosing:** for only **12 of the 99** missed codes was the paper's meaning among the labels offered.
- **Finding:** for the other 87, the right key never reached the model.
- **Wrong meanings:** 21 of the 22 come from this too. When nothing right is offered, the model takes a label from
  another variable's key that uses the same code. Examples:
  - Vidal2023: "fire occurred 0 to 4 years ago" on worker polymorphism;
  - Tonelli2021: the nesting-pattern list on nest type and phenology;
  - Uemori2022: the distribution-index row on nesting position.

## The groups

Rows are the column's body rows holding the code. "Reader" is the gemma reader of 2026-12-01: it reads passages
retrieved per column, before any check, so it shows what column-scoped reading already gets right.

| # | Group | Papers | Columns | Codes | Rows | Production | Reader right |
|---|---|---|---|---|---|---|---|
| 1a | Key printed inside the data rows (in-row key) | Chichorro2022 | 2 | 8 | 644 | never decoded | 0 (never reached) |
| 1b | Page-split table: the continuation loses the header and key | Taillefer2018 | 3 | 6 | 48 | left as code | 6 of 6 |
| 2a | Key in the column's header cell, e.g. "(1: diurnal; 2: …)", and inline "1) x, 2) y" in the methods | Tonelli2021 | 3 | 8 | 174 | left as code | 8 of 8 |
| 2b | Numbered list "1. x;", with the variable named in a heading or the sentence before | Tonelli2021 | 3 | 20 | 174 | 155 left, 19 wrong | 20 of 20 |
| 2c | Definitions-table cell with items glued together, e.g. "1. herbivorous2. primary predators" | Uemori2022 | 3 | 5 | 152 | 90 left, 62 wrong | 4 of 5 |
| 2d | Key in a supplement that was not in the folder when v24 ran (Vidal S2, added 30 Nov) | Vidal2023 | 8 | 21 | 395 | 193 left, 202 wrong | 11 of 21 |
| 2e | The same letter in several keys of one legend, e.g. "L = larva" and "L = lichens" | Teder2020, Taillefer2018 | 2 | 4 | 44 | 13 left, 31 wrong | 4 of 4 |
| 3 | Code abbreviates a category the paper names without a code, e.g. poly → polylectic; endo.sma → endocoprid × small | Forrest2015, Noriega2023 | 2 | 12 | 407 | left as code | 2 of 12 |
| 4 | Right meaning offered, model kept the code | Arnan2012, Uemori2021, Uemori2022, Graf2021 | 6 | 8 | 138 | left as code | 7 of 8 |
| 5 | Combined code or footnote mark: "LP", "EL", "I, D^b" | Teder2020, Keller1998 | 2 | 3 | 4 | left as code | 0 |
| x | Not decoder targets: Viza2023 (GT keyed a model-predictor column by chance) and Normandin2017 (excluded by the user) | | 2 | 4 | 111 | left as code | |

**Totals:** 99 codes, 2,291 rows. Without the two non-targets: 95 codes, 2,180 rows.

### Notes on single groups

- **2b:** the 19 wrong rows come from false pairs. In "9. Endocoprid 1: brood balls developed within dung pat", the
  trailing "1:" of the category name is read as code 1. So code 1 of nest type and phenology gets "brood balls…".
- **2c:** the reader's one miss is the column where the paper prints two keys (gold note of 2026-12-01).
- **2d:** a rerun with the supplement present would give retrieval a chance.
  - But with the file present, the reader still took the fire-age key for 8 codes.
  - The 202 wrong rows are a decoder fault either way: with no key for the column, it should have kept the codes.
- **3:** the reader gets the single-list case (Forrest). For Noriega's compound codes it returns only the guild
  ("endocoprids") and drops the size class.
- **4:**
  - In these columns, the other codes were decoded from the same key. For example, Uemori2021 trophic level 2.0 and
    3.0 were decoded, while 1.0 ("herbivores", the only label offered) was kept. Per-code decisions leave columns
    half decoded.
  - Graf2021 "NA" = "not specified" is debatable as a target.

## What a more advanced decoding step needs

These are ordered by the rows each one addresses. A–C are general mechanisms, each covering several papers; D–F are
narrower.

**A. Find the key per column, not per paper** (groups 1b, 2a, 2b, 2c, 2e; 592 rows; also 2d once its file is there).
- **What changes:** replace the paper-wide pair list. Locate the passages that name this column's variable (its header
  words or abbreviation), then read the key in whatever format it takes there: a header cell, an inline "1) x, 2) y",
  a numbered list, a table cell, or a supplement table.
- **Evidence:** the column-scoped reader already gets 42 of 43 codes in these groups right.

**B. A key must belong to the column before it is used** (all 22 wrong meanings, 314 rows).
- **What changes:** accept a key only if it names the column's variable and covers the column's codes. Otherwise keep
  the code.
- **What it stops:** the fire-age key on polymorphism and foraging, the neighbouring list on Tonelli's nest type, the
  neighbouring table row on Uemori2022, and the shared-letter clashes. The reader needs this too: it repeats the
  Vidal fire-key error.

**C. Decide per column, not per code** (group 4, 138 rows).
- **What changes:** once a key is accepted for a column, apply it to every code in the column.
- **What it fixes:** columns where some codes are decoded and others from the same key are kept.

**D. Abbreviations and compound codes** (group 3, 407 rows).
- **What changes:** when the column's passage names categories without codes, match codes by prefix or initials
  (poly/oligo, P/O). Split dotted codes into parts read from two lists: endo.sma = guild list × size list.
- **Caveat:** most of these rows (287 of 407) come from one paper, Noriega2023.

**E. Get the column to the decoder** (group 1, 692 rows). This is upstream of the decoder.
- **In-row keys:** a table column whose cells carry the key text next to the values (Chichorro2022, 644 rows).
- **Page-split tables:** continuation parts should inherit the header and key from the first part (Taillefer2018).

**F. Cell forms** (group 5, 4 rows): split multi-code cells and strip footnote marks before lookup. Small.

## Limits

- **Most groups rest on one paper:** 1a Chichorro2022, 1b Taillefer2018, 2a/2b Tonelli2021, 2c Uemori2022,
  2d Vidal2023, and most of 3 (Noriega2023).
  - Rules shaped on these would be paper-specific.
  - A–C are the general part. Tuning has few examples of each key format to test them on, and the grit-only papers,
    which have decoder columns too, are sealed.
- **Only GT-covered columns are measured.** The counts are over the 77 coded columns the GT covers; coded columns
  the GT lacks are not measured.
- **Vidal2023 is partly an input gap.** Part of its 395 rows reflects the missing supplement at run time, not the
  decoder.
