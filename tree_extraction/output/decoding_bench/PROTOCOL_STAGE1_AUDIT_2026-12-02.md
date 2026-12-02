# Decoding protocol, stage 1: the folder audit (2026-12-02)

**Protocol:** `tree_extraction/DECODING_PROTOCOL_2026-12-02.md` (f20cc374), section 7, stage 1.
**Audit script:** `protocol_stage1_audit.sh`, run on the remote. It compares names only and runs no pipeline code.
grit-only names are never printed, only counted.

## What was audited

`data/un_processed_papers` holds 118 paper folders and 2 loose files, 120 entries in all. This folder is the
subproject's default paper set: `TREE_PAPERS` falls back to it (`src/v24/_paths.py:20`). So the tuning runs read their
papers from here.

## Sources checked (remote)

| Source | Size | Papers named there |
|---|---|---|
| Run folders and files under `tree_extraction/output` | 47,354 paths | 109 |
| grit: `tree_extraction/output_grit` and `data/grit_testing` | 38,954 paths | 110 (count only) |
| Jakub sets: `data/Jakub_papers` | 703 paths | 0 |
| Split and gold files, by content (the 3 decode bench golds, `CALIBRATION.json`, `prose_judged_t1_dev.json`, `prose_set.json`, `split.json`, `split_jakub.json`, `split_v15.json`, `structure_key.json`) | 10 files | 109 |

**The grit overlap is expected.** The grit set contains the tuning papers, and grit-only is the part that isn't in
tuning.

## Result

- **Eligible by the remote sources: 1 paper, Nelson2021.**
- **A wider check on this PC rules it out too.** Nelson2021 appears in:
  - an old run: a copy of `full_run_v8/Nelson2021` in `tree_extraction/output_remote`, which is only on this PC;
  - `output/gt_fix_rescore/GT_NUMERIC_CHECK_2026-11-30.txt` and `GT_NUMERIC_RECHECK_2026-12-01.txt`;
  - `tree_extraction/TODO.md`;
  - `data/Papers4Training - Papers4Training.csv`.
- **Eligible papers: 0 of 118.**

## Decision (mechanical, per protocol section 1)

- **The new-set threshold** (at least 51 coded columns across at least 21 never-used papers) **fails on the paper
  count alone.** So no v24 run on candidate papers is needed: the column count can't change the outcome.
- **grit-only is the final test.** It is an aggregate-exposed holdout, as disclosed in protocol section 1.
- **Under the protocol, from now until the final run:**
  - no grit-only totals of any kind;
  - the human gold's labels and the per-case outputs stay sealed;
  - the stored one-shot reader answers are re-scored only in the final report.
- **Development** (stages 4–5) uses tuning only.

This changes only if the user brings in at least 21 papers with coded tables from outside this repository. They would
have to pass the same eligibility rule.

## Next: stage 2 (freeze the baseline)

Record:
- the v24 commit and configuration the grit run used (2026-11-17 13:44);
- its model tags;
- its extracted tables, decode records and bundles.
