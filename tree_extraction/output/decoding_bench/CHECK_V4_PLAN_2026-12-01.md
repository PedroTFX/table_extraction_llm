# Check v4: plan and acceptance criteria (fixed before any rule was run, 2026-12-01)

**Why.** The C1 audit (`C1_AUDIT_2026-12-01.md`) found that 20 of the 31 failures on definitions in the bundle are
right readings that check v3 refuses. Recovering them is the only single change that could take C1 past 90%.

**What stays frozen:**
- the readers' recorded answers (step 3A: `base-gemma4-struct_2026-12-01_1256`, `base-granite4.2-struct_2026-12-01_1258`);
- the structured bundles (rebuilt deterministically and asserted equal to each run's recorded bundle);
- gold 2026-12-01, the A2 gate, and the held-aside data.

No model is run.

## Principle

v4 accepts everything v3 accepts. Where v3 refuses, v4 may correct the answer's form: the passage it cites, a
quote that crosses a context marker, the category inside a longer meaning, the wording, or a gloss.

**The pairing test is always v3's own, applied to the corrected answer.** Specifically:
- the corrected meaning is printed words, cut from the model's own meaning or matched to the quote word for word;
- the corrected passage is one where the quote is printed;
- the evidence for the specific code–meaning pairing is still required.

A rule never adds a meaning the model did not give. Every accepted answer records the rule used, the corrected
meaning and the corrected passage (provenance), next to the original answer.

## Rules, one per mechanism of the audit

| Rule | Mechanism (audit) | Applies when v3 refuses with | Correction, then v3 again |
|---|---|---|---|
| R1 provenance | quote not in the cited passage (3) | "quote not printed in the passage" | Find the quote verbatim in another bundle passage, or in a passage's text with its structural-context markers removed. Cite that passage. |
| R2 category in a longer meaning | meaning runs past the category (10) | any refusal, when the meaning itself contains a printed occurrence of the code | Cut the meaning before the code. If the code sits inside an open bracket, cut at that bracket. Drop trailing naming words ("are referred as"). |
| R3 wording | minor wording or inflection changes (3) | "meaning not in the quote" | Take the quote's own words when they match the meaning word for word, in order and the same number of words. A word may differ only by an ending of at most 3 letters, with at least 3 letters shared ("hundred"/"hundreds", "narrow"/"narrowly"). |
| R4 glossed category | abbreviation category carries a gloss (2) | "abbreviation refused: the meaning is a list or a description" | Drop a bracketed gloss that holds no list separator ("Oligolectic (pollen specialist)" becomes "Oligolectic"). In a table-row passage, the row's cells and its "[same block]" rows count as the category's siblings: the category must be one whole cell, and no other cell may fit the code's letters. |
| R5 cut-off code | printed pairing shape not recognised (2) | "code and meaning not linked in the quote" | Set aside a printing of the code at the very end of the quote, with nothing after it (its own definition cut off), so v3's abbreviation route can apply to the rest. Keller's "… are referred as M, P" needs no new shape: R2 plus v2's naming clause cover it. |

R5 is designed from a single case (Taillefer's "Spe/Gen: Specialist/ Generalist – …, G"), so its effect is reported
separately.

## Acceptance criteria (gemma reader; 186 codes with definitions in the bundle)

| | Criterion |
|---|---|
| **C1** | **at least 168/186 (90.3%)**, with no regression: v4 accepts everything v3 accepts |
| **known wrong answers** | all 15 answers v3 caught stay refused: Guariento code 0 (code 1's meaning), Noriega ×10, Vidal t11c10/t11c11 ×4 |
| **pairing self-test** | all 442 wrong pairings stay refused; right pairings accepted no fewer than v3's |
| **C2, C3** | no regression relative to v3, with and without the A2 gate (passage level, on the corrected citation) |
| **granite** | the same rules on granite's frozen answers, not retuned and with no gemma-specific exceptions; recovered right readings and newly accepted wrong ones reported separately |

**Also reported:**
- recoveries by mechanism;
- the hand-built formats of checks v2 and v3 and the generated tails, under v3 and v4;
- C1 on 198 codes and C4;
- a case-level record of every answer whose verdict changes, for both readers, each checked by eye.

## Decision rule

**If every line passes,** v4 becomes the candidate check, but it is not adopted. The rules were designed after
seeing gemma's 20 cases, so passing here (and on granite) is encouraging evidence, not independent generalisation.
Confirmation on unseen papers is required before adoption.

**If any line fails,** v4 is not carried forward as it stands, and the failure is reported case by case.
