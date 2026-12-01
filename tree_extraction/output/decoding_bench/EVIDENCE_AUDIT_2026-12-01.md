# Evidence audit of the remaining decoding failures (2026-12-01)

**What was audited.** Every code that gemma4:e4b or granite4.2:8b got wrong, left unstated, or invented a meaning
for. Both runs used the base prompt and the same bundles, and were scored by meaning (quotes ignored) on gold
2026-11-30. That is 80 codes in 30 columns of 15 papers: the C1 failures and the C3 failures together, kept apart by
class.

**The five fields** were filled for every code:
- **Original paper:** the PDF pages rendered and read by eye; Vidal's S2 docx read from its XML.
- **Extracted source:** the units holding the gold quotes.
- **Retrieved bundle:** each passage, what it holds, and the windows around the codes.
- **Target context:** the column's header path, caption and example rows.
- **Model answer:** each model's answer, with the passage it cited.

No model was run, and the readers' answers are the existing runs'. held_b is untouched.

**Files:**

| File | Contents |
|---|---|
| `audit_failures_2026-12-01.json` | the 80 codes |
| `audit_gather_2026-12-01.py`, `audit_context_2026-12-01.txt` | the five fields, raw |
| `audit_classify_2026-12-01.py`, `audit_records_2026-12-01.json` | the by-eye classification, per code |
| `AUDIT_COUNTS_2026-12-01.txt` | the counts |
| `gold_2026-12-01.json`, `IDENTITY_CHECK_2026-12-01.txt` | the legend-to-column relation added to the gold |

The per-column table is at the end.

## 1. The failures by evidence class

The class describes the source: what the paper and the bundle hold. What each model did with it is counted
separately in section 2.

| Evidence class | Codes | Rows | gemma's failures | granite's failures |
|---|---|---|---|---|
| **explicit**: the pairing is printed and in the bundle | 21 | 592 | 10 codes / 480 rows | 19 / 203 |
| **compositional**: the meaning has to be built from printed parts | 12 | 331 | 12 / 331 | 12 / 331 |
| **sibling**: the bundle also holds a real legend for another variable with the same code, and a model took it | 5 | 84 | 4 / 80 | 4 / 51 |
| **conflicting**: the paper prints two keys | 2 | 62 | 2 / 62 | 2 / 62 |
| **missing**: printed, but the extraction or retrieval left it out of the bundle | 20 | 331 | 20 / 331 | 18 / 321 |
| **undefined**: no meaning for this code in this column | 20 | 1,169 | 18 / 798 | 4 / 402 |

## 2. What each model did

These categories cut across the evidence classes. "Took another variable's legend" counts every case where the
answer came from a real legend for a different variable, whatever the class.

| | gemma4:e4b (66 codes) | granite4.2:8b (59 codes) |
|---|---|---|
| **took another variable's legend** | **22 codes / 917 rows** | 7 / 121 |
| compositional: half the meaning / silent | 12 / 331 (half) | 12 / 331 (silent) |
| invented a meaning where the paper gives none | 9 / 124 | 2 / 371 |
| silent with the evidence in the bundle | 6 / 74 | **17 / 204** |
| evidence not in the bundle: silent / guessed | 6 / 53, 3 / 109 | 15 / 236, 0 |
| misread the right legend | 5 / 407 | 4 / 45 |
| followed the paper's other key | 2 / 62 | 2 / 62 |
| no error (an audit correction) | 1 / 5 | – |

**gemma's largest failure is target identity.** It takes a real legend for another variable in 22 codes and 917 rows:
- Tonelli's nest-type list for the nesting patterns;
- Vidal's fire-recency categories for foraging, polymorphism and seeds;
- the ants' table for the bees' nesting site;
- Fiedler's obligacy note for the Palaearctic column, though the note itself says "in another column";
- Wallon's iridescence legend for two headerless columns;
- Viza's distribution-change categories for a one-hot column.

**granite's largest failure is silence.** It answers "not stated" on 44 codes:
- 17 with the evidence in the bundle;
- 15 without it;
- 12 compositional.

It takes another variable's legend in 7 codes (Tonelli's depth legend ×3, Vidal ×2, Wallon ×2).

## 3. What the original pages show

The extraction is faithful in words: every gold quote is printed in the PDF or supplement as extracted. The losses
are in **structure**, in four forms.

**A heading split from its list** (Tonelli S1 p5–6, read on the rendered pages). The original prints each list
directly under its heading ("5) Nesting patterns", "7) Phenology"; "2) Nest type" on p4). The extraction makes the
heading, the introducing sentence and the list separate units. A page break splits Nesting patterns again (items
1–9 | 10–11), and "0. No-nester" becomes a unit of its own. A bundle can hold a list without the name that says which
variable it is, which is what happened.

**A paragraph split by a page break** (Uemori2022 p3–4). The text item "primary predators feeding on … (rank 2)" runs
across a page break with Table 1 between its halves. The second half starts a unit with the prey list, and gemma read
that as the meaning.

**Continuation pages without a header** (Wallon2024 S1 p5 and p10, read from the text layer). The original prints no
header row on continuation pages, so the extraction takes the first data value ('CC', '1', 'Blackish') as the header.
Nothing on those pages names the columns: only the table's first page does. This is the original's layout, not an
extraction error.

**Trait blocks named once** (Vidal2023 S2, from the docx XML). Tables S3/S4 print the trait name only in each
block's first row. The cells below are empty, not merged, so the extraction is faithful. Continuation rows such as
"(2) Group" carry no trait name, and "(Binary) | (1) Yes" is printed identically for three traits. Retrieval found
only the blocks' first rows, and for 'rec' and 'pol' not even those.

**Smaller cases:**
- Ambsperg's "†P" and Keller's "I, D^b" are printed with those marks, a dagger and a superscript.
- Guariento's, Wang's and Gathof's legends are in supplements or appendix tables, as extracted.

## 4. Findings that change earlier scoring

**Uemori2022 t3c6 (soil dependence): both models were right.** The paper prints two keys:
- text: detritivorous cycle = rank 1, herbivorous cycle = rank 2;
- Table 2: 1 = herbivorous cycle, 2 = detritivorous cycle.

The species data settle it: all 22 pollinator bees, which feed on flowers (the herbivorous cycle), are coded 2. The
data follow the text. The gold follows Table 2 and the GT, so it marks both models wrong on 2 codes and 62 rows. The
meaning is left unchanged pending your decision.

**Wallon2024 'ReddishBrown': not a hallucination.** gemma answered with the paper's own definition, "Reddish-brown
refers to a main tendency orange/brown" (table 1).

**Cao2024 M15: borderline.** The discussion describes it as "a morphological type having narrow or foot-shaped
ventromental plates". The gold keeps it "not defined", since the types come from an external reference.

With the first two corrections, the meaning-only scores (section 7 of `GRANITE_VS_GEMMA_2026-11-30.md`) become:

| | gemma | granite |
|---|---|---|
| rows right | 84.5% | 88.5% |
| rows wrong | 13.9% (34 codes) | 1.7% (9 codes) |
| hallucinations | 17 | 4 |
| C1, C2, C3 | still FAIL | still FAIL |

## 5. The second relationship in the gold: legend → column

`gold_2026-12-01.json` adds an `identity` record to each of the 64 columns with printed meanings: why that legend
belongs to that column. Codes, meanings and quotes are unchanged. Each record holds:
- **kind**: how the paper ties the legend to the variable;
- **words**: the printed words that do it (all 64 verified printed, `IDENTITY_CHECK_2026-12-01.txt`);
- **header**: whether the extracted header names the variable.

| How the paper ties legend to column | Columns | gemma, rows right | granite, rows right |
|---|---|---|---|
| named with the legend, in the same unit ("Colony population: 1, hundreds …") | 45 | 88.8% | 93.3% |
| **named in another unit** (a split heading; a trait block's first row) | 13 | **33.8%** | **34.9%** |
| a footnote mark ("Feeding group†" / "†P, …") | 2 | 97.0% | 97.0% |
| the meanings name it ("opercular gill (og)") | 2 | 67.5% | 95.0% |
| not named (a caption lists the values only) | 2 | 100% | 50.0% |

| The extracted header | Columns | gemma | granite |
|---|---|---|---|
| same words as the legend's name | 41 | 87.8% | 93.3% |
| other words (synonym, spelling, the data's abbreviation) | 14 | 66.8% | 66.8% |
| lost (a data value or 'NA' stands in) | 9 | 93.5% | 83.4% |

**Where the variable's name is printed predicts failure more than anything else measured.** When the name is in the
legend's own unit, both models are right on about 90% of rows. When it is in another unit, about a third.

Vidal (9 columns) dominates that group, and its continuation rows also miss retrieval. Without Vidal the group is 4
columns: Cao2024 t7c2 and Tonelli's three lists. There gemma gets 63.6% of rows and granite 66.8%, still well below
the same-unit columns, but this is mostly one paper.

A lost header costs little where the legend names its own variable (Taillefer, "Voltinism: U: univoltine"). It costs
a lot where nothing else does (Wallon's headerless 0/1 columns).

## 6. Answer to the review's question

**Is the information in the paper, and does it reach the model?** For 21 of the 80 codes the pairing is explicit and
in the bundle. For 20 it is printed but did not reach the model:
- Vidal's continuation rows;
- Tonelli's items 1–9 and "0. No-nester".

For 20 the paper gives no meaning; for 12 it is compositional; for 2 it contradicts itself. For the identity
relation, 13 of the 64 columns name their variable only in a unit the extraction split off, and both models lose
about two thirds of those rows.

**Where the next investment would go**, by size of the loss:
1. **Representation of the source structure** (heading + list, trait block, continuation page header). The words
   that say which variable a legend belongs to are printed, but in another unit. Keeping them with the legend is a
   structure problem the model cannot solve from a bundle that doesn't hold them. It also feeds the retrieval gap
   (Vidal's continuation rows have nothing to be found by).
2. **A target-association decision**, now testable against the gold's identity records. gemma's 22 wrong-legend
   codes are the main source of its wrong rows. Variant B showed that a self-reported identity is not that decision.
3. **Compositional legends** (Noriega, Normandin, 12 codes, 331 rows): a reading limit shared by both models, with
   gemma giving half the meaning and granite staying silent. Neither prompt change (variant C) nor the larger model
   resolved it.
4. **The model.** granite avoids wrong legends (7 codes against 22) and invents less, but is silent on 17 codes whose
   evidence was in the bundle.

**Not done:**
- No experiment on any of these; the gold's Uemori meaning is not changed.
- The meaning-only tables of earlier write-ups are not re-run with the corrections.
- The independent retrieval confirmation is still required before adoption.

## 7. Per column: the five fields and the failures

| Column (failing codes, rows) | Class | Original paper | Extracted source | Bundle | Target context | gemma | granite |
|---|---|---|---|---|---|---|---|
| AmbspergTraun1991 t0c4 (P; 1) | explicit | table note '†P, polyphagous; S, soil; W, wood …'; the header 'Feeding group†' opens the note with the same mark | faithful ('†P' glued, as printed) | evidence in the bundle (P1) | header 'Feeding group†'; the link is the mark † | not stated (read S, W, W/S of the same note right) | not stated |
| Cao2024 t7c1 (M14, M15, M3; 17) | undefined | types M1–M16 cited from Antczak-Orlewska et al. (2021); the discussion describes M14 ecologically and M15 as 'a morphological type having narrow or foot-shaped ventromental plates' | faithful | no definition; result sentences that mention the codes | header 'Morphological type' | took a sentence mentioning the code as its meaning (M3 'showed the reverse pattern') | right / silent where right |
| Fiedler2021 t7c15 (1, 2, 3; 425) | undefined | the column is a count (number of associated ant genera) | faithful | sentences printing the same numbers | header 'number_associated_ant_genera' says it is a count | '2' given a sentence about ant genera (2) | '1', '3' given 'just 1‒3 lycaenid species' (1, 3) |
| Fiedler2021 t7c2 (0, 1; 523) | undefined | region columns are 'noted as a binary variable' with no values printed; the next sentence: 'In another column it is given whether the ant association is considered obligate (1) or not (0)' | faithful | the obligacy legend is in the bundle (P2), marked 'in another column' | header 'Palaearctic' | took the obligacy legend for the region column (sibling) | right / silent where right |
| Gathof2022 t6c4 (0, 1; 31) | explicit | trait table row '[HF 3] migratory status \| 0/1 (no/yes)' | faithful | evidence in the bundle (P2) | the row's first cell names the variable, same words as the header | right / silent where right | 'no/yes' for both codes: the parallel list not split per code |
| Guariento2020 t4c17 (0; 378) | explicit | methods: 'Imago_on_non-nectar_food-sources: 0 – adults feed on flower nectar; 1 – adult moths …' | faithful | evidence in the bundle (P1), with 7 legends of the same '0 – …; 1 – …' shape for other variables | the legend opens with the header's own name | gave '0' the meaning of '1' while quoting the right line (within-legend slip among look-alike legends) | right / silent where right |
| Keller1998 t1c6 (I, D, I, D^b; 5) | explicit | caption: 'species that found new colonies independently and dependently are referred as I, D'; cells print 'I, D b' with a superscript reference mark | faithful ('I, D^b') | evidence in the bundle (P1) | caption 'mode of colony founding'; header 'Colony founding' | 'I, D^b' not stated (read 'I, D') (I, D^b) | 'I, D' and 'I, D^b' not stated |
| Noriega2023 t7c11 (endo.big, endo.med, endo.sma, klep.sma, para.big, para.med, para.sma, tele.big, tele.med, tele.sma; 287) | compositional | methods: four guilds 'combined with the average body size … (large: >18.0 mm; medium …; and small …) to create … 12 different functional groups (i.e., large, medium, and small paracoprids, telecoprids, endocoprids, and kleptocoprids)'; 'big' is never printed (the paper says 'large') | faithful | evidence in the bundle (P1); the other 7 passages are data rows of another table | header 'reloc.size / behav': relocation guild + size | the guild alone ('endocoprids'), the size dropped | not stated |
| Normandin2017 t8c4 (O, P; 44) | compositional | methods: 'The variables that concerned our species were: pollen specialization (oligolectic, polylectic), …'; P and O are the categories' initials | faithful | evidence in the bundle (P1); 7 noise passages ('P < 0.001', coordinates with 'O') | header 'Pollen specificity' against 'pollen specialization' | the variable's whole description for both codes | not stated |
| Scalercio2020 t1c8 (2, 3, 4, 6, 7; 53) | undefined | month numbers in a month column | faithful | sentences printing the same numbers | header 'First_emergence' | a figure-caption sentence about 'the numbers in graphs' | right / silent where right |
| Tonelli2021 t7c13 (10, 11, 5, 7, 8; 57) | sibling ×2, missing ×3 | S1 p5–6: heading '5) Nesting patterns', then items 1–9; items 10–11 after the page break; the nest-type list (0–11) is printed just above under its own heading | heading, items 1–9 and items 10–11 are three units (p157, p159, p162) | items 10–11 (p162) and the heading (p157) are in the bundle, items 1–9 (p159) are not; the sibling nest-type list (p152) is; two table-5 rows print 'Nesting patterns 5 (…)', 'Nesting patterns 8 (…)' / item 5 (p159) not in the bundle; table-5 row 'Nesting patterns 5 (Paracoprid with large body size)' is / item 7 (p159) not in the bundle / item 8 (p159) not in the bundle; table-5 row 'Nesting patterns 8 (…)' is | header 'Nesting patterns'; only the heading unit and the table-5 rows name it | items of the nest-type list (sibling) | '7', '10' not stated (5, 8, 11 read right, 5 and 8 from table 5) (10, 7) |
| Tonelli2021 t7c14 (0, 1, 3, 5, 7, 9; 58) | missing ×1, sibling ×2, explicit ×3 | S1 p5: '… The following categories were identified: 0. No-nester 1. Nest composed of … 11. …' under the heading '2) Nest type' (p4); the nest-depth and nest-distance legends (0–3) follow it | '0. No-nester' is its own unit (p151); items 1–11 one unit (p152) that never names its variable | '0. No-nester' (p151) not in the bundle / items 1–11 in the bundle; '0. No-nester' not; the depth and distance legends (header cells and p154, p156) are | header 'Nest type'; the heading is in another unit, not in the bundle | shifted the list ('0' given item 1) (0); shifted the list ('1' given item 5) (1) | took the nest-depth legend (sibling) (0, 1, 3); not stated (the list is in the bundle) (5, 7, 9) |
| Tonelli2021 t7c18 (7; 12) | explicit | S1 p6: heading '7) Phenology', then items 1–14 | heading and list are two units | list (p165) and heading (p164) both in the bundle | header 'Phenology' | right / silent where right | a results sentence that mentions 'phenology' ('higher in cow dung') |
| Uemori2022 t3c1 (2; 15) | explicit | Table 2 row 'Trophic level \| 1. herbivorous 2. primary predators 3. hyper predators'; the text's item 'primary predators feeding on / Hemiptera, … (rank 2)' runs across a page break with Table 1 between (p3–4) | the text item is cut into two units at the page break | the table row is in the bundle (P3) | the row's first cell names the variable | the tail of the cut text item (the prey list) | read 'primary predators' but answered 'not stated' |
| Uemori2022 t3c6 (1, 2; 62) | conflicting | text: 'Aculeata feeding soil animals (detritivorous cycle; … rank 1) and … flowers and above-ground animals (herbivorous cycle; … rank 2)'; Table 2: '1. herbivorous cycle 2. detritivorous cycle'. The species data follow the text: all 22 pollinator bees are 2 | faithful | both keys in the bundle | the table row names the variable ('Soil dependence of food resource') | followed the text (right by the data; wrong by the gold) | followed the text (right by the data; wrong by the gold) |
| Vidal2023 t11c10 (0.0, 1.0; 61) | explicit ×1, missing ×1 | supplement S2 Tables S3 (ants) and S4 (bees): one row per state; the trait name only in each block's first row, the cells below it empty (no merged cells in the docx); both tables number their states from 0 or 1; the main text prints the fire-recency categories 1–3 twice | faithful, one unit per row; continuation rows ('(2) Group', '(Binary) \| (1) Yes') carry no trait name and three are identical across traits | the first row 'Insects \| Categorical \| (0) No' in the bundle / the continuation rows of S3/S4 are not in the bundle; the fire-recency categories are | headers are the data's abbreviations ('rec', 'pol', 'insects', 'nest_site' …), not S2's ('for.str', 'poly', 'ins.die', 'nes.sit' …); 'rec' has no printed link to 'Foraging strategy' | not stated (0.0); the trait's name ('Insects') (1.0) | not stated |
| Vidal2023 t11c11 (0.0, 1.0; 61) | explicit ×1, missing ×1 | supplement S2 Tables S3 (ants) and S4 (bees): one row per state; the trait name only in each block's first row, the cells below it empty (no merged cells in the docx); both tables number their states from 0 or 1; the main text prints the fire-recency categories 1–3 twice | faithful, one unit per row; continuation rows ('(2) Group', '(Binary) \| (1) Yes') carry no trait name and three are identical across traits | the first row 'Sugary liquids \| Categorical \| (0) No' in the bundle / the continuation rows of S3/S4 are not in the bundle; the fire-recency categories are | headers are the data's abbreviations ('rec', 'pol', 'insects', 'nest_site' …), not S2's ('for.str', 'poly', 'ins.die', 'nes.sit' …); 'rec' has no printed link to 'Foraging strategy' | not stated (0.0); the trait's name ('Sugary liquids') (1.0) | not stated |
| Vidal2023 t11c14 (1.0, 2.0, 3.0; 61) | missing | supplement S2 Tables S3 (ants) and S4 (bees): one row per state; the trait name only in each block's first row, the cells below it empty (no merged cells in the docx); both tables number their states from 0 or 1; the main text prints the fire-recency categories 1–3 twice | faithful, one unit per row; continuation rows ('(2) Group', '(Binary) \| (1) Yes') carry no trait name and three are identical across traits | no S3 row of the trait in the bundle; the fire-recency categories are | headers are the data's abbreviations ('rec', 'pol', 'insects', 'nest_site' …), not S2's ('for.str', 'poly', 'ins.die', 'nes.sit' …); 'rec' has no printed link to 'Foraging strategy' | a fire-recency category (sibling) | a fire-recency category (sibling) (1.0, 3.0); not stated (2.0) |
| Vidal2023 t11c8 (1.0, 2.0, 3.0; 60) | missing | supplement S2 Tables S3 (ants) and S4 (bees): one row per state; the trait name only in each block's first row, the cells below it empty (no merged cells in the docx); both tables number their states from 0 or 1; the main text prints the fire-recency categories 1–3 twice | faithful, one unit per row; continuation rows ('(2) Group', '(Binary) \| (1) Yes') carry no trait name and three are identical across traits | no S3 row of the trait in the bundle; the fire-recency categories are | headers are the data's abbreviations ('rec', 'pol', 'insects', 'nest_site' …), not S2's ('for.str', 'poly', 'ins.die', 'nes.sit' …); 'rec' has no printed link to 'Foraging strategy' | a fire-recency category (sibling) | not stated |
| Vidal2023 t11c9 (0.0, 1.0; 61) | sibling ×1, missing ×1 | supplement S2 Tables S3 (ants) and S4 (bees): one row per state; the trait name only in each block's first row, the cells below it empty (no merged cells in the docx); both tables number their states from 0 or 1; the main text prints the fire-recency categories 1–3 twice | faithful, one unit per row; continuation rows ('(2) Group', '(Binary) \| (1) Yes') carry no trait name and three are identical across traits | the first row 'Seeds \| Categorical \| (0) No' in the bundle, with the fire categories / the continuation rows of S3/S4 are not in the bundle; the fire-recency categories are | headers are the data's abbreviations ('rec', 'pol', 'insects', 'nest_site' …), not S2's ('for.str', 'poly', 'ins.die', 'nes.sit' …); 'rec' has no printed link to 'Foraging strategy' | a fire-recency category (0.0); a fire-recency category (sibling) (1.0) | not stated |
| Vidal2023 t12c4 (1.0, 2.0, 3.0; 12) | missing | supplement S2 Tables S3 (ants) and S4 (bees): one row per state; the trait name only in each block's first row, the cells below it empty (no merged cells in the docx); both tables number their states from 0 or 1; the main text prints the fire-recency categories 1–3 twice | faithful, one unit per row; continuation rows ('(2) Group', '(Binary) \| (1) Yes') carry no trait name and three are identical across traits | the continuation rows of S3/S4 are not in the bundle; the fire-recency categories are | headers are the data's abbreviations ('rec', 'pol', 'insects', 'nest_site' …), not S2's ('for.str', 'poly', 'ins.die', 'nes.sit' …); 'rec' has no printed link to 'Foraging strategy' | '(1) Ground' from the ants' table (sibling: the other table) (1.0); not stated (2.0, 3.0) | not stated |
| Vidal2023 t12c5 (0.0, 1.0, 2.0, 3.0; 37) | explicit ×1, missing ×3 | supplement S2 Tables S3 (ants) and S4 (bees): one row per state; the trait name only in each block's first row, the cells below it empty (no merged cells in the docx); both tables number their states from 0 or 1; the main text prints the fire-recency categories 1–3 twice | faithful, one unit per row; continuation rows ('(2) Group', '(Binary) \| (1) Yes') carry no trait name and three are identical across traits | the first row '… Body size … \| (0) Very small' in the bundle / the continuation rows of S3/S4 are not in the bundle; the fire-recency categories are | headers are the data's abbreviations ('rec', 'pol', 'insects', 'nest_site' …), not S2's ('for.str', 'poly', 'ins.die', 'nes.sit' …); 'rec' has no printed link to 'Foraging strategy' | not stated | not stated |
| Vidal2023 t12c6 (1.0, 2.0; 37) | explicit ×1, missing ×1 | supplement S2 Tables S3 (ants) and S4 (bees): one row per state; the trait name only in each block's first row, the cells below it empty (no merged cells in the docx); both tables number their states from 0 or 1; the main text prints the fire-recency categories 1–3 twice | faithful, one unit per row; continuation rows ('(2) Group', '(Binary) \| (1) Yes') carry no trait name and three are identical across traits | the first row 'Tongue length … \| (1) Short' in the bundle / the continuation rows of S3/S4 are not in the bundle; the fire-recency categories are | headers are the data's abbreviations ('rec', 'pol', 'insects', 'nest_site' …), not S2's ('for.str', 'poly', 'ins.die', 'nes.sit' …); 'rec' has no printed link to 'Foraging strategy' | not stated | not stated |
| Viza2023 t7c7 (0.0, 1.0; 84) | undefined | a one-hot column ('DC') of the distribution group | faithful | the distribution-change categories ('Unchanged: …', 'Expanded: …') are in the bundle | header 'Distribution / DC' | gave 0.0 and 1.0 two different categories (sibling) | right / silent where right |
| Wallon2024 t28c10 (CC, PS; 31) | explicit | caption 'Chewing and cutting (CC); Piercing and sucking (PS)'; the continuation page prints no header row | header lost: the extraction takes the first data value ('CC') as header | evidence in the bundle (P1) | no header on the page; only the first page of the table names the column | right / silent where right | not stated |
| Wallon2024 t28c11 (0, 1; 31) | undefined | one-hot column ActDay; the continuation page prints no header row | header lost ('1') | the caption's iridescence legend 'Presence ( 1 ) or absence (0) of Iridescence' is in the bundle | no header on the page | took the iridescence legend (sibling) | took the iridescence legend (sibling) |
| Wallon2024 t28c5 (0, 1; 31) | undefined | one-hot column FoodPl; the continuation page prints no header row | header lost ('1') | the iridescence legend is in the bundle | no header on the page | took the iridescence legend (sibling) | right / silent where right |
| Wallon2024 t35c14 (0, 1; 13) | explicit | caption: 'Presence ( 1 ) or absence (0) of Iridescence and Cuticle color (Color)'; the continuation page prints no header row | header lost ('1') | evidence in the bundle (P1) | no header on the page | the legend's whole phrase for both codes | the whole phrase for '1' ('0' read right) (1) |
| Wallon2024 t35c15 (ReddishBrown; 5) | undefined | a readable colour value; table 1 prints 'Reddish-brown refers to a main tendency orange/brown.' | faithful |  | header lost ('Blackish') | none: its answer is the paper's own definition of the category (an audit correction: not a hallucination) | right / silent where right |
| Wang2021 t1c4 (C, O; 16) | explicit | Table S1 caption: '… carnivorous (C) and omnivorous (O); macropterous (M) …' without the variable's name | faithful | evidence in the bundle (P2) | header 'Feeding Trait'; nothing printed names the variable | right / silent where right | not stated |
