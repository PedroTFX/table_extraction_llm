# Decoding benchmark: steps 0 and 1 (2026-11-29)

Both steps ran without any model call. Nothing is built into the pipeline or switched. held_b is untouched.

Code: `src/v24/decode_bench.py` (`quotes`, `baseline`, `retrieval`). Gold: `gold_2026-11-29.json` (written by
`write_gold_2026-11-29.py`). Reports: `BASELINE_2026-11-29.txt`, `RETRIEVAL_2026-11-29.txt`, `QUOTES_2026-11-29.txt`,
each with its JSON.

## The benchmark

The benchmark covers the 77 GT-coded columns of the decoding key on 32 tuning papers, 247 codes. I labelled each
code by eye from the paper files, for you to check:

| Status | Codes |
|---|---|
| defined, with a minimal quote that pairs the code with its meaning | 164 |
| abbreviation of a category the paper names without the code | 16 |
| compound of defined codes | 2 |
| convention (two-valued property column, one-hot category column) | 16 |
| readable as printed | 13 |
| not defined in the paper | 28 |
| set aside (Chichorro2022's in-row keys) | 8 |

All 225 quotes are printed in the units the pipeline reads (remote check, safe cut).

**A correction after step 1:** Cao2024 also prints its dictionary table as a line of prose, "Collector-filterers CF
Shredders Shr Predators Prd", where each term sits next to its code. I had missed it while labelling. It is now
evidence too, which changes no step 0 figure.

## Step 0: production's decoding, scored by meaning

This is the frozen run (full_run_v24), with the output value assembly would write. A value is right when it carries
the paper's (or the GT's) meaning, whatever the wording. I judged the 27 code entries the automatic check couldn't
settle (784 rows) by eye (`baseline_review_labels_2026-11-29.csv`).

| Codes | Rows | Right | Still the code | Wrong | Never decoded |
|---|---|---|---|---|---|
| printed meaning (182 codes) | 7,444 | **6,192 (83.2%)** | **1,140 (15.3%)** | 112 (1.5%) | — |
| convention (16) | 936 | 615 (65.7%) | 183 (19.6%) | 54 (5.8%) | 84 (9.0%) |
| readable as printed (13) | 687 | 687 kept (100%) | — | — | — |
| never defined in the paper (28) | 322 | — | 174 (54.0%) | **148 (46.0%), invented** | — |
| set aside (8) | 644 | — | — | — | 644 |

- **Printed legends score better by meaning than by GT wording.** It is 83% here; the 2026-11-23 replay, scored by
  GT wording on a slightly different set of rows, gave 76%. Production's "other wordings" are mostly right meanings.
- **Still coded is the main loss**: 15% of printed-legend rows, gathered in a few legend structures:
  - header-cell legends and numbered lists (Tonelli2021, every legend, 329 rows);
  - abbreviations of named categories (Noriega2023 287, Forrest2015 120, Normandin2017 44);
  - dictionary rows with numbers glued to words (Uemori2022, 124);
  - a page-split table (Taillefer2018, 61);
  - several numeric legends in one paragraph (Arnan2012, 45);
  - a defined "NA" (Graf2021, 35);
  - one-hot columns and model terms among the conventions (Viza2023, 151).
- **Wrong decodes of printed legends are rare (1.5%)**, and all come from another legend or from unrelated text:
  - Uemori2022's nesting 1/2 became "North of Hokkaido"/"Hokkaido" (62);
  - Teder2020's host-type L became "larva", overwintering's L (20);
  - Tonelli2021's phenology and nest type were taken from the nesting-patterns list (19);
  - Taillefer2018's overwintering L became "lentic", habitat's L (11).
- **For codes the paper never defines, production invents a meaning for 46% of rows.** Vidal2023's fire-recency
  categories ("fire occurred 0 to 4 years ago") were pasted onto seven unrelated columns. The new output rule (flag,
  never invent) and the identity judgement have to stop this.

## Step 1: evidence coverage of the column bundles

The bundles are built by code geometry only. Evidence for a code counts when a bundle unit's shown text holds one
of its gold quotes; a passage that merely prints the symbol does not count. Set-aside codes are excluded. Budgets
are passages / characters (tokens ≈ characters / 4).

| Channel | Defined codes (164) at 4 / 8 / 12 / 20 | Their rows at 4 / 8 | Abbreviations (16), any budget |
|---|---|---|---|
| codes only (the proposal) | 86% / 94% / 96% / 98% | 75% / 86% | 6% |
| header words used to rank, never to gate | 92% / 97% / 97% / 99% | 98% / 99% | 6% |
| …plus abbreviations by letters | 92% / 97% / 97% / 99% | 98% / 99% | **94%** (96% of rows) |

**Cost:** with the last channel, a column's evidence is complete at a median of 1 passage (544 characters). The 90th
percentile is 3 passages (about 1,800 characters). The worst is 43 passages (about 10,000 characters): Tonelli2021's
nest type, whose "0. No-nester" is its own paragraph. In the codes-only channel the worst is Gathof2022, at 48
passages, whose "0/1 (no/yes)" sits among 71 units printing 0 and 1.

**Every miss, read individually** (codes-only channel, 8 passages / 6,000 characters):
- **Numeric codes crowded out by coincidences** (Guariento2020 ×4, 894 rows; Arnan2012 ×3; Gathof2022 ×2). In each
  case the evidence unit names its variable ("Hibernation_Larva: 0 – …", "Brood cycle: 1, …", "migratory status |
  0/1 (no/yes)"). Header words used to rank recover all of them.
- **Abbreviations** (Noriega2023 ×10, Forrest2015 ×2, Normandin2017 ×2, Vidal2023 "SD"). The evidence names the
  category and never prints the code, so the code channel can't reach it by construction. The letter channel
  recovers 15 of 16; Vidal's "SD", the initials of "strictly diurnal", is the one it doesn't read.
- **Boundary** (Tonelli2021's "0. No-nester", its own paragraph). This is the known boundary queue, not a selection
  problem.

**What header ranking costs:** at 8 passages, Tonelli2021's nesting-patterns list (4 codes, 24 rows), which the
codes-only channel finds. The header word "nest" is in nearly every Tonelli passage, so ranking by it first pushes
the list, which prints the most codes next to words, down to 19th. A bracketed remark in the header ("(see
supplementary material S1 for details)") made it worse. Words are now taken outside brackets (run 1 is kept in
`retrieval_run1/`). The order of the two ranking signals matters, and I stopped short of choosing it on the same
benchmark.

**Caveat:** the header ranking and the letter channel were added after reading the codes-only channel's misses on
this benchmark. Their gains are not an independent estimate; they need confirming on papers that played no part in
designing them.

## What it means for the next step

- **Retrieval is not the bottleneck.** A bundle of about 8 passages and 6,000 characters (about 1,500 tokens) per
  column carries the evidence for 97% of defined codes (99% of their rows) and 94% of abbreviations, once it combines
  code evidence, header words for ranking and the letter channel.
- **One design question stays open:** how to combine the code ranking and the header ranking without choosing an
  order on this benchmark. One option, not measured: a bundle that takes units alternately from both rankings.
- **The baseline to beat is clear.** On printed legends: 83% right, 15% still coded, 1.5% wrong. On codes never
  defined: 46% invented.
