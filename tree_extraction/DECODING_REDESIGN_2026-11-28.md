# Rethinking the decoding (proposal, 2026-11-28)

A proposal only: nothing is built or switched. It draws on every measurement made on decoding so far, all on the
tuning papers (dev + held_a). held_b is untouched.

## 1. The goal, restated

A coded cell ("G", "2", "TG") must leave the pipeline as the meaning the paper gives that code in that column
("ground", "above ground", "typical generalists").
- **Wording:** the output need not match the GT's wording.
- **Never a code:** the output must never be the code itself.
- **Never another variable's meaning:** "1" in a nesting column must not become the "1" of a phenology list.

So success is judged on meaning, not on GT wording. The failures that count are, in order:
- **wrong:** a meaning that belongs to another variable, or to no definition at all;
- **still coded:** the code is written out as if it were the value.

A code the paper never defines can't be decoded from the paper. It must then be dropped or flagged (your decision,
section 7), never written as the value.

## 2. Where decoding stands today

**Coded cells the GT shows.** The production decoder was replayed on 32 tuning papers and 120 columns (the
legend-scope control, `output/legend_scope/REPORT_2026-11-23.txt`). Of the 6,515 coded species rows whose legend the
paper prints:

| Outcome | Rows | Share |
|---|---|---|
| right | 4,983 | 76% |
| right, other wording | 259 | 4% |
| **still the code** | **1,064** | **16%** |
| wrong meaning | 132 | 2% |
| never reached | 77 | 1% |

Another 1,878 coded rows have no legend printed in the paper. 514 of them were "decoded" anyway, some wrongly, for
example:
- Uemori2022's nesting "1" became "North of Hokkaido";
- Viza2023's "1.0" became a phrase from the text ("they originated in the tropi…");
- Wallon2024's food "0" became "absence".

**Plain columns** (cells that are already the value): 99% kept unchanged, which works.

Under the new goal, 16% of the rows whose legend is printed still leave as codes today. Across all coded rows it is
up to about 30% (2,505 of 8,393), before v18's yes/no step decodes some of the unprinted two-valued columns. This
replay does not include v18. The exact figure needs the frozen run's decode records on the remote (step 0).

## 3. What the data say, and what each finding implies

| Finding (source) | Consequence for the design |
|---|---|
| Most printed legends the inventory loses are in places it doesn't read: header cells, rows of definition tables, numbered lists, prose with one definition shape, numbers glued to words that its same-unit check drops (`inventory_audit`, 2026-11-24) | Look for definitions where the column's codes are printed, in any structure. No shape count, no same-unit rule |
| Legends split across units: page breaks, list items after a break, one dictionary row per code (boundary audit; Cao2024, Tonelli2021) | Read all the passages for one column together in one call, so a split legend is seen whole with no rule for merging units |
| Reading passages pooled for many columns made gemma unstable: Espinosa's og/nog went from 27/27 right to 0/27 when 19 columns were decoded instead of 5 (why the inventory replaced decoders v1 and v2) | One call per column, holding only that column's passages: decoding another column never changes this one's input |
| A lexical header-word gate drops legends that name the variable by a synonym, a footnote mark or only its values (`SELECTOR_MISSES_2026-11-26`: 5 of the 7 selector failures) | No header-word gate: the column is given, and the model judges whether a passage describes it |
| Shown the column next to the passage, gemma recovered the synonym, mark and meanings-only legends (6 of 6) and linked none of 170 numeric coincidences (`IDENTITY_ROUTE_RESULT_2026-11-27`) | The model decides identity with the column in view |
| Gemma took mentions of places for definitions in columns of names (9 of the identity route's 11 false links). That route never asked whether a value is a code; production asks it first (QK), and production keeps 99% of plain cells as printed | Ask production's QK question first, unchanged: only values judged codes are decoded |
| Judged one value at a time, gemma reduced "same meaning" to "same symbol" (wrong columns 2 → 13). Asked yes/no per column, it refused columns decoded only in part (7 of 31) (stage 2 tests, 2026-11-25) | Answer per column and per code: every code gets its meaning or "not stated", so a partial legend decodes what it defines |
| The evidence check (quote printed, the code next to the meaning) is what kept stage 1 grounded | Each meaning must come with a quote that code checks against the passage; no meaning without a printed source |
| Papers name categories without codes, and the code abbreviates them (Normandin2017 "pollen specialization (oligolectic, polylectic)" for P/O; Forrest2015's "poly"/"oligo"; decoder v2's initials tier) | A second, weaker kind of evidence: the code abbreviates a category the passage names. Code checks the letters; the model decides |
| Two-valued property columns with no printed key are already handled: v18 has nimble say which columns and which value means "has it" | Keep v18 as the only convention; nothing new for 0/1 |
| GT-wording checks hide printed legends: Uemori2022 prints "1. below-ground2. above-ground", the GT writes "below ground", so the check calls it not printed | Score the meaning, not the GT's wording |

## 4. The proposed decoder: read the column's codes where the paper prints them

Production's source of meanings is a paper-level inventory read from legend-shaped units, with QL, QK, QV and QB on
top. The proposal replaces that source. For each coded column:

1. **Which values are codes.** nimble's QK, unchanged (production's question). A value QK judges written out
   (a word, a name) is never decoded.
2. **The column's passages** (code, no judgement). These are every unit of the paper, in the corrected text
   (`SAFE_TAGS`), that prints one of the column's codes as a separate token: paragraphs, captions, table notes,
   header cells, rows of other tables, small dictionary tables.
   - **Ranking:** how many of the column's codes a unit prints next to a word, then how many it prints at all, then
     how near it is to the column's table.
   - **Bundle:** the best units are added until every code is covered by at least one, within a fixed budget.
   - **Independence:** the bundle depends only on this paper and this column.

   Code chooses what to show; it decides nothing about meaning.
3. **Reading** (gemma, one call per column).
   - **Shown:** the column (header path, the table's caption, its codes, a few example rows with species) and the
     numbered passages, each with where it sits ("note under this table", "a paragraph of the methods", "row of
     table 3").
   - **Answer, per code:** its meaning copied from a passage, which passage, and the words that state it; or
     "not stated". Passages where the same symbol means something else (another variable, a figure panel, a
     citation, a statistic, a name) are to be ignored.
   - **Examples:** made up and checked against all papers.
4. **Grounding** (code). The quoted words must be printed in that passage and hold the code and the meaning, and
   the meaning must not be the code itself. Alternatively, the code abbreviates a category the passage names
   (letters in order). Otherwise the code counts as "not stated".
5. **Wording.** The existing wording step (decoder v2's labels, QB) gives the category's name, not its
   explanation.
6. **Conventions.** v18 as now, for two-valued property columns.
7. **Output rule** (new). A code never goes out as a value. A code left "not stated" is dropped or flagged (your
   decision) and listed in an audit file with its column.
8. **Kept from production unchanged:**
   - v3's value endings (comparison letters, reference marks) and list cells;
   - v12's continuation tables, decoded under the table they continue;
   - v9 and v11, trait names still printed as codes.

**Not used:** shape lists, vocabulary lists, paper names, header-word gates, unit-merging rules, or the identity
route. The only parameters are the bundle's size and character budget. They are budgets, not content rules.

## 5. How it would be tested, built from the data gathered

**The benchmark** covers tuning papers only, with labels fixed before any model call:

| Part | Source | What it checks |
|---|---|---|
| 78 GT-coded columns (32 papers, 8,382 species rows), per code the GT meaning, the paper's printed meaning and the unit that prints it | the decoding key; the selector-miss labels; calibration gold v4.1 mappings; the boundary labels; fixes by eye where the GT-wording check misses a printed legend (Uemori t3c5) | right, wrong, still coded |
| The 25 of the 78 columns that the GT-wording check calls unprinted or that the diagnosis judged no target, relabelled by meaning. Some are printed after all (Uemori t3c5). Some are abbreviations of named categories (Normandin, Forrest). Some are readable as printed (Wallon's "ReddishBrown"). The rest are never defined (Vidal, Viza, Fiedler, Cao's M-types) | selector-miss labels, relabelled by eye | the right meaning where the paper gives one; otherwise dropped or flagged (or v18 where it applies), never a guessed meaning |
| Plain columns (3,778 rows) | the decoding key | must stay as printed |
| Columns of names and counts (countries, sites, parks, continents; abundance and cover counts) | identity gold; numeric controls | QK keeps them out of decoding |
| Sibling legends that share codes (Tonelli's eight numbered lists, Uemori2022's trait rows, Vidal's fire categories, Guariento's egg/larva legend, Jones's wing wear vs mobility, Fiedler's obligate vs Palaearctic) | identity gold; calibration decoys | the right legend, not the neighbour's |
| Coded columns outside the GT | a seeded sample, by eye | code leak beyond the GT |

**Order of work:**
- **Step 0** (no model, remote): build the benchmark and score the frozen production run on it the new way: right
  in meaning, wrong, still coded, dropped.
- **Step 1** (no model): the retrieval check. Does the unit that prints each defined code land in its column's
  bundle, and within what budget? This settles feasibility before any model call, especially for numeric codes,
  whose coincidences fill 97% of the earlier pool.
- **Step 2** (gemma): the reading test on the benchmark, with gold and criteria committed before the run.
- **Step 3:** a new layer (v25:decode) on the cells v24 still leaves coded, measured alone against v24 on the
  tuning papers: rows gained, lost and newly wrong. Then, if it wins, as a replacement for the inventory on all
  coded columns. held_b once, totals only.

**Proposed criteria** (to be fixed, with your agreement, before step 2):
- right-in-meaning rows ≥ production's;
- wrong rows ≤ production's;
- coded values written out: none;
- plain cells changed ≤ 1%;
- gains reported separately for papers other than the ones that motivated the design.

## 6. Risks

- **Numeric codes.** Paragraphs full of numbers may crowd the legend out of the bundle. Step 1 measures this before
  anything else.
- **Sibling legends.** The model may still pick a neighbour that shares codes. The decoys are in the test for this.
- **Upstream reading still limits identity.** Some headers are wrong before decoding starts: Taillefer2018's family
  row read into the header, Wallon2024's "Dispersaldisp" printed glued in the text. Reading the bundle doesn't
  repair them; they stay in the upstream queue.
- **Judging meaning without the GT's wording needs a judge.** A containment match first, then labels by eye for
  the rest (mine, for you to check).
- **Cost:** one gemma call per coded column, plus QK as today. It runs on the local PC too (one request at a time).

## 7. Decisions (2026-11-29, after review)

1. **A code the paper never defines is flagged, never dropped and never written as the value.** The row keeps:
   - the decoded value: empty (unavailable);
   - a status: undecoded;
   - the original code as provenance ("G"), in its own field, not in the value field.
2. **Steps 0 and 1 are approved** (no model). held_b stays untouched. The production decoder is neither built nor
   switched; another model is considered only after the retrieval results and the column test with gemma.

**Refinements adopted from the review:**
- **Step 1 is measured as evidence coverage, at three levels:**
  - per code: is the passage that pairs this code with its meaning, for this column, in the bundle? A passage that
    merely prints the symbol does not count;
  - per column: the share of columns with evidence for every defined code;
  - cost: passages and characters (approximate tokens) per bundle, with the median and the high tail.

  Every code whose evidence misses the bundle is listed and read by eye. A code left out by the budget is not
  evidence that the paper never defined it.
- **Grounding checks the pairing, not the presence of two strings.** Every mapping comes with a minimal supporting
  quote, and the check verifies that the quote keeps the local link between this code and this meaning: its
  enumeration marker ("1. below-ground" supports 1 = below-ground, not 2), its "=" or ":" or brackets, or its row or
  cell. An abbreviation mapping must quote the category being abbreviated. The model still decides the relation;
  the check only refuses a claimed relation the quote doesn't show.
- **Three statuses, kept apart:**
  - decoded (with its quote);
  - **unresolved**: the passages shown did not settle it, which says nothing about the paper;
  - **not defined in the paper**: only after the evidence search for that code has been checked, e.g. against the
    benchmark's full-paper labels.
- **Reporting:** by paper and by column as well as by row, so a good total can't hide one paper's legend structure
  failing. Runtime and tokens per column are reported for the gemma step.

The benchmark's gold per code is a minimal supporting quote from the paper's text with the meaning it states, or
one of: abbreviation of a named category (quoted), convention (v18), readable as printed, not defined in the paper.
Quotes rather than unit ids, so the gold does not depend on how the text is cut into units.

**Gold written (2026-11-29):** `output/decoding_bench/gold_2026-11-29.json`, Claude's labels by eye from the paper
files, for you to check. It covers 77 columns and 247 codes:

| Status | Codes |
|---|---|
| defined, with a pairing quote | 164 |
| abbreviation of a named category | 16 |
| compound of defined codes | 2 |
| convention (two-valued or one-hot) | 16 |
| readable as printed | 13 |
| not defined in the paper | 28 |
| set aside (Chichorro2022's in-row keys) | 8 |

Every quote is printed in its paper; the local check is plain text, and the remote check against the units is
authoritative. Each quote records how it pairs code and meaning: separator, bracket, enumeration, dictionary row,
the column's own header cell, parallel list ("0/1 (no/yes)") or sentence ("are referred as M, P").

What labelling the columns showed:
- **The GT-wording check hides printed legends.** Uemori2022's "1. below-ground2. above-ground", Wallon2024's
  "Presence ( 1 ) or absence (0) of Iridescence" and Gathof2022's "0/1 (no/yes)" were all classed as not printed.
- **The GT key also has artefacts.** Fiedler2021's count column, Viza2023's model-term column and Lizee2016's
  functional groups were keyed to the GT by chance, so they are scored against the paper's meaning.
- **Hard identity cases are frequent:**
  - Teder2020 prints four legends in one paragraph, where M, P and L each mean two things;
  - Tonelli2021 has four numbered lists that all start at "1.";
  - Arnan2012 puts several numeric legends in one paragraph;
  - Guariento2020 has one 0/1 legend per variable.

Scripts: `src/v24/decode_bench.py quotes | baseline | retrieval` (no model).

**Steps 0 and 1 ran on 2026-11-29.** Results: `output/decoding_bench/STEP0_STEP1_RESULTS_2026-11-29.md`.
- **Step 0, production by meaning:** printed legends 83% of rows right, 15% still coded, 1.5% wrong; codes the
  paper never defines, 46% of rows invented.
- **Step 1, retrieval:** with header words used to rank and an abbreviation channel by letters, 8 passages / 6,000
  characters carry the evidence for 97% of defined codes (99% of rows) and 94% of abbreviations. Those two variants
  were designed after reading the proposal channel's misses on this benchmark.
