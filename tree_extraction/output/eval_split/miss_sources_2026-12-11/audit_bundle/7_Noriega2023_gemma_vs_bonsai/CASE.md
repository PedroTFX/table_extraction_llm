# Case 7 — Noriega2023: why Bonsai loses ~5,500 rows that gemma keeps

**Totals, tables only:**
- **gemma:** TP 34,617, FN 420, spurious in scope 0 (F1 0.994)
- **Bonsai:** TP 29,114, FN 5,923, spurious in scope 130 (F1 0.906)

The column tags are byte-identical in the two runs; only the text reader differs. In mean-F1 terms the gap is about 0.001. In rows it is the largest difference between the two runs.

## The source and the GT

**Two tables**
- **t8, specimens** (3,159 rows): Biomass, EL, HW, PW … measured per individual.
- **t7, species means** (287 rows): "Biomass morph", "EL morph", "HW morph" …

**The GT has two sets of trait names, one per table:**
- **Specimens:** "Biomass", "Head width", "Elytra length", "Pronotum width" … (second word lower case).
- **Species means:** "Body Mass", "Head Width", "Elytra Length", "Pronotum Width" … (second word capitalised).

The scorer's matching key lower-cases names, so "Head width" and "Head Width" are one key there. Its renaming step, however, treats them as two different GT names and gives each to one run name only.

## What each run wrote, and how the scorer paired it

| | gemma (`gemma/`) | Bonsai (`bonsai/`) |
|---|---|---|
| Columns, values | Same columns read, same values written (`rows_written.csv`: raw cell = value) | the same |
| t8 names | Printed codes: "Biomass", "HW", "EL", "PW" … | Written out from the legend: **"Dry weight (grams) of whole individual after 72h in a 60ºC oven"**, **"Head width (mm)"**, "Elytra length (mm)" … |
| t7 names | "Biomass morph", "HW morph" … | the same |
| Scorer renames (`scorer.md`) | All by **values**. "HW" → "Head width", "HW morph" → "Head Width", "Biomass morph" → "Body Mass"; "Biomass" matches by name | By **name**, before values are tried. "Head width (mm)" → **"Head Width"** (the species-means name), "Biomass morph" → **"Biomass"** (the specimen name). Each GT name is used once. |
| Result | Biomass 3,159 / 3,169, Body Mass 287 / 287, Head Width 287 / 287 matched | **Biomass 157 / 3,169**: the long specimen name has no GT name left to pair with. **Body Mass 0 / 287**: its partner took "Biomass". **Head Width 0 / 287, and the same for the other eight means**: "HW morph" is left with no name. The specimen rows still match, since "Head Width" and "Head width" are one key. |

## Verdict

- **5, trait identity / remapping**, set off by the reader's naming. The columns and values are the same in both runs.
- The scorer's name pass is one-to-one and runs before the value pass. With two GT names that differ only by case, a written-out run name takes the wrong one, and the run column that needed it is left unpaired.
- **Relocation Size** (287) is missed in both runs: "reloc.size behav" = "endo.sma" is a code left undecoded under an unexpanded name (**3**, plus **5**).
- The run-level note in `E2E_PROPERTY_CHECK_2026-12-11.txt` blamed part of this on the statistic "mode". The statistic is not in the scorer's key and causes no misses; the names do.
