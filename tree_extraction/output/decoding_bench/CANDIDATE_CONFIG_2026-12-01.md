# Decoding: baseline, candidate configuration and the unseen-paper test (2026-12-01)

**Decision (the review of check v4).**
- Check v4 failed one criterion fixed before its run: C3 without a gate (`CHECK_V4_RESULTS_2026-12-01.md`). That
  criterion is not waived.
- The checker is not changed further. No new form guard is added, because a correctly printed pairing cannot show
  which variable a legend describes.
- **Baseline:** check v3.
- **Unadopted candidate:** check v4 with the A2 identity gate.
- The open question is whether that combination generalises beyond the tuning papers.

## The candidate's contract

| Step | Component | Frozen as |
|---|---|---|
| 1 | structured bundle per coded column (8 passages / 6,000 characters, structural context) | `source_structure.py`, rules frozen 2026-12-01 |
| 2 | reader: one call per column, each code's meaning with a passage and a quote, or "not stated" | gemma4:e4b-it-qat, base prompt (`column_reader3` `reader-struct base`) |
| 3 | **check v4**: the pairing must be printed; it returns the grounded meaning and the passage that holds the pairing | `column_reader4.py` (1b8c2f4b) |
| 4 | **A2 identity gate**: the passage holding the pairing is judged "this column" | `identity_decision.py`, design A, "heading+rank" spans, gemma |
| 5 | output: a decode stands only if steps 3 and 4 both accept; otherwise the code is flagged undecoded (empty value, status undecoded, code kept as provenance), never output as a value | – |

**A note on order.** The review asks for the checker to come after the gate. In effect, both must accept, but A2 has
to judge the passage that v4 names as the evidence:
- When v4 corrects a citation (R1, for example Tonelli P3 → P1), A2 judges the corrected passage.
- That is how the 90.3% was computed.
- Applying A2 to the reader's original citation would judge a passage that does not hold the pairing.

**On the tuning benchmark (186 codes):**

| | C1 | C2 | C3 | C4 |
|---|---|---|---|---|
| baseline: v3 + A2 | 79.6% FAIL | PASS | PASS | 82.95% FAIL |
| candidate: v4 + A2 | 90.3% PASS (168/186, no margin) | PASS | PASS | 86.97% PASS |

## Which papers are unseen

The decoding benchmark used the 32 tuning papers (dev 19, held_a 13) that have GT-coded columns. The GT answer key
(`decode_key/all/key.json`) covers 69 papers. Counted by group only, without names:

| Set | Papers | With any key column | With GT-coded columns (columns / codes) | Seen by this redesign (since 2026-11-28) | Seen before |
|---|---|---|---|---|---|
| held_b | 27 | 15 | **4 (6 / 19)** | no | yes: the October decoder v1/v2 runs scored the held papers; nothing in the bundles, A2 or v4 was shaped on them |
| grit-only | 51 (50 with a GT workbook) | 29 | **21 (51 / 253)**, rules only (`GRIT_KEY_INVENTORY_2026-12-01.txt`) | no | no |
| newly annotated papers | – | – | – | no | no |

**Correction.** This table first gave held_b as "15 papers with GT-coded columns". 15 is the number with any key
column; only 4 have coded columns (6 columns, 19 codes).

For comparison, the tuning papers' key (dev and held_a, rules plus the by-eye exclusions) has 29 papers with coded
columns, 65 columns and 211 codes.

**What each set supports:**
- **grit-only** has never been looked at, and its key is about the size of the tuning key: 21 papers, 51 coded
  columns, 253 codes.
  - It was built by the rules alone. The by-eye exclusions (`decode_key.NOT_LEGENDS`) name tuning papers only, so
    some of its coded columns may not be legends.
  - How many of the 253 codes print a definition is not yet known. That is the C1 denominator, and it will be smaller.
- **held_b** is too small to test on its own (4 papers, 19 codes), and it has old leakage. At most it is a secondary
  transfer check.
- **Newly annotated papers** are the only fully independent test. They need annotation by someone other than me.

## How the test would run (fixed before any run)

- **Everything frozen:** bundles, reader prompt, v3, v4, A2 and the scoring, with no change after the run. Gemma
  reader; granite reported alongside.
- **Gold built blind, without printing anything from these papers:**
  - a code's meaning comes from the GT key;
  - "definition in the bundle" means a bundle passage prints the code paired with the GT meaning, by v3's own pairing
    test (the C1 denominator);
  - "no printed meaning" means the GT meaning is printed nowhere in the paper (the C3 set);
  - compositional codes are set apart.

  This is less exact than the by-eye gold of the tuning benchmark, and that is stated with the result. Only totals
  are reported: no per-paper output, name or quote from these papers is printed.
- **Reported:** v3 and v4, each with and without A2. Also totals for the multi-variable legends: columns whose
  evidence passage defines two or more coded columns, wrong-variable decodes among them, and the right decodes A2
  removes.
- **Pass:** the same bars as on the benchmark (C1 ≥ 90%, C2, C3 ≤ 2, C4 ≥ 83%) for gemma + v4 + A2. The candidate is
  not adopted on any result short of that.
