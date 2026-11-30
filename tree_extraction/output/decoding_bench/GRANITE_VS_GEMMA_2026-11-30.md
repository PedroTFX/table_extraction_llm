# Revised gold (Vidal S2) and granite4.2:8b against gemma4:e4b (2026-11-30)

## 1. The gold revision

The user added Vidal2023's supplement S2. Its Tables S3 (ants) and S4 (bees) print every trait state with its
number, so all 24 of Vidal's gold codes are now **defined** (`gold_2026-11-30.json`, `write_gold_2026-11-30.py`).
Before, they were 'not defined', 'convention' or 'abbreviation'.
- All 249 gold quotes are printed in the paper's units (`QUOTES_2026-11-30.txt`).
- Continuation rows such as "(2) Group" carry no trait name, and some are printed identically for several traits
  ("(Binary) | (1) Yes" ×3, "(2) Medium" ×2). Their coverage counts any printing.
- The benchmark now has 203 defined / abbreviation codes and 7,898 rows (180 / 7,442 before).

**Production on the revised gold** (step 0, `BASELINE_2026-11-30.txt`, labels `baseline_review_labels_2026-11-30.csv`):

| Gold | Rows right | Rows still coded | Rows wrong |
|---|---|---|---|
| 2026-11-29 | 6,192 / 7,444 (83.2%) | 1,140 | 112 |
| 2026-11-30 | 6,253 / 7,900 (79.2%) | 1,333 | 314 |

Of Vidal's 456 new rows, production gets 61 right and leaves 193 coded. The other 202 got another variable's
fire-recency categories.

C4 stays at the fixed 83%; production's own rate on this gold is now 79.2%.

## 2. Earlier readers rescored on the revised gold

Answers are unchanged (`regold`). Their bundles predate S2, so Vidal's new evidence could not be in them. Labels:
`reader2_labels_*_g1130.json`. All of Vidal's stated answers are wrong (fire categories, or the code itself).

| Reader | Right (codes / rows) | Wrong codes | Hallucinations | C1 | C2 | C3 | C4 |
|---|---|---|---|---|---|---|---|
| base+v2 | 136 / 6,373 (80.7%) | 12 | 1 | 135/174 FAIL | FAIL | PASS | FAIL |
| **base+v3** | 136 / 6,373 (80.7%) | 11 | 1 | 135/174 FAIL | FAIL | PASS | FAIL |
| A | 129 / 5,882 | 12 | 5 | FAIL | FAIL | FAIL | FAIL |
| B | 127 / 6,123 | 10 | 4 | FAIL | FAIL | FAIL | FAIL |
| C | 136 / 6,360 | 12 | 4 | FAIL | FAIL | FAIL | FAIL |

On the revised gold, C3 passes for the base readers: only Fiedler's "obligate" remains. Vidal's fire-category answers
are now decoded-wrong instead of hallucinations, so C2 fails.

## 3. gemma4:e4b and granite4.2:8b, same everything else

Both runs use the base prompt (`column_reader.PROMPT`) and check v3, with temperature 0, one call per column, run
sequentially. Each built its combined bundles on the current markdown, which includes S2, so the bundles are
identical for the two models. Code: `column_reader3.py reader base <model>`. Runs:
`reader2_base-gemma4_2026-11-30_1344.json` and `reader2_base-granite4.2_2026-11-30_1347.json`. Open cases were judged
by eye. Gemma's labels carry over from the earlier base run wherever its answer is identical (temperature 0, same
bundle); its 5 new answers were all wrong.

granite4.2:8b came from ollama.com (`granite4.2:8b`, 5.3 GB download, Apache 2.0).

**Accepted outputs, codes the paper defines** (203 codes, 7,898 rows)

| | gemma4:e4b | granite4.2:8b |
|---|---|---|
| right | **139 codes, 6,458 rows (81.8%)** | 122 codes, 5,410 rows (68.5%) |
| check refused a right answer | 20 / 213 | **27 / 1,533** |
| check caught a wrong answer | 20 / 899 | 5 / 94 |
| decoded wrong | 12 / 201 | **5 / 90** |
| reading failure ("not stated" with the evidence present) | 6 / 74 | **29 / 535** |
| retrieval failure | 6 / 53 | 15 / 236 |
| **raw readings** right / wrong / not stated (codes) | 159 / 32 / 12 | 149 / **10** / **44** |
| raw readings right (rows) | 6,671 (84.5%) | **6,943 (87.9%)** |

**Codes with no printed meaning** (34 codes)

| | gemma4:e4b | granite4.2:8b |
|---|---|---|
| hallucination | 1 (Fiedler 'obligate', 123 rows) | **0** |
| correctly unresolved | 16 | **27** |

**Against the fixed criteria**

| Criterion | gemma4:e4b | granite4.2:8b |
|---|---|---|
| C1 right ≥ 90% of codes with evidence in the bundle | 138/182 (75.8%) FAIL | 119/182 (65.4%) FAIL |
| C2 wrong ≤ 3% of codes (6.1) and ≤ 1.5% of rows | 12 codes, 2.5% FAIL | **5 codes, 1.1% PASS** |
| C3 hallucination ≤ 2 | 1 PASS | **0 PASS** |
| C4 rows right ≥ 83% (production on this gold: 79.2%) | 81.8% FAIL | 68.5% FAIL |

**Cost per column:**

| | Median | Largest | Total | Loaded size |
|---|---|---|---|---|
| gemma | 1.6 s | 5.6 s | 146 s | 3.3 GB on the GPU |
| granite | 2.2 s | 10.6 s | 180 s | 8.1 GB on the GPU |

The local PC must also be able to run whatever is chosen (one GPU). Granite's 8.1 GB footprint needs checking there.

## 4. What it tells us

**Granite reads more carefully, and its errors are omissions, not inventions.**
- Wrong raw readings fall from 32 codes (1,100 rows) to 10 (184 rows).
- It has no hallucinations, and it passes C2, which gemma fails. It does not take the fire categories for
  polymorphism or foraging, except two polymorphism codes.
- Where gemma guesses, granite says "not stated":
  - Noriega: all 10 codes, where gemma answers 'endocoprids';
  - Normandin: 2 codes;
  - Vidal: 5 codes;
  - Tonelli: 4 codes.

  That costs C1, but these are flagged codes, never wrong values.

**Granite loses on the quote format, not on reading.** Its raw readings cover more rows than gemma's (87.9% against
84.5%). But the check refused 1,533 rows of right answers: granite writes the variable's name in front of the printed
pairing, so the quote is not printed as written:
- "overwintering stage: P = pupa" (Teder, 4 codes, 604 rows);
- "Trophic specialization: (GE) generalist." (Graf, 254 rows);
- "Hibernation_Larva: 1 – hibernation …" (Guariento, 292 rows);
- "Lecty (oligolectic or polylectic)" for Forrest, which is not in the cited passage.

The check is right to refuse these as written. They are a contract failure, not a pairing failure.

**Granite's remaining wrong readings are the same identity cases gemma has:**
- Tonelli t7c14 takes items from the depth legend ("0=within excrement");
- Uemori t3c6 has the opposite keys the paper prints;
- Vidal t11c14 has two fire-category codes.

**Neither model passes C1 or C4.** gemma is the better reader as things stand: 81.8% of rows right, against
production's 79.2% on the same gold. Granite is the safer one: 1.1% of rows wrong against 2.5%, and no
hallucinations. Its ceiling, if its quotes were verbatim, is higher than gemma's (raw readings 87.9% of rows).

## 5. Not done

- **Granite's quote contract.** No prompt change was tried for it. The check was not loosened: a quote prefixed with
  the variable's name is not what the passage prints.
- **The independent retrieval confirmation** on papers outside the benchmark is still required before adoption.
- **Granite on the local PC** (memory) is not checked.

## 6. Granite with a stricter quote contract (variant Q, run 2026-11-30_1513)

Variant Q is the base prompt with only the quote instruction changed. The quote must be one unbroken stretch of the
passage, with nothing added (no variable name or label) and nothing left out. The made-up example: the passage
"Habitat: K = karst slope, M = meadow" gives the quote "M = meadow" for M, not "Habitat: M = meadow". The example is
printed in no paper. Everything else is as in section 3, and check v3 is unchanged. Run:
`reader2_Q-granite4.2_2026-11-30_1513.json`, labels `reader2_labels_Q-granite4.2_2026-11-30_1513.json`.

| | gemma, base | granite, base | granite, Q |
|---|---|---|---|
| right (accepted) | **139 codes, 6,458 rows (81.8%)** | 122 codes, 5,410 rows (68.5%) | 126 codes, 5,022 rows (63.6%) |
| check refused a right answer | 20 / 213 | 27 / 1,533 | **28 / 1,996** |
| decoded wrong | 12 / 201 | **5 / 90** | 8 / 150 |
| reading failure | 6 / 74 | 29 / 535 | 24 / 473 |
| raw readings right (codes / rows) | 159 / 6,671 (84.5%) | 149 / 6,943 (87.9%) | **154 / 7,018 (88.9%)** |
| hallucinations | 1 | **0** | 1 (Cao M14, 3 rows) |
| C1 / C2 / C3 / C4 | FAIL / FAIL / PASS / FAIL | FAIL / **PASS** / PASS / FAIL | FAIL / FAIL / PASS / FAIL |

**The contract change made the format problem worse, not better.**
- Granite kept the label prefix: "overwintering stage: P = pupa" (Teder, 604 rows) is unchanged.
- It now often quotes the meaning alone, without the code. These are right readings the check can't link:
  - Guariento t4c17 and t4c7, 894 rows ("adults feed on flower nectar");
  - Tonelli t7c17 ("diurnal");
  - Uemori2021 t10c6 and Uemori2022 t3c5.

  "Shortest" appears to win over "shows the code".
- Its reading improved slightly: raw readings are now 88.9% of rows, the best of any run. But accepted output fell to
  63.6%, and three more wrong codes (Vidal t11c8's fire categories, Tonelli t7c13 '5') took C2 from PASS to FAIL.

**Where this leaves granite.** Granite's readings are the most accurate of any model or prompt so far. But neither
contract gets it to quote what the check can verify, and the check is not loosened to fit. Gemma stays the better
reader in accepted output. Other ways to get a verifiable quote from granite would change the method, not the
wording:
- ask for the passage and the code's position instead of a copied quote;
- or let code cut the quote from the cited passage around the meaning granite names.

Either is a design decision, not tried here.

## 7. Meaning only: the quote and the check ignored (user, 2026-11-30)

Each model's own reading is judged by meaning alone, as if every stated meaning went out. Script and full lists:
`meaning_only_2026-11-30.py`, `MEANING_ONLY_2026-11-30.txt`. Five answers that word coverage had marked right were
corrected by eye to wrong: a legend's whole phrase (gemma: Normandin P/O, Wallon t35c14) and 'no/yes' (granite,
Gathof '1'). On codes with no printed meaning, any stated meaning other than the code itself counts as a
hallucination (strict).

| 203 codes, 7,898 rows | gemma4:e4b | granite4.2:8b | granite4.2:8b, Q |
|---|---|---|---|
| right | 155 codes, 6,614 rows (83.7%) | 148 codes, 6,930 rows (87.7%) | **154 codes, 7,018 rows (88.9%)** |
| wrong | 36 codes, 1,157 rows (14.6%) | **11 codes, 197 rows (2.5%)** | 13 codes, 231 rows (2.9%) |
| not stated | 12 codes, 127 rows | 44 codes, 771 rows (9.8%) | 36 codes, 649 rows (8.2%) |
| C1 right ≥ 90% of 182 codes with evidence | 154 (84.6%) FAIL | 145 (79.7%) FAIL | 152 (83.5%) FAIL |
| C2 wrong ≤ 6.1 codes and ≤ 1.5% of rows | 36, 14.6% FAIL | 11, 2.5% FAIL | 13, 2.9% FAIL |
| C3 hallucinations ≤ 2 | 18 codes, 798 rows FAIL | **4 codes, 402 rows** FAIL | 10 codes, 456 rows FAIL |
| C4 rows right ≥ 83% (production 79.2%) | 83.7% PASS | 87.7% PASS | **88.9% PASS** |

**By meaning, granite is clearly the better reader.**
- It is right on more rows (87.7–88.9% against 83.7%).
- It is wrong on about a sixth as many rows (2.5% against 14.6%).
- It invents much less (4 hallucinated codes against 18).

Gemma's 1,157 wrong rows come mainly from:
- Guariento '0' (378);
- Noriega's ten size codes (287), which granite leaves unstated;
- Vidal's fire categories and diet codes (282);
- Tonelli's nest-type items.

Granite's 11 wrong codes:
- Tonelli's depth legend for t7c14 (3 codes) and t7c18 '7';
- Uemori t3c6, the two opposite keys the paper prints;
- two of Vidal's polymorphism codes (fire categories);
- Gathof 'no/yes' and Wallon's whole legend phrase.

Its 4 hallucinations are Fiedler's "just 1–3 lycaenid species" (2) and Wallon's iridescence legend on the diurnal
column (2).

**Granite still fails C1, C2 and C3 by meaning.**
- C1: it answers "not stated" on 36–44 codes (Noriega 10, Vidal, Tonelli, Normandin).
- C2: 11–13 wrong codes against a limit of 6.1. Without the paper's own Uemori conflict, 9–11.
- C3: 4 hallucinations against a limit of 2.

So the check's job, for granite, would mostly be catching those few identity errors, not filtering wrong readings.
