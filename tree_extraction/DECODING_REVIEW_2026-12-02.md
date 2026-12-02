# Decoding: what was tried, what went wrong, and what to do next (2026-12-02)

**Scope.** This review covers every decoding experiment from October to today. Decoding means turning a coded table
cell ("1", "TG", "endo.sma") into the meaning the paper gives it. It ends with my opinion on whether to continue the
current line, and a new approach for us to discuss.

**The goal, as you set it on 2026-11-28:**
- A decode is right when it carries the paper's meaning, whatever the wording.
- A code must never go out as a value.
- No hardcoded or paper-specific rules.

---

## Part 1. Everything that was tried

### Phase A: the decoder tree (October)

Gemma organised legends from gathered passages, code checked that terms were printed near the code, and nimble
decided (QK: is this value a code?; QV: which definition?; QB: which wording?).

| Attempt | Result | Problem |
|---|---|---|
| **decoder v1** | 97% on 8 dev papers, **63% held-out**; lost to production on shared papers | The dev set was easy. The first sign that tuning figures don't transfer. |
| **decoder v2** (frozen as v2d) | 82% of cells, 72% of codes on 69 papers | Still below production on Arnan, Lizee and Taillefer (term-boundary choices). Three iterations regressed only because a tested question was reworded (nimble's answers moved 0.7–0.98 with wording). |
| **decoder v3** | Full-run F1 0.441 → 0.470 | Adopted. Footnote layout as an option, comparison-letter and reference endings, list cells split. |

### Phase B: the legend inventory and its coverage (23–27 November)

Production reads meanings from a paper-level inventory of legend-shaped units. This phase tried to make that
inventory find more legends and pick the right one.

| Attempt | Result | Problem |
|---|---|---|
| **Legend scope** (a QL question gates each column's legend) | Lost 481–710 right rows, **gained 0** | Nimble said "none" on the right passage. Not adopted. |
| **Inventory audit** | It captures 87% of printed-pair rows | Half the "misses" were false alarms of our own `where()` check. The real ones were concentrated in Tonelli, Uemori and Kratschmer. |
| **Experiments A, B, C** (enumeration marks, wide head cells, definition rows) | +279 right rows in total, none lost | All in three papers. Never tested together or wired in. |
| **Boundary audit** | The tag strip deleted 305,000 characters in 72 of 82 papers, including real legends | Fixed as the opt-in `SAFE_TAGS`, **still off by default**. Page-split paragraphs are another loss. |
| **Legend coverage R2/R3/R3abc** (a code plus a header word anchors a legend) | R2: 31,157 candidates, mostly data rows. R3abc: 477 units | Low precision. Only 11/50 sampled candidates matched their target. |
| **Two-stage calibration** | Column precision 0.34 → 0.95 | Recall 0.87 → 0.68 (two Tonelli lists dropped). |
| **Selector misses** | Of 26 key misses: 7 selector, 8 upstream, 11 not targets | The header-word gate fails when a legend names its variable by a synonym, a footnote mark, or only its values. |
| **Identity route** (the model links a legend to a column) | Precision **0.69** | Linked place-name mentions to name columns. Not adopted. |

### Phase C: the redesign (28 November – today)

The new design: for each coded column, code builds a bundle of the passages that print its codes. Gemma reads the
bundle in one call and gives every code's meaning with a quote, or "not stated". Then something decides whether to
accept each answer.

**Steps 0 and 1 (no model).**
- **Production, scored by meaning:** 83.2% of printed-legend rows right, 15.3% still the code, 1.5% wrong.
- **Codes with no printed meaning:** 46% were invented.
- After Vidal's supplement was added to the gold, production scores 79.2%.
- **Retrieval:** the bundle holds 94% of defined codes, or 97% with header-word ranking and an abbreviation channel.
  Those two additions were designed after seeing the misses.

**The reader and its checks.** Criteria C1–C4: C1 right ≥ 90% of codes whose definition is in the bundle; C2 wrong ≤
3% of codes and ≤ 1.5% of rows; C3 ≤ 2 decodes of codes the paper never defines; C4 rows right ≥ 83%.

| Step | Result | Problem |
|---|---|---|
| **Column reader + check v1** | 85.0% of rows right | C1 76% (the check refused 20 right answers on wording); C3: 7 hallucinations |
| **Reader revision 2** | Check v2: 85.6% of rows | Its new shape let a truncated item through, so C2 failed by one code. The output-contract prompt was ignored. **The self-reported identity said "this column" for all 192 answers.** |
| **Check v3** (abbreviation discipline, item start) | C2 passes | C1 135/174; C3 still 7 |
| **Granite vs gemma** | Gemma 81.8% of rows, granite 68.5% | Gemma takes another variable's legend (22 codes, 917 rows). Granite stays silent (44 codes). |
| **Structured bundles** (headings, list intros, continuations) | Definitions in the bundle: 182 → 200 of 203 | Rules checked by eye (33/40 continuations right) |
| **Step 3A** (gemma on structured bundles, check v3) | 83.3% of rows right (C4 passes) | C2 fails at 1.54% of rows: 6 Vidal codes |

**The identity gate: does this legend belong to this column?**

| Step | Result | Problem |
|---|---|---|
| **3B, whole passage** | Recall 60–66% | Its rejections contradicted its own evidence (50/54) |
| **Design A, then A2** (the model judges one legend span at a time; code cuts the spans) | Recall 93%; with it, C2 and C3 pass | Removes right decodes (30 rows on tuning) |
| **Design B, two-call B** (the model copies the legend's label, then decides) | Worse than A2 on every measure | The line was closed and **A2 frozen** |

**The C1 audit and check v4.**
- **C1 audit:** of 31 failures, **20 were the check refusing right readings** and 11 were model errors.
- **Check v4:** five form-correction rules, one per audit mechanism.
  - C1 155 → 175/186.
  - Ungated C3 rose 1 → 2 (a correct pairing of the wrong variable).
  - With A2, every criterion passed for the first time, at exactly 168/186.
- **Candidate:** gemma + v4 + A2. It was not adopted.

**The one-shot unseen test (grit-only, blind, 2 December).**

| | C1 (48 codes) | C2 | C3 | C4 (1,446 rows) |
|---|---|---|---|---|
| raw readings, before any check | **46 (95.8%)** | | | |
| v3 or v4, ungated | 42 (87.5%) | 0 | 1 | 43.6% |
| **candidate (v4 + A2)** | **37 (77.1%)** | 0 | 1 | **42.6%** |

- The candidate fails.
- **v4 changes nothing:** its five tuning rules find no target.
- **A2 removes 5 right decodes and no wrong one.** All five are in passages that define several variables.
- **C4 can't pass:** one code whose definition never reached the bundle holds 678 of the 1,446 rows.

**Check L: the pairing check handed to the LLM (2 December).** One yes/no call per answer: does the passage give
this code this meaning?

| | C1 | C2 | C3 | Self-test: wrong pairings refused |
|---|---|---|---|---|
| v3 | 155 | 6 codes | 1 | 442/442 |
| gemma verifier | 173 | 19 | 15 | 249/442 |
| granite verifier | 174 | 20 | 15 | **14/442** |

- Both models say yes to almost everything (gemma 211/215, granite 213/215).
- Yet the evidence they copy usually shows the right pairing: in 149 (gemma) and 259 (granite) of the wrong pairings
  they accepted.
- Not carried forward. grit-only was not run again.

---

## Part 2. The problems, across all of it

**1. Components shaped on tuning cases don't transfer.**
- Decoder v1: 97% → 63%.
- Check v4: +20 codes on tuning, +0 on grit-only.
- A2: on tuning, it removed wrong legends at a small cost. On grit-only it removed only right ones.
- Every "pass" we got came from a design built while looking at the same papers it was scored on. The candidate
  passed tuning at exactly the bar, with no margin.

**2. The gatekeepers stack, and each costs recall.** On grit-only, the reader was right 46/48. The check brought that
to 42 and the gate to 37. The part that reads generalises; the parts that filter are where the tuning shape lives.

**3. A model asked to judge an answer it is shown is not a judge.** This happened four times:
- the reader's self-reported identity: 192/192 "this column";
- 3B's rejections contradicted their own evidence;
- check L with gemma;
- check L with granite.

Yet the same models locate evidence well when they copy it.

**4. Retrieval loses whole columns, and that dominates rows.**
- On grit-only, one missed definition caps C4 at 53%.
- On tuning, Vidal's 6 wrong codes come from a key whose real definition (supplement S2) was not in the bundle, so the
  reader took a similar-looking key.

**5. Our measurement is built from our own rules, and it is small.**
- **The grit-only gold** counts a code in C1 only if check v3's own pairing test could establish its definition. The
  cases a better check would win (70 codes, 1,404 rows, "pairing not established") count in no criterion.
- 116 codes were set apart by an alphabetical rule.
- C1 rests on 48 of the 253 coded entries, where one code is 2.1 points.
- **The tuning gold** was labelled by me, and part of it is still unchecked by you. The inventory work showed that
  our `where()` check overcounts printed pairs.

**6. The gain over production is modest, and unmeasured on unseen papers.**
- On tuning, rows right:
  - production 79.2%;
  - v3 83.3%;
  - the best candidate 87.0%.
- Nothing from phase B or C is wired into the pipeline.

---

## Part 3. Is it failing "by a lot" on grit-only? My opinion

**It fails by a lot as a configuration. It doesn't fail at its core.**
- The **reader** (one gemma call per column, on a bundle of that column's passages) was right on 46 of 48 unseen codes.
  That is as good as on tuning (94%), and it is the only component that transferred.
- What failed is what we built around it, and the measurement:
  - the regex check refused 4 right readings;
  - the gate removed 5 right readings;
  - one retrieval miss holds half the rows;
  - the gold only sees the codes our own regex could establish.

**My opinion: stop this line of experiments, but keep its core.**

**Stop:**
- **No more check rules** (v5, v6, …): each round fits the papers we looked at.
- **No more model yes/no judges or gate variants.** Four tries failed the same way.
- **No more grit-only runs of variants of the same layer.** Its value as a test drops with each look, even blind.

**Keep:**
- QK (which values are codes);
- the structured bundles;
- the column reader;
- the rule that a code never goes out as a value (an undecoded code is flagged and kept as provenance).

**Change:**
- how an answer is accepted;
- how retrieval recovers a missing key;
- above all, how we measure.

---

## Part 4. A new approach, for discussion: read once, accept by consistency, measure on a human gold

### 4.1 Acceptance by consistency, not by judgement

**Today's acceptance** is a verdict on each code's answer: a regex shape, a yes/no model call, or a gate. Each one
either fits the tuning papers or agrees with whatever it is shown.

**The proposal:** accept the reader's key as a whole, with two kinds of test.

1. **Geometry, code only.** The quote must be printed in the bundle, and the meaning must not be the code itself.
   (Kept from check L; no shape rules.)
2. **Key consistency, decided by the model.** A column's key is one-to-one: two codes of one column can't share one
   meaning. That is a property of every key, not of any paper's layout.
   - When two codes get the same meaning, the clash goes back to the model, following the project's rule that clashes
     go back to the model.
   - The re-ask shows the column again with the clashing codes named.
   - Codes still clashing after one re-ask stay undecoded and flagged, never output as a value.

**Why this, from the data we already have.** I measured the simplest version on the tuning answers today: drop every
code in a clash, with no re-ask. No model was run.

| gemma reader | C1 (186) | C2 codes (rows) | C3 | C4 |
|---|---|---|---|---|
| v3 (baseline) | 155 | 6 (1.54%) | 1 | 83.3% |
| trust the reader (geometry only) | 175 | 21 (11.59%) | 15 | 87.9% |
| **geometry + no clashes** | **174** | **7 (1.58%)** | **7** | 86.5% |
| v4 + A2 (the candidate, for reference) | 168 | 0 | 0 | 87.0% |
| geometry + no clashes + A2 | 167 | 1 (0.04%) | 3 | 86.1% |

- **The clash rule removes 22 errors (14 wrong, 8 hallucinated) and 3 right codes.** It catches Scalercio's shared
  "first month", Noriega's parts, Vidal's yes/no read as categories, Wallon's variable names and Normandin's whole
  list.
- **On the granite reader it changes little** (2 clashes), because granite says "not stated" instead of repeating a
  meaning.
- **What it leaves** (gemma):
  - Cao's 3 sentences about codes the paper never defines;
  - Fiedler's 0/1 convention (2);
  - Scalercio 6;
  - Wallon's colour description;
  - Vidal's fire categories read for 2 other columns (6, a retrieval/identity problem);
  - one Noriega code.
- **Caveat:** these figures are on the tuning answers we have studied, so they are in-sample. The rule wasn't fitted
  to them (one-to-one holds for any key), but how big its effect is still needs an unseen test.

**What this gives up.**
- Precision on wrong-variable legends: they pass if the key is internally consistent (Vidal's fire categories).
- Hallucinations on undefined codes, when the reader writes a distinct sentence for each one (Cao).

Both are smaller than what the gate costs on unseen papers. They could be handled by the retrieval change below, not
by another gate.

### 4.2 Retrieval that can ask for more

**When it applies:** the reader says "not stated" for most of a column's codes, or a clash survives the re-ask.

**What happens:**
- The model gets one more call with an outline of the paper: headings, table and figure captions, table notes, and
  supplement table titles, each with an id.
- It picks up to N units to read, and the column is read once more with them added.
- This is one extra call per affected column, sequential, so it runs locally too.

**What it targets:**
- grit-only's 678-row miss;
- Vidal's S2, the cause of most tuning wrong codes;
- the legends that name their variable by a synonym (selector misses).

### 4.3 Measurement first: a human gold on unseen papers

This is the part I think matters most, because every result above is limited by it.

**The plan:**
- For the grit-only papers with coded columns, you record for each coded entry whether the paper prints its meaning
  and where, independent of our rules.
- The GT term already gives the meaning; the missing fact is "printed or not".
- I would prepare the sheet blind (codes and GT terms from the workbook, no outputs of ours) and never read your
  labels case by case. Only totals come back.

**What that would fix:**
- the 70 "not established" and 116 set-apart codes become measurable;
- the gold stops depending on check v3;
- C1 would rest on more than 48 codes.

**What it costs:** your time. 21 papers hold about 137 entries after the set-aside, or 253 including it.

**If that's too much:** a smaller set of newly annotated papers would serve the same purpose.

### 4.4 Order

1. **Agree the gold plan** (4.3), and fix the criteria and the procedure before anything runs.
2. **Build 4.1 on tuning:**
   - the clash re-ask prompt with made-up examples;
   - report the drop-on-clash and re-ask versions apart;
   - no other change.
3. **Build 4.2 on tuning**, measured apart from 4.1.
4. **One run on the human-labelled unseen gold.** The total is reported against production's decoding on the same
   papers, not only against C1–C4.

### 4.5 Alternatives I considered

| Alternative | For | Against |
|---|---|---|
| **Keep v3, no gate** (best on grit-only: 42/48, C2 0) | Nothing to build | Fails C2 on tuning (Vidal). Its refusals depend on each paper's format. |
| **Blind second reading** (a verifier that never sees the answer; accept when two readings agree) | The models locate pairings well when unprompted | Twice the calls. Errors may be correlated (same model, same bundle). Agreement still needs a test that isn't a wording rule. |
| **A bigger verifier model** | Simple | Granite (8B) was worse than gemma. Runs locally only if it fits one GPU. |
| **Forced choice** (which of the column's meanings is this code's?) | No yes/no deference | Close to the clash idea, with more calls. |

---

## Questions for the discussion

1. Do you agree to stop iterating on checks and gates, and to keep the reader?
2. Is the clash rule acceptable as "code checks consistency, the model resolves clashes", or does it cross your
   "model decides, not code" line?
3. Can you label the grit-only coded entries (or a new set), and how many?
4. Should success be judged against production on the same unseen papers, rather than only against fixed bars?
