# Decoding: the evaluation protocol (frozen 2026-12-02)

**Status.** Agreed with the user on 2026-12-02, after `DECODING_REVIEW_2026-12-02.md` and three rounds of discussion
with an outside review. This file fixes the sets, the candidate's design space, the human gold, the scoring and the
adoption rule **before anything is built or run**. Nothing in it is built yet.

- **Changes to this file** are allowed only at the stage that names them (the open items in section 9). Any other
  change is a new protocol with a new date, and its reasons are written down.
- **The commit that adds this file** is the protocol's reference.

## 0. Principles

- **Who does what:**
  - humans establish what each paper defines;
  - retrieval finds the source material;
  - the model interprets the code meanings;
  - code checks geometry only and keeps provenance;
  - a pre-committed, blinded evaluation decides.
- **Keep the reader:** gemma4:e4b-it-qat with the base prompt, structured bundles (8 passages / 6,000 characters,
  channel `header-ranked+abbrev`), temperature 0, one call per column.
- **No more checks, gates or yes/no verifiers.**
  - Check v3, check v4, the A2 gate and check L are frozen as experimental variants.
  - None of them is part of the candidate.
- **A code never goes out as a value.** An undecoded code gets an empty value; the code stays in a provenance field
  with the status `undecoded`.
- **Standing rules still apply:**
  - the model decides, not code;
  - no paper-specific fixes;
  - prompt examples are made up and checked against all papers;
  - the design runs on the local PC too (one GPU, sequential calls);
  - one Ollama model at a time.

## 1. Sets and their roles

| Set | Role | What may be inspected |
|---|---|---|
| **Tuning** (decode bench gold, `decode_bench.GOLD`: 201 codes / 7,836 rows) | Developing the re-ask and the selector | Everything, case by case |
| **New unseen papers**, if the audit (stage 1) finds enough | The final test | Nothing case by case until the final report |
| **grit-only** | The final test if no new set qualifies; otherwise a diagnostic set | Totals only, and only in the final report (see below) |
| **held_b** | Not used (user, 2026-12-01: don't spend it) | – |

- **The new-set threshold:** at least 51 coded columns across at least 21 distinct papers.
  - "Coded columns" means the columns v24 hands to its decoder (section 2).
  - Every paper must pass the eligibility rule in stage 1.
- **If a new set qualifies**, it is the primary untouched test.
  - grit-only becomes an aggregate-exposed diagnostic set.
  - Case-level use of grit-only still needs the user to lift the grit-blind rule.
- **If none qualifies**, grit-only is the final test. Its labels, per-case outputs and the re-score of the stored
  reader answers stay sealed until the final run.
- **grit-only's exposure so far (disclosed):**
  - the one-shot totals (`output/decoding_bench/GRIT_TEST_RESULTS_2026-12-02.md`);
  - the production runs full_run_v24 and full_run_v18;
  - the retrieval direction was motivated by one total (one missing code holds 678 of 1,446 rows), with no paper or
    column named.
  - So grit-only is an **aggregate-exposed holdout**, not an untouched one.

## 2. Scope: the candidate replaces only the decoder

- **Production baseline: `full_run_v24`.**
  - Its grit run wrote `summary.csv` on 2026-11-17 at 13:44.
  - `full_run_v18` (grit, 2026-11-24) is a historical comparison only.
- **The legend layer is not part of production.**
  - It is off by default (`src/v24/full_run_v24.py:1051`).
  - The grit v24 run has no `legend_check` records: its summary predates the layer's commit (510c02cb, 15:42).
  - Nothing is rerun to add it.
- **The candidate runs on v24's frozen extracted tables**, on the same columns v24 hands to its decoder (v24's decode
  records). Every other v24 layer stays identical, including the yes/no layer.
  - The yes/no layer writes yes/no columns as Yes / No before decoding (`full_run_v24.py:1175`). Those cells reach
    both systems as Yes / No, not as codes, so they drop out of the paired comparison.
- **So the paired comparison isolates decoding.**
- **Not tested by this protocol:**
  - which columns are treated as coded (column selection);
  - table extraction;
  - the yes/no layer.

  A coded column v24 never hands to its decoder is "missed" for both systems. It shows in the coverage report
  (section 5.4), not in the adoption rule.

## 3. The candidate's design space (developed on tuning only)

### 3.1 Reader and geometry

- **The reader is unchanged** (section 0).
- **Geometry, code only:**
  - the quote must be printed in the bundle;
  - the meaning must not be equal to the code (normalisation in section 5.2).

  Nothing semantic is checked by code.

### 3.2 Clash handling

- **Clash:** two or more codes of one column whose meanings are equal after normalisation.
- **Baseline version (D): drop on clash.** Every code in a clash group is undecoded.
  - Measured on tuning already (`output/decoding_bench/CLASH_CHECK_2026-12-02.txt`, in-sample): with gemma, wrong
    codes go from 21 to 7, hallucinations from 15 to 7, right codes from 175 to 174.
  - None of the 4 right codes it dropped (both readers) was a genuine shared meaning:
    - **Guariento t4c17 "1":** collateral, because code "0" had taken its meaning.
    - **Normandin t8c4 O and P:** a whole list that the scorer counted as right.
    - **Tonelli t7c13 "5":** code 6's "slowly" where the paper prints "rapidly", counted as right on word overlap.
- **Re-ask version (R):**
  1. One re-ask per column. It names the clashing codes but does **not** show their earlier meanings.
  2. The model reads the column and its bundle again and returns a meaning and a quote for each code, or "not
     stated".
  3. The whole column is checked for clashes again, including clashes the re-ask creates with codes that weren't in
     the first group.
  4. Every code still in a clash group is undecoded. There is never a second re-ask.
- **No shared-meaning exit in the first candidate.**
  - A quote that holds two codes doesn't show that they share a meaning: a whole key holds every code (Scalercio).
  - The models accept too readily (check L).
  - If the human gold later shows genuine shared meanings, that is handled then, with real examples.
- **Not used: a blind re-read with the same prompt.** At temperature 0, with the same model, prompt and bundle, it
  returns the same answer.

### 3.3 Forced-choice retrieval (the selector, S)

1. **The selector sees:**
   - the column's header, its table context and its observed codes;
   - an outline of the paper, each entry with an id: headings, table and figure captions, table notes, and supplement
     table titles.

   It does **not** see the reader's meanings or the GT.
2. **It chooses up to N outline units, or "none".** N is fixed at stage 5.
3. **It runs on every column handed to the decoder**, not only on columns with "not stated" answers or surviving
   clashes. Only this can reach a confident wrong-variable reading (Vidal).
4. **Code expands each chosen unit into its passages**, keeping the existing ranking inside a unit.
5. **Budget:**
   - the chosen passages go first, then the original bundle in its existing order;
   - duplicates are removed;
   - only whole passages are kept, up to 8 passages / 6,000 characters;
   - the combined bundle is **not** re-ranked.
     - The existing ranker already ranks every unit that prints a code (`src/v24/decode_bench.py:398`), so a re-rank
       would rebuild the original bundle.
   - Whether the chosen passages may take only part of the budget is decided at stage 5. A large chosen unit (a
     supplement table) can otherwise push out the whole original bundle.
6. **Records kept:** which original passages were pushed out, and how many chosen passages made it into the bundle.
7. **The reader reads the resulting bundle once.**

### 3.4 Configurations and choice

- **The configurations measured on tuning:**
  - D;
  - R;
  - S + D;
  - S + R.

  Each component is measured separately before the combinations.
- **Every configuration is compared with v24 production on tuning**, under the four adoption conditions (section 6).
- **The final candidate** is the configuration that passes all four conditions on tuning with the most correct rows.
  - On a tie, the simpler configuration wins (D before R, without S before with S).
  - If none passes on tuning, nothing goes to the final test.
- **Selector measures on tuning:**
  - Did it choose the unit that holds the right key?
  - Did it choose the right variable's legend rather than a neighbouring one?
  - Did the decode improve?
  - Was evidence lost that the original bundle held?

## 4. The human gold (test set; grit-only too)

### 4.1 Paper-side inventory

- **Coverage:** every coded column in the paper **and its supplement files**.
- **The annotator sees** the paper, its supplements, the extracted text and v24's extracted tables.
- **The annotator does not see:**
  - any decoding output of ours, whether values, meanings or which codes were decoded;
  - the GT workbook's terms.
- **Per column:**
  - where it is (source, table, column);
  - the variable it represents, as the paper presents it.
- **Per code:**
  - **relationship:**
    - printed mapping;
    - compositional;
    - ambiguous;
    - key for another variable;
    - header only;
    - not printed;
  - **meaning and quote:** as printed;
  - **location:** in the extracted text, with the PDF as the reference;
  - **a mark** when the definition is printed in the PDF or a supplement but lost or garbled in the extraction.
- **Header only:** a header that names the variable ("Nocturnal") does not establish what 0 and 1 mean. A printed
  "1 = yes, 0 = no" is a printed mapping.

### 4.2 Extraction mapping

Each paper-side column is linked to v24's extracted tables with one of:
- extracted correctly (with its column id);
- omitted;
- split into several columns;
- merged with another column.

### 4.3 Fallback if the full annotation is too large

- **Reduce:** annotate meanings only for the columns v24 hands to its decoder. These are known from v24's decode
  records, so the annotator sees column identities only.
- **Keep:** the full inventory and the extraction mapping. Columns outside the annotated set stay in the coverage
  report as missed or undecoded; they never disappear from the denominator.

### 4.4 After the annotation

- **GT comparison** is a separate later step: which GT trait belongs to which column. It resolves grit-only's 116
  set-apart entries (a second GT trait on a column already used) and its 70 entries with no established pairing.
- **Annotation order:**
  - the test set first;
  - grit-only's gold, if it isn't the test, adds a diagnostic line to the final report.
- **Sealing:** while a set is the test, the assistant builds its annotation sheet with a script on the remote and does
  not read the sheet, the labels or any per-case output before the final report.
- **Limitations recorded with the results:**
  - any earlier exposure of the annotator to these papers or their GT;
  - grit-only's 51 GT-coded columns were located through our own table reading.

## 5. Scoring (frozen at stage 6, before the final run)

### 5.1 Output categories

| Outcome | Counted as | Production | Candidate |
|---|---|---|---|
| Meaning supported by the paper | correct | counted | must improve (condition 1) |
| Wrong meaning for a printed code | wrong | counted | no more than production (condition 3) |
| Meaning written where the paper defines no code (incl. header-only inference) | wrong; also reported as **unsupported** | counted | no more than production (condition 3) |
| The original code written as the value | undecoded; reported as **code written** | v24 does this ("written as printed", `src/v24/legend_check.py:16`) | must be zero (condition 4) |
| Empty value, code kept in provenance | undecoded | – | allowed, reported |

### 5.2 Judging meanings

- **Normalisation:**
  - lower case;
  - every non-word character becomes a space;
  - whitespace is collapsed;
  - numbers are compared as numbers ("1" equals "1.0").
- **Automatic right:** a meaning equal, after normalisation, to the annotated meaning.
  - This is equality, never containment. Our scorer's overlap rule counted Normandin's whole list and Tonelli's
    "slowly" for "rapidly" as right.
- **Everything else is judged by the user, side by side with the annotated meaning.**
  - The two systems' answers are shuffled and unlabelled.
  - The judge's verdicts are final; there is no re-judging after the totals are seen.
- **Condition 4** uses the same normalisation: a value equal to its code. It is not a substring test, so "1st instar"
  is allowed for code "1".

### 5.3 Units

- **Rows:** the table rows that hold a code in its column.
- **Codes:** code–column mappings.
- Both systems decode the same tables, so the denominators are the same.

### 5.4 Two outcomes

- **Decoding on the fixed tables.** Both systems get the same columns and cells. The adoption rule uses this one.
- **End-to-end coverage**, including columns lost or broken by extraction and coded columns never handed to the
  decoder.
  - It is identical for both systems, so it is a ceiling, reported but not part of the decision.
  - Extraction failures are never counted as reader failures, and they never disappear from the report.

## 6. The adoption rule (all four must hold)

1. **Rows:** more correctly decoded rows than v24 production.
2. **Codes:** no fewer correctly decoded code–column mappings than production.
3. **Wrong:** no more wrong meanings than production, unsupported meanings included, counted both in codes and in
   rows.
4. **Codes written:** zero values equal to their code.

**Also reported:**
- the paired changes per column and per paper;
- accuracy averaged over columns, next to row-weighted accuracy;
- unsupported meanings, undecoded entries and codes written, each on its own line;
- the stored one-shot reader answers, scored on the same gold, kept apart from any supplementary reader run (for
  columns the one-shot didn't read).

**If the candidate fails, nothing is adopted.** v24 stays as it is, and there are no repairs on the test set.

## 7. Stages

| Stage | Action | What may be inspected |
|---|---|---|
| 1 | **Folder audit** of `data/un_processed_papers` (120 folders). A paper is eligible only if it appears in no earlier set (rule below) and isn't in held_b. Then run v24 on the eligible papers on the remote, at the grit run's commit (found first, recorded in stage 2), and count the columns v24 hands to its decoder and the papers that hold them, against the threshold. | Counts only. grit-only overlap is a count, never names. |
| 2 | **Freeze the baseline.** Record:<br>- v24's commit at the grit run (2026-11-17 13:44) and its configuration (layers, environment variables, model tags);<br>- the extracted tables, decode records and bundles.<br>New papers get their v24 run at that same commit. | The baseline's files, case by case for tuning only. |
| 3 | **Build the inventory, the extraction mapping and the human gold** (section 4). | The gold is sealed for the test set. |
| 4 | **Develop D and R on tuning.** | Tuning only. |
| 5 | **Develop S on tuning, on every coded column:** N, the budget share, the outline's contents. | Tuning only. |
| 6 | **Freeze everything:** the prompts, expansion and budget rules, normalisation, judging procedure, output categories, the adoption rule and the chosen configuration (section 3.4). Commit it. | No further changes. |
| 7 | **The final run, once, on the remote,** on v24's frozen tables. One report: production, the candidate and the stored reader answers on the test set, and grit-only's line if it is diagnostic. No case-by-case tuning or repairs afterwards. | The final report. |

**Stage 1 eligibility rule (mechanical, no judgement).** A paper is not eligible if its name appears in any of these:
- a run folder under `tree_extraction/output` or `tree_extraction/output_grit`;
- any split file (`eval_split`, `split_v15.json`);
- the decode bench gold;
- the calibration and audit inputs;
- the head-reader review sets;
- the Jakub sets;
- `data/grit_testing`.

The list of sources checked is written down with the counts.

## 8. What this protocol rules out

- New checks, gates, form guards or yes/no verifiers.
- A shared-meaning exit in the first candidate.
- Retrieval triggered only by "not stated" or by clashes.
- Re-ranking the combined bundle with the existing ranker.
- grit-only totals of any kind before the final run while it is the test.
- Wiring anything into the pipeline before the adoption rule passes.

## 9. Open items, and the stage that fixes each

| Item | Fixed at |
|---|---|
| The eligible papers and whether a new set qualifies | 1 |
| v24's exact commit, configuration and model tags | 2 |
| Full annotation or the fallback (section 4.3) | 3, once the inventory's size is known |
| The re-ask prompt and its made-up examples | 4 |
| N, the budget share for chosen passages, the outline's contents | 5 |
| The chosen configuration (section 3.4) | 6 |
