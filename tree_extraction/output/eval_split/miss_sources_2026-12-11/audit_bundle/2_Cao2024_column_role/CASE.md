# Case 2 — Cao2024: a column-role failure loses the whole paper

**Totals:** gemma run TP 0, FN 421 (F1 0, which costs 0.0125 of the mean). Frozen v24 had TP 78, FN 343, spurious 80.

| Stage | Frozen v24 (`frozen/`) | Gemma run (`gemma/`) |
|---|---|---|
| Source (`source_t7.txt`) | Table 7 has columns Species, Morphological type, Functional feeding guild, Body size, Locomotion. Its rows are taxa such as "Ablabesmyia", "Brillia" and "Chironomini", with codes "M11", "Prd", "size3", "Sprawler". | the same |
| Head reader | Head row 0; the five names as printed. | the same (the frozen head reader's output, copied) |
| Column tags (`decisions.json`) | **Species → species (p 0.913)**; Locomotion → species (0.98); the other three → traits | **Species → trait (p 0.641)**; Locomotion → species (0.98); the other three → traits |
| Rows written | 158 rows from table 7, written under the taxon names | **none**: with Species read as a trait and Locomotion as the organism, no row survives |
| Scorer | 78 matched; 80 spurious (codes such as "size3" left undecoded, and "Predators" for the GT's "Predator") | 421 missed: "species not in run" |

**Verdict**
- **2, role decision:** one column tag. Nimble's answer for the Species column moved from species (0.913) to trait (0.641) between frozen v24 (2026-11-21) and this run. The run asks the new property_check question, and the remote's Ollama was reinstalled in between (`ollama-runtime-drift`). These files can't tell the two apart.
- The non-binomial names (genera, tribes, "-type" morphospecies) are not the cause: frozen matched them.
- Table 5 (`source_t5.txt`) has species across its head ("Limnophyes", "Psilometriocnemus" …). Those columns are tagged none in both runs, which costs 20 more rows.
- Frozen's own losses are of other kinds: **3, decoding** ("size3" against ">10") and **4, wording** ("Predators" against "Predator").
