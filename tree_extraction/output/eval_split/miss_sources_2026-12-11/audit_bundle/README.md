# Audit bundle — seven cases traced from source cell to scorer (2026-12-11)

**Run:** the gemma end-to-end run of 2026-12-11 (nimble decides, gemma4:e4b reads text, property_check run 3). Case 7 also uses the Bonsai run, and case 2 frozen v24.

**Scope:** tables only (`full_run_v24`), repeatable scorer (`source/evaluate.py`, `use_llm=False`), 80 tuning papers (Harmon2013 and Normandin2017 left out).

## How the cases were built

There were no model calls. Everything was read from each run's saved answers, on copies of the run roots, using `case_bundle.py` on the trace from `miss_trace.py`.

1. **Re-assembly with sources.** The run was re-assembled (`stage_assemble`) with a hook that writes each output row's source into the row: table, grid column, grid row, raw cell, value written. The re-assembled CSVs match the run's own row for row: 82/82 for gemma and 1/1 for Bonsai/Noriega.
2. **Scoring with every step captured.** For each case, the scorer was run again with each step recorded:
   - the species renames;
   - the trait renames, and the matcher's notes on them;
   - matched and missed GT rows;
   - in-scope and out-of-scope spurious rows.

## Exact accounting of the loss (`ACCOUNTING_gemma_80.txt`)

Mean F1 is 0.6623, so 1 − mean F1 = **0.3377**. The blocks below sum to that exactly (the difference is about 3e-15).

- **Every missed GT row has exactly one stage**: the first that lost it. The stages don't overlap.
- **Spurious rows are a separate block.** Per paper, 1 − F1 = (FN + FP) / (2TP + FN + FP). So each missed or spurious row costs 1/(2TP+FN+FP) of its paper, and each paper is 1/80 of the mean.

| The reviewer's five kinds (each stage in one kind) | Loss | Share |
|---|---|---|
| 0 scope: prose papers (prose step, not traced here) | 0.0375 | 11.1% |
| 0 scope: value or species only in the text | 0.0101 | 3.0% |
| 1 read / extract (head reader, table layout, species step) | 0.0311 | 9.2% |
| 2 role / relevance decision (column tags 0.0333, later layers 0.0068) | 0.0401 | 11.9% |
| 3 decoding / value transformation (codes 0.0235, wrong meaning 0.0039, other numbers / values 0.0097) | 0.0371 | 11.0% |
| 4 source vs GT representation (category columns 0.0250, GT not as printed 0.0189, same meaning other form 0.0247) | 0.0686 | 20.3% |
| 5 trait identity / remapping (right values, other name) | 0.0401 | 11.9% |
| 6 spurious rows (in-scope FP), not split by stage | 0.0731 | 21.7% |

**Corrections to numbers given earlier:**
- "Column tags 0.034" and "decisions 0.041" were two different blocks: tags alone, and tags plus later layers. After the Viza fix below they are **0.033 and 0.040**.
- "Decisions ~0.045", given in chat, double-counted. It also included the yes/no layer (0.0020) and nimble's decoder choices (~0.0048), which are inside decoding (kind 3).
- The rounded table in `FINDINGS.md` summed to about 0.34 because of rounding.

**Moves made by hand after reading the cases:**
- Luo2023 (978 rows): from column tags to the species step. It is a one-species table.
- Weber2023 (115 rows): from the species step to table layout. It is a continuation page that lost its header.
- Viza2023's "Body Length" (84 rows): moved by rule. The single-column test had accepted "Family", a correlated column, and now requires a code column to have about one code per GT value.

## Spurious rows, traced across all 80 papers (`FP_gemma_80.txt`; added after the reviewer's second reading)

Every in-scope spurious row gets one cause, and the causes sum to the 0.0731 block.

| Cause | Rows | Loss |
|---|---|---|
| **Twin of a missed GT row:** the GT has this species and trait with another value, so one wrong value costs a miss *and* a spurious row. Each twin takes the stage of its miss: codes left 0.0165, other form 0.0155, category columns 0.0029, wrong meaning 0.0028, naming 0.0022, other values 0.0021, species step 0.0007, numbers 0.0002 | 3,972 | **0.0431** |
| Species the GT doesn't have for the trait. These include species the GT leaves out (Schirmel's spiders, 495 rows), higher-taxon summary rows ("Andrenidae", "Eucerini") and name variants ("Apterostigma pariiense") | 1,033 | 0.0135 |
| More values than the GT for one species and trait: SD or ratio rows (Oliveira, Kovacs2010), list parts the GT doesn't keep, markers left on values ("* oligophagous") | 175 | 0.0085 |
| More copies of a value than the GT: the same value printed in two tables (CamargoVanegas 841) | 1,155 | 0.0068 |
| A row read as a species that is no taxon | 72 | 0.0012 |

Of these rows, 4,047 (loss 0.0436) are in scope only because the scorer renamed the run's trait onto a GT trait. Many of those renames are right, and the value is then wrong. Some are pairing artefacts: Viza's one category column per group, and Noriega's species-mean names.

## Joint accounting: misses and their spurious twins together (`JOINT_gemma_80.txt`)

This is the fairer ranking, because the scorer's F1 charges a wrong value twice. It is exclusive and sums to 0.3377.

| Kind | Loss | Share |
|---|---|---|
| 4 source vs GT representation (category columns 0.028, GT not as printed 0.019, same meaning other form 0.040) | 0.0870 | 25.8% |
| 3 decoding / value transformation (codes left 0.040, wrong meaning 0.007, other values 0.009, numbers 0.003) | 0.0588 | 17.4% |
| 0 scope: prose papers (0.0375) and text only (0.0101); tables-only view, see below | 0.0476 | 14.1% |
| 5 trait identity / remapping | 0.0423 | 12.5% |
| 2 role / relevance decision | 0.0401 | 11.9% |
| 1 read / extract | 0.0319 | 9.4% |
| 6 spurious rows with no missed GT row behind them | 0.0300 | 8.9% |

**What this changes:**
- Spurious extraction as a separate mechanism is the *smallest* block (0.030). Most of the 0.073 is the second cost of a wrong value.
- Decoding counts for more once its twins are included. Codes left undecoded cost 0.040 jointly, as much as naming or role decisions.
- The decoder's wrong choices are still small:
  - **The 0.0039 "wrong meaning" block** is mostly the right meaning *not* offered (another key or passage; 96% by the decoder records). It is not nimble choosing badly.
  - **Nimble's errors with the right entry in front of it** (QK "word", keeping the code) are about 0.005 in misses. They sit inside "codes left", and their twins add about as much again.

**The prose step:**
- This accounting is tables only. With the prose step (two_step, the full system), the three prose papers cost 0.021 of the mean instead of 0.0375, and the mean rises from 0.662 to 0.679. Xu goes 0 → 0.777, Ustjuzhanin 0 → 0.386, Xia 0 → 0.165.
- No other paper changes.
- Prose rows are better judged side by side against the text than by the scorer's F1, so these figures are indicative only.

**Chichorro, 620 vs 616:** all 620 missed rows are at the unread-table stage. `summary.json` used to count distinct GT keys, and 4 GT rows appear twice (for example Elga newtonsantosi, Altitude 609, twice). The summaries now count rows.

## Who would fix what (`OWNERS_gemma_80.txt`)

**How the split works.** Every missed GT row, its spurious twin, and every spurious-only row has one owner (pipeline, scorer or GT) and one named fix, so the sizes sum to 0.3377.

**How to read the sizes.** A fix's size is the loss its rows cost: what it recovers *if it works on all of them and breaks nothing*. That makes it an upper bound, not a forecast.

| Owner | Loss | Share |
|---|---|---|
| Pipeline | 0.2401 | 71.1% |
| Scorer | 0.0379 | 11.2% |
| GT | 0.0223 | 6.6% |
| Scorer or GT (wording of decoded meanings) | 0.0165 | 4.9% |
| Unresolved (needs reading case by case) | 0.0210 | 6.2% |

**Pipeline, 0.240, by area**

| Area | Fixes (loss) | Total |
|---|---|---|
| Legend and decoding | **P6a** legend list: entries missing, or another variable's key offered (0.0345) · **P6b** nimble's choice with the right entry offered (0.0090) · **P6c** yes/no layer writes Yes/No over legend meanings (0.0033) | 0.0468 |
| Prose and text | **P1** traits printed in the text (0.0470). The prose step already brings the three prose papers' share down to ~0.021 of this. | 0.0470 |
| Table structure | **P5** fold category columns / matrices (0.0280) · **P2** layout: oversized tables, continuation pages, mid-table headings (0.0161) · **P5r** fold start / end columns into a range (0.0010) | 0.0451 |
| Column roles | **P3a** a species column not tagged species (0.0250: Cao, Renoz) · **P3b** a trait column not tagged, or dropped later (0.0151) | 0.0401 |
| Writing values | **P7b** footnote marks left on values (0.0112) · **P7a** list cells not split (0.0088) · **P7c** SD / ratio rows written as values (0.0085) · **P9** a value written more often than the GT has it (0.0068) · **P7d** "unknown" / NA rows (0.0009) | 0.0362 |
| Species step | **P4a** one-species papers (0.0125: Luo) · **P4b** rows without a species (0.0048) · **P4c** higher-taxon rows (0.0005) | 0.0178 |
| Trait names | **P8a** no usable column name (0.0043) · **P8b** heading or statistic words in the name (0.0023) · **P8c** printed codes not written out (0.0005) | 0.0071 |

**Scorer, 0.038**
- **S1** pair names by values when a trait has fewer than 5 species: **0.0343**. This covers Orr, Brant, Oliveira, Tsai, Mirzaee and Tran.
- **S6** case, space and hyphen normalisation: 0.0014.
- **S4** species spellings: 0.0012.
- **S2** many-to-one names: 0.0006.
- **S3** other unpaired names: 0.0003.

**GT, 0.022**
- **G6** species the GT doesn't cover for a trait: 0.0111. Mostly Schirmel's spiders.
- **G1** GT values not printed as written: 0.0048.
- **G2** GT species names not printed as written: 0.0041.
- **G4** GT typos: 0.0015.
- **G5** GT keeps a code the paper defines: 0.0007.

**Scorer or GT, 0.0165 (W):** a decoded meaning worded by the paper's legend, against different words in the GT.

**Unresolved, 0.021**
- **U2** a GT value in a table but not in a row naming the species: 0.0100 (MacDonald, Pessoa).
- **U5** other values: 0.0055. This includes Noriega's "endo.sma", a code with no legend entry.
- **U3** other numbers: 0.0034.
- **U4** fewer copies than the GT: 0.0021.

**Owner choices, and fixes that come with risks:**
- **S1 has a second possible owner.** Some of its rows could also be fixed in the pipeline, for example by writing out "Head.w" (Brant). They are counted as the scorer's because pairing alone recovers them.
  - **The risk:** pairing by values within one species could pair two different traits whose values coincide. Hundreds of specimen rows make that unlikely, but a scorer change shifts every baseline, so it needs your decision.
- **G6 also contains a pipeline error.** The spiders' "Body size" rows belong to the GT. The Ballooning and Hunting values written under the beetle names belong to the pipeline (P2).
- **P6a mixes two things:** legend entries the legend list misses (legend tables, list items) and generic keys pooled across variables (Guariento). Splitting it would need a second pass over the decoder records.

## Shadow test of few-species trait pairing (`SHADOW_PAIRING.txt` / `.json`, 2026-12-12)

**What it is.** A read-only shadow of the repeatable scorer; `source/evaluate.py` is unchanged and no baseline moves. It proposes trait-name pairs only where the scorer can't pair by values (fewer than 5 shared species). Each proposed pair is reported with:
- shared species, GT rows and run rows
- **agreeing rows, counted with multiplicity, and distinct agreeing values**
- agreement, and the best competitor's agreeing rows
- name similarity
- the majority unit and statistic on each side

**Verdict rules**
- **Accepted:** agreement ≥ 0.8, no competitor within half the best's agreeing rows, and EITHER ≥ 20 agreeing rows with ≥ 5 distinct values (many independent observations) OR ≥ 5 agreeing rows with name similarity ≥ 0.75.
- **Rejected:** agreement < 0.5.
- **Unresolved:** everything else. Unresolved pairs never count as matches.

**Results (80 papers, tables only)**

| Run | Mean F1, current scorer | With accepted pairs | Change |
|---|---|---|---|
| gemma | 0.6623 | 0.6847 | +0.0225 |
| frozen v24 | 0.6783 | 0.7000 | +0.0217 |
| Bonsai | 0.6621 | 0.6846 | +0.0225 |

The change is almost the same for every run, so comparisons between runs hold (they shift by under 0.001).

**Accepted (10 pairs per run, in 4 papers)**
- **Orr2024:** "gaster segment length" → "Second Tergite of Gaster Length". 919 of 919 rows agree, 915 distinct values. F1 0.963 → 1.0.
- **Brant2021:** "Head.w" → "head width" and "Intertegular.d" → "intertegular distance". 240 of 240 each (116 and 81 distinct). The crossed pairs agree on only 14 rows (6%), a measure of coincidence. F1 0 → 1.0.
- **Oliveira2022:** two ratios, and "count of hairs crossing mesosoma profile" → "Pilosity". 40 rows each, 24–33 distinct. F1 0.30 → 0.44.
- **Mirzaee2023:** "Width" → "Ootheca width" and similar. 5 of 5 each, names alike. F1 0 → 0.625.

**Unresolved, rightly**
- **Tran2022:** the same measures for two apparatus (free-flight chamber and tethered mill), with run names that don't say which. 4 rows each, and a rival pairing agrees on 2.
- **Mirzaee's SD rows:** 1 row each.

**What this does to the owner split's S1 (0.034 upper bound).** About 0.022 of it is recoverable with evidence. The rest is something else:
- **Tran (0.006)** needs the apparatus in the trait name (pipeline naming).
- **Tsai2020 (220 rows)** is not a few-species case. Its GT names one printed trait two ways, "reproductive photoperiod" (98 rows) and "reproductive photoperiodism" (220 rows). The run's single "photoperiod" column pairs with the first, and the one-to-one rule leaves the second unpaired. That's a GT inconsistency, or a many-to-one question for the scorer.

**Recommendation:** keep the strict scorer as it is, and report the shadow pairing as a second, labelled score next to it. Adopting it into the repeatable scorer moves every baseline, so that's your decision.

## Legend-list gaps, traced step by step (`LEGEND_GAPS_gemma_80.txt`, 2026-12-12)

The side discussion asked two things: where the "legend list" misses (owner split P6a) are lost, and how the earlier 0.0206 relates to the 0.035.

**Reconciling the figures.** There are three misses-only figures, kept apart on purpose. They come from three slightly different row selections and have not been reconciled row by row.

| Figure | Source | Selection |
|---|---|---|
| **0.0206** | `DECODE_gemma_80.txt` | J/K misses whose right entry the decoder lacked: no entry 0.0106, only another variable's key 0.0088, no passage 0.0012 |
| **0.0202** | owner split P6a | the same idea; start/end ranges moved out (Cerini, now P5r), stage-N rows with decoder records added |
| **0.0210** | `LEGEND_GAPS_gemma_80.txt` total | the selection re-derived by `legend_gap_check.py` (77 papers; the three prose papers have no such rows). Its rounded step losses below sum to 0.0209; the rest is rounding and the ~0 "number" row. |

The owner split also counts the spurious twins of these misses (0.0143), so its full P6a is **0.0345**. A perfect fix would recover the misses and their twins, up to about 0.035.

**The trace.** For each such missed GT row, the check follows the code in the cell and the GT's meaning:
1. Is the code printed with its meaning in a definition shape ("pl= polylectic", "0. No-nester", "E: eggs", "(0) Monodomy", the next table cell, "Day (ActDay)")?
2. Is that text inside an inventory passage?
3. Was the passage offered to the column?
4. Did gemma write the entry?

| Step that loses the entry (misses only) | Loss |
|---|---|
| **Printed, never cut into an inventory passage** | **0.0104** |
| — in a table cell (Vidal 343 rows, Kratschmer 246, Tonelli 118) | 0.0068 |
| — in a text note (Guariento's S1 key, Taillefer's "Overwintering stage – E: eggs, L: larvae …") | 0.0030 |
| — in a list item (Tonelli) | 0.0006 |
| No printed code–meaning pair (category scores, composite GT values, keyless abbreviations like "poly", 0/1 read as "No") | 0.0075 |
| In a passage, but not offered to the column | 0.0005 |
| Offered, and gemma wrote no entry or another meaning (Uemori, Tonelli) | 0.0017 |
| Written and offered, not matched to the cell | 0.0008 |
| Total (77 papers, prose papers left out) | 0.0210 |

**Conclusion:** most missing entries are cut out before the reader sees them, above all legend tables and table notes. The reader dropping entries it was given is small, and so is the passage selector.

That supports starting with definition tables, the order the side discussion proposed:
1. find the legend tables;
2. keep each entry's variable;
3. associate the variable with the column;
4. decode per column.

**Limits:** matching is by definition shape and word overlap, so a few false matches remain (Kratschmer's "A" in a reference list). The counts are per row and per distinct entry (paper, column, code, meaning).

## Cases

| # | Case | Kind(s) | Cost to the mean |
|---|---|---|---|
| 1 | Schirmel2012: the largest spurious-row case | 1 (a mid-table "Spiders" heading isn't used, so Ballooning and Hunting go out as "Dispersal" and "Feeding") and 4 (the GT has no spiders); 2 GT errors | spurious rows 0.0071 |
| 2 | Cao2024: column role | 2: the Species column was tagged a trait (frozen 0.913 species → 0.641 trait); whole paper lost | 0.0125 |
| 3 | Chichorro2022: unread table | 1: an 881 × 113 table is beyond the head reader and never enters the plan | 0.0125 |
| 4 | Viza2023: source vs GT representation | 4: fuzzy-coded category columns that the GT folds into category names; the 672 spurious rows come from the scorer pairing one category column per trait (5) | 0.0125 |
| 5 | Eckert2023: decoder decision | 3: the right legend entry was offered; nimble QK answered "word" for "GenForager" (0.526), "Litter" and "Soil" | ~0.002 |
| 6 | Brant2021: trait remapping | 5: all 480 values right; names "Head.w" / "Intertegular.d" unpaired (similarity 0.63–0.67; value pairing needs ≥ 5 species, the paper has 1) | 0.0125 |
| 7 | Noriega2023: gemma vs Bonsai | 5, set off by the reader's naming: Bonsai's written-out names move the scorer's one-to-one name pairing onto the GT's species-mean names; values and columns are the same as gemma's | ~0.001 (5,500 rows) |

Each case folder has a `CASE.md` (stage by stage, with the verdict) and these files:

| File | What it holds |
|---|---|
| `source_t<k>.html` / `.txt` | The table as MinerU wrote it, and its grid with row and column numbers (head rows, sample rows) |
| `head_reader.json` | What the head reader returned: start, head rows, column names with groups and details, body rows it set aside |
| `decisions.json` | Per column: base tag (column tree) and its probability, final tag (plan, all layers), meaning name, relevance answer. Per table: kind, relevance, structure, joined pages. |
| `decode.json` | The decoder's record: legend passages offered (with text), QL choice, and per cell the entries offered, QK code-or-word, the choice and the term written |
| `rows_written.csv` | The run's rows from the case tables, each with its source cell and the scorer's verdict (matched / spurious in scope / outside the GT's traits) |
| `gt_rows.csv` | The GT rows of the case: the scorer's key, matched or missed, the run row they matched (with its source), and the trace's stage |
| `spurious.csv` | In-scope spurious rows, with their source cell, why they are spurious, and the GT values for the same species and trait |
| `scorer.md` | The scorer's path: species and trait renames, the matcher's notes, counts per case trait, and the scorer's own coverage table |
| `summary.json` | Counts |

## Limits

- **How the spurious rows are traced.** The spurious block is split by cause for all 80 papers (`FP_gemma_80.txt`). Cases 1, 4 and 5 show them source cell by source cell.
- **The labels come from rules.** The stage labels behind the accounting come from rules (value agreement, source-cell search, decoder records). These seven cases, and about 15 earlier ones, were checked by hand.
- **One install.** The runs are on today's Ollama install. Frozen v24 (2026-11-21) differs in places, for example Cao2024.
- **These files contain table excerpts from the papers.** Whether to share them is your decision.

## Scripts (in the folder above)

- `miss_trace.py`: re-assembly with sources, and the trace
- `miss_report.py`: stage report
- `decode_diag.py`: decoder records
- `accounting.py`: exact split
- `case_bundle.py`, `run_bundle.sh`: these cases

Scratch copies and the run roots are on the remote in `~/model_tests/miss_trace/`.
