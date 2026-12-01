# One-shot unseen test on grit-only: frozen procedure (2026-12-01, fixed before any run)

**Purpose.** To test whether the candidate configuration generalises beyond the tuning papers. The candidate is the
gemma reader with check v4 and the A2 gate (`CANDIDATE_CONFIG_2026-12-01.md`). On the tuning benchmark it reached
exactly 168/186 for C1, with no margin.

**The set:** the grit-only papers, never looked at. The blind inventory (`GRIT_KEY_INVENTORY_2026-12-01.txt`) found
51 papers, 21 of them with GT-coded columns, 51 coded columns and 253 codes. held_b is not spent.

**Code:** `src/v24/grit_decoding_test.py`, runner `src/v24/run_grit_decoding_test.sh`. Everything runs on the remote,
with `TREE_PAPERS=data/grit_testing` and `TREE_OUTPUT=output_grit`.

**Rules for the run:**
- **Blind:** no paper name, code, meaning, quote or per-paper figure is printed, fetched or read. Logs and case files
  stay on the remote unread. Only the totals command's output is reported.
- **Run once.** There is no gold repair, rule tuning or exclusion after the run. Uncertain columns stay in the
  accounting.

## 1. Frozen components

| Step | Component | As frozen |
|---|---|---|
| bundles | structured, 8 passages / 6,000 characters | `source_structure.py`, rules of 2026-12-01 |
| reader | base prompt, one call per column | `column_reader3` `reader-struct base`: gemma4:e4b-it-qat (candidate); granite4.2:8b (same-rules diagnostic) |
| check | v3 (baseline) and v4 (candidate) | `column_reader3.check_v3`; `column_reader4.check_v4` (1b8c2f4b), via `column_reader4 rescore` |
| gate | A2: design A, "heading+rank" spans, gemma, every (column, bundle passage) pair | `identity_decision`'s PROMPT_A, legend_spans, chat and aggregation, unchanged. Only the tuning pair list and the reuse file are left out, since neither exists here. |
| gate rule | a decode stands only if the passage that holds its pairing is judged "this column" (v4's corrected citation when v4 corrected it) | as on the tuning benchmark |

## 2. The gold (blind, from the GT key; procedure fixed here)

**The inventory is kept intact.**
- Every coded entry of `decode_key.build_key` (the rules alone) on each grit-only paper with a GT workbook and a head
  run is a gold code. The GT term is its meaning.
- No by-eye exclusion is applied. `decode_key.NOT_LEGENDS` names tuning papers only.
- The reader is asked about each coded column's coded entries.

**Each code gets one group, checked in this order:**

| Group | Rule | Counts in |
|---|---|---|
| compositional | A code of parts: two or more letter parts joined by "." "_" or "-" ("endo.sma"). Or a compound: split at "," "/" "+" "&" or spaces, every part is another code of the same column. | set apart |
| no printed definition | `decode_key.where` returns "not in the paper" or "not in the paper (binary convention)". | **C3** (a decode accepted here is a hallucination) |
| definition in the bundle | The pairing is shown by **v3's own pairing test** in one of the column's bundle passages (the passage as shown). Candidate quotes have two sources: (a) the span from a printing of the code to a printing of the GT term, at most 150 characters apart, with the term as printed as the meaning; (b) for the abbreviation route, the clause around a printing of the term. | **C1**, C2, C4 |
| definition missing from the bundle | The same test succeeds on some unit of the paper but in no bundle passage. | C2, C4 (not C1) |
| printed term, pairing not established | The GT term is printed in the paper, but v3 establishes no pairing anywhere. | reported apart, in no criterion |

**Rows:** the column's body cells holding the code (`Paper.cells_with`), as on the tuning benchmark.

**Right meaning:** the decoded meaning (v4's grounded meaning when v4 corrected it) covers the GT term. That means all
of its words, or at least 60% of them (`column_reader.right_meaning`). Otherwise it is wrong. Nothing is judged by eye.

## 3. Criteria (unchanged) and reporting

**Criteria:**
- C1: right is at least 90% of the "definition in the bundle" codes.
- C2: wrong is at most 3% of the codes with a printed definition (in or out of the bundle), and at most 1.5% of their
  rows.
- C3: at most 2 decodes accepted for codes with no printed definition.
- C4: rows right are at least 83% of the rows of codes with a printed definition.

**Pass:** gemma reader + check v4 + A2 passes C1–C4 on grit-only.

**Comparisons:** v3, v4, each with and without A2, for gemma. The same for granite, as a diagnostic.

**Reported, as counts and percentages:**
- the accounting from the 253 inventory codes to every group above, with rows;
- C1–C4 for each configuration;
- raw readings right, before any check;
- right decodes removed by A2 (codes and rows);
- multi-variable legends. These are bundle passages where the gold pairing of codes from two or more coded columns is
  established. For each: its codes, wrong-variable decodes among the accepted ones (a meaning that is right for a code
  of another coded column of the paper, not for this one), and right decodes A2 removes there;
- the inventory's papers without a head run, if any, counted.

**Adoption.** Nothing is adopted on any result. A pass is out-of-tuning evidence for the candidate. A fail is reported
as it is, with no repair.
