# Definition tables in the legend inventory: can nimble find them? (2026-12-12, read-only)

Why: the legend inventory cuts only tables of up to 4 columns into passages, so legend entries printed in wider tables
never reach gemma (0.0068 mean F1 of misses, Kratschmer t8, Tonelli t5, Vidal t16/t17: 666 lost GT rows). Cutting
every wide table would multiply gemma's input 5-14x. So: let nimble pick the definition tables. Nothing in the
pipeline changed; tuning papers only (80, without Harmon2013 and Normandin2017).

## Stage 1 — every table (codebook_tables.py, CODEBOOK_80.*)
"Does this table itself print what a code means?" yes/no, two option orders; 718 tables, 8 min.
- A six-way "what kind of table" question was tried first on 28 tables: answers flipped with the option order on 16.
  Dropped.
- yes/no: 41 yes, 5 unsure (orders disagree), 672 no.
- Audit (CODEBOOK_VERDICTS_2026-12-12.txt; user judged 22, Claude 64): of the 46 candidates 17 define codes, 8 partly,
  21 do not. Rejected sample: 34 of 40 right, 4 partly, 2 missed (Chichorro t4/t6, column dictionaries, one paper).
- Known tables: Kratschmer t8, Tonelli t5, Vidal t16 found; Vidal t17 missed (no at 0.70 in both orders).

## Stage 2 — grounded follow-up on the 46 candidates + Vidal t17, Chichorro t4/t6 as controls
Revision 1 (codebook_verify.py, VERIFY_80.*): one row question, then code / meaning / kind / variable, all with a
'none' option, two orders. Failed on real codebooks for reasons that are not paper-specific:
- 'none' placed last pulled the answer (0.89-0.95 'none' in one order, a real cell in the other);
- nimble took the "Abbrev." column (variable short names: 'nes.sit', 'BS') as the code;
- 'Name (CODE)' cells (Cajaiba 'Forest specialists (FS)') got 'none' in both orders.
Result: no "does not" table verified, but only 8 of 17 real ones.

Revision 2 (codebook_verify2.py, VERIFY2_80.*): two row questions (a VALUE code with its meaning; a COLUMN-name
dictionary row), 'none' only in the row questions, cell picks that differ kept as alternatives, a made-up bracket
example. 154 s, 554 calls.

| hand verdict | value row verified | not verified |
|---|---|---|
| defines codes (17) | 11 | 6: Cajaiba t4, t7 (real value codebooks, missed); CamargoVanegas t1, Kratschmer t1, Mirzaee t3, Noriega t2 (variable / state definitions, not value codes) |
| partly (8) | 5 | 3: Gossner t0, Jones t0, Raine t0 (variable definitions) |
| does not (21) | 1 (Cecala t2, a data row) | 20 |
| controls | Vidal t17 verified | Chichorro t4, t6 not value codes (right: they are column dictionaries) |

- Stage 1 + value question together pass 17 candidates: 16 define something, 14 are about traits (MacDonald t0 and
  Mirzaee t2 are map legends).
- Known tables: Kratschmer t8, Tonelli t5, Vidal t16 pass both stages: 592 of 666 lost rows. Vidal t17 (74) passes
  stage 2 but is lost at stage 1.
- The column-dictionary question is useless: it takes header rows as dictionary rows (18 of 21 "does not" tables).
- Cell roles are unreliable: right for Cao ('CG' -> 'Collector-gatherers'), Vidal t16 ('(1) Ground', variable
  'Nesting site'), Viza t6 ('BS' -> '< 40 mm', variable 'Body length'), Wallon t1, Uemori t1, Eckert's note rows; wrong
  for Tonelli t5 (picked 'X' marks), Ibarra t2, Gossner t5, Wallon t0's variable, and header rows taken as evidence.
  So nimble's roles should not be used as mappings; the row evidence is the useful part.

## What this suggests
Use nimble as a two-stage gate (stage 1 yes/no, then the value-row question) and cut the tables that pass into
inventory passages, as the inventory already does for narrow tables; gemma reads the mappings from them. Not built.
Open: Vidal t17 at stage 1, Cajaiba's 'Name (CODE)' table at stage 2, no column-dictionary detector. Both stages were
shaped on these 80 tuning papers; held_b has not been looked at.

## Stage 2 on the tables stage 1 rejected (codebook_rowscan.py, ROWSCAN_80.*) — the reviewer's test of the gates as independent evidence
The value-row question alone (two orders, no cell questions) on the 672 stage-1 negatives; 583 s, 1344 calls.
Verdicts by Claude from the cells (value codes = a trait value or category with its meaning; other = trait-state
lists, site / sample codes, file or column descriptions):

| row question | tables | value codes | other definitions | does not |
|---|---|---|---|---|
| a row in both orders | 29 | 4: Vidal t17 (known, 74 lost rows), Guareschi t2 ('A \| Maximal size \| 1 \| ≤0.25 cm'), Pessoa t1 (group 'A' = ...), Schirmel t0 ('Very small (<5 mm)') | 7: Braschler t0, Cao t1, Eckert t7, Eskilden t0, Espinosa t6, Korosi t3, Vidal t5 | 18 (mostly header rows such as 'Category \| Percentage' of tables read from figures, and statistics) |
| a row in one order only | 38 | 3: CamargoVanegas t8, Forrest t0, Khayati t1 | 5: Cajaiba2022 t2, Cajaiba2023 t5, Dejean t4, Korosi t0, Wijas t12 | 30 |
| none in both orders | 605 | seeded sample of 30: 0 | 2: Zhao t10, Chichorro t3 | 28 |

Stage 1 is not a safe veto: the value-row question finds real codebooks it rejected (Vidal t17, Guareschi t2,
Pessoa t1, Schirmel t0). But on the negatives its own precision is low (4 of 29 value codebooks).

Three ways to combine, on the 80 tuning papers (counts of tables a gemma pass would read):
- stage 1 AND row question: 17 tables, known lost rows 592 of 666; misses Vidal t17, Cajaiba t4/t7, Guareschi t2,
  Pessoa t1, Schirmel t0.
- row question alone (a row in both orders, all tables): 46 tables, known 666 of 666; misses Cajaiba t4/t7 (one order
  only); about 19 of the 46 define nothing.
- stage 1 OR row question: 75 tables, known 666 of 666, keeps Cajaiba; about 39 of the 75 define nothing.
Stage-1 threshold instead (mean P(yes) of the two orders, no model): >= 0.5 passes 42 tables, >= 0.25 passes 69 and
adds Vidal t17 (the only judged table gained).

Which rule is right depends on what gemma does with a table that defines nothing: if it writes no entries, the OR
rule costs only time; if it invents meanings (as longer stretches did in the chunk-length test), precision matters.
That has not been measured. The row question's false rows are mostly header rows; offering only non-header rows is an
untested general fix.

## What the inventory reader writes from these tables (inventory_table_test.py, INVTEST_*.json) — gemma vs Bonsai
Each table cut as the inventory cuts small tables (10-row pieces), passes A and C, the boundary check (code and term
printed in one unit); 22 real definition tables, 39 that define nothing (the false finds of both nimble questions, up
to 200 rows each). Entries whose code and meaning are the same text ('SO = SO') are counted apart: they define nothing.

| reader | real: entries (code != meaning) | empty: entries (code != meaning) | empty tables with any | time |
|---|---|---|---|---|
| gemma4:e4b-it-qat | 386 (327) | 632 (273) | 16 of 39 | 483 s |
| bonsai2.5:27b-q2 | 353 (326) | 85 (23) | 3 of 39 | 628 s |

- Correction to the hand verdicts: Tonelli t7 does print codes in its headers ('Zigum (1: underdeveloped; 2: developed
  3: epizygum)', 'Nest depth (0=within excrement; ...)'), so both readers' Tonelli t7 entries are real (101 gemma, 13
  Bonsai). Without it: gemma invents about 172 entries in 15 tables that define nothing (Cecala '[1] = generalist'
  footnote marks, Vidal t23 '1, 101 = Fire' from degrees of freedom, GibbParr 'A = Meranoplus sp. A', Kratschmer t7
  '0 = very low' axis values, Keller, Araujo, CamargoVanegas t19); Bonsai about 10 in 2 tables (Korosi t2's grid,
  Wijas t4's colour legend, which is printed).
- On real tables the two write about the same number; Bonsai is better on Eckert ('GenForager = Generalist forager',
  gemma wrote 'Dolichoderinae = Dolichoderinae') and CamargoVanegas t1 ('HL = Head length'); gemma is better on
  Kratschmer t1 (9 states with definitions, Bonsai 1) and Schirmel t0 (size classes; Bonsai wrote 'a = a' footnote marks).
- So the rule depends on the reader: with gemma the gate's precision matters (the 17-table AND rule); with Bonsai a
  table that defines nothing costs time, not wrong entries, so the 46- or 75-table rules are safe. How much gemma's
  invented entries would hurt depends on whether a column's cells carry those codes; not measured.
