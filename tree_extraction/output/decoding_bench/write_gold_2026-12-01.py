"""The decoding benchmark gold, revision 2026-12-01: the legend -> column relation (the review of 2026-12-01).

The earlier gold records relationship 1, code -> meaning, with minimal quotes. This revision adds relationship 2 for
every column with printed meanings (64 columns; Chichorro's two in-row-key columns stay set aside): why that legend
belongs to that column. Codes, meanings and quotes are otherwise unchanged; Uemori2022 t3c6's two codes take the
status 'conflicting' (the paper prints two keys; the table's key stays in 'meaning', the text's in 'meaning_text'),
which the scoring reports apart from the criteria.

col["identity"] = {
  "kind":   how the paper ties the legend to the variable:
            "named with the legend"   the variable's name is printed in the legend's own unit (its label, the trait
                                      table row's first cell, the caption or header cell that holds the legend)
            "named in another unit"   the name is printed, but in a unit the extraction split off (a heading above a
                                      list; the first row of a trait block whose other rows carry no name)
            "meanings name it"        the meanings themselves are the variable ('opercular gill (og)')
            "mark"                    a footnote mark ties the header to the note ('Feeding group†' / '†P, …')
            "not named"               nothing printed names the variable; only the values tie them
  "words":  the printed words that name it (verified printed by identity_check, as db.key compares quotes);
  "header": the column's header as extracted, and whether it names the variable: "same words", "other words"
            (synonym, spelling, abbreviation), "lost" (the extraction has no header: a data value or 'NA' stands in);
  "note":   anything else.
}
Audit notes (col["audit"]) record what the evidence audit of 2026-12-01 found that bears on the gold itself; they do
not change any meaning.

    python write_gold_2026-12-01.py     -> gold_2026-12-01.json (from gold_2026-11-30.json)
"""
import copy
import json
from pathlib import Path

HERE = Path(__file__).parent
W, A, M, S, N = "named with the legend", "named in another unit", "meanings name it", "mark", "not named"
I = {  # (paper, column): (kind, words, header verdict, note)
    ("AmbspergTraun1991", "t0c4"): (S, "†P, polyphagous", "same words", "the header 'Feeding group†' carries the mark that opens the note"),
    ("AmbspergTraun1991", "t0c5"): (S, "‡A, arboreal", "same words", "the header 'Nesting group‡' carries the mark"),
    ("Arnan2012", "t5c2"): (W, "Polymorphism: 1, monomorphism", "same words", ""),
    ("Arnan2012", "t5c3"): (W, "Colony population: 1, hundreds", "same words", ""),
    ("Arnan2012", "t5c4"): (W, "Brood cycle: 1, larvae", "same words", ""),
    ("Arnan2012", "t6c1"): (W, "Defence of resources: 1, none", "other words", "spelling: header 'Defense'"),
    ("Arnan2012", "t6c3"): (W, "Daily activity rhythms: D, diurnal", "other words", "header 'Daily rhythm'"),
    ("Cao2024", "t7c2"): (A, "Functional feeding guild | Collector-gatherers | CG", "same words",
                          "only the block's first row names the variable; 'Shredders | Shr' etc. are rows of their own"),
    ("Cappellari2022", "t3c4"): (W, "type of foraging range (C central-place forager", "other words", "header 'Foraging'"),
    ("Derhe2016", "t1c8"): (W, "(‘habitat preference’): P= pasture", "same words", ""),
    ("Espinosa2023", "t7c4"): (M, "opercular gill (og)", "same words", "header 'Presence of opercular gill'"),
    ("Forrest2015", "t4c10"): (W, "Lecty (oligolectic or polylectic)", "same words", ""),
    ("Gathof2022", "t6c4"): (W, "migratory status | 0/1 (no/yes)", "same words", ""),
    ("Graf2021", "t8c1"): (W, "Behavior: (SO) solitary", "same words", ""),
    ("Graf2021", "t8c2"): (W, "Nidification: (G) ground", "other words", "header 'Nesting site'"),
    ("Graf2021", "t8c3"): (W, "Trophic specialization: (S) specialist", "other words", "header 'Feeding habit'"),
    ("Guariento2020", "t4c17"): (W, "Imago_on_non-nectar_food-sources: 0 – adults feed on flower nectar", "same words",
                                 "seven other '0 – …; 1 – …' legends of the same shape are printed beside it"),
    ("Guariento2020", "t4c7"): (W, "Hibernation_Larva: 0 – no hibernation", "same words", ""),
    ("Guariento2020", "t4c8"): (W, "Hibernation_Pupa: 0 – no hibernation", "same words", ""),
    ("Heiva2013", "t0c1"): (W, "functional groups (FG)", "other words", "the header is the abbreviation 'FG', defined in the caption"),
    ("Keller1998", "t1c4"): (W, "queen number and mode of colony founding in ants. M: species", "same words", "the caption names both variables, then both keys"),
    ("Keller1998", "t1c6"): (W, "queen number and mode of colony founding in ants. M: species", "same words", "the caption names both variables, then both keys"),
    ("Korosi2022", "t5c2"): (W, "Diet: larval diet (M: monophagous", "same words", ""),
    ("Kratschmer2019", "t13c2"): (W, "Nesting type | Nesting habit of respective species | G= Ground-nesting", "same words", ""),
    ("Lizee2016", "t6c4"): (W, "4 functional groups: (i) typical specialists (TS)", "same words", ""),
    ("Lizee2016", "t7c5"): (W, "4 functional groups: (i) typical specialists (TS)", "lost", "the extracted header 'Larval diet' does not name this column (it holds the functional-group codes); not checked against the page"),
    ("McCune2023", "t0c5"): (W, "Functional groups consist of insectivores (I)", "same words", ""),
    ("Noriega2023", "t7c11"): (W, "Each of these four guilds was combined with the average body size of each species", "other words",
                               "header 'reloc.size / behav': the data's abbreviations"),
    ("Normandin2017", "t8c4"): (W, "pollen specialization (oligolectic, polylectic)", "other words", "header 'Pollen specificity'"),
    ("Taillefer2018", "t13c8"): (W, "Voltinism: U: univoltine", "lost", "header extracted as 'NA'"),
    ("Taillefer2018", "t15c10"): (W, "Specializ: Specialization – O: obligate", "lost", "header extracted as 'NA'"),
    ("Taillefer2018", "t15c3"): (W, "Spe/Gen: Specialist/ Generalist", "lost", "header extracted as 'NA'; the page's header is 'Spe/Gen'"),
    ("Taillefer2018", "t17c1"): (W, "Feeding: Larval feeding habit – SA: saprophage", "lost", "header extracted as 'SA' (a data value)"),
    ("Taillefer2018", "t8c4"): (W, "Habitat pref: Habitat preference for oviposition – M: moist", "lost", "header extracted as 'Tephritidae'"),
    ("Taillefer2018", "t8c9"): (W, "Overwin stage: Overwintering stage – E: eggs", "lost", "header extracted as 'Tephritidae'"),
    ("Teder2020", "t6c6"): (W, "overwintering stage: E = egg", "same words", "one paragraph keys four variables whose codes share letters"),
    ("Teder2020", "t6c7"): (W, "host type: W = woody plants", "same words", "one paragraph keys four variables whose codes share letters"),
    ("Teder2020", "t6c8"): (W, "larval diet breadth: M = monophagous", "same words", "one paragraph keys four variables whose codes share letters"),
    ("Teder2020", "t6c9"): (W, "voltinism: U = univoltine", "same words", "one paragraph keys four variables whose codes share letters"),
    ("Tonelli2021", "t7c11"): (W, "Zigum (1: underdeveloped; 2: developed", "same words", "the header cell holds the key"),
    ("Tonelli2021", "t7c13"): (A, "5) Nesting patterns", "same words",
                               "the heading is its own unit; items 1–9 and 10–11 are two more (page break); table-5 rows "
                               "'Nesting patterns 5 (…)' name it with the meaning; the nest-type list (0–11) uses the same numbers"),
    ("Tonelli2021", "t7c14"): (A, "2) Nest type", "same words",
                               "the heading is its own unit, '0. No-nester' another, items 1–11 a third; table-5 rows "
                               "'Nest type 3 (…)' name it; the depth and distance legends (0–3) follow"),
    ("Tonelli2021", "t7c15"): (W, "Nest depth (0=within excrement", "same words", "the header cell holds the key"),
    ("Tonelli2021", "t7c17"): (W, "Daily activity (1: diurnal", "same words", "the header cell holds the key"),
    ("Tonelli2021", "t7c18"): (A, "7) Phenology", "same words", "the heading is its own unit; table-5 rows 'Phenology 1 (…)' name it"),
    ("Uemori2021", "t10c6"): (W, "Trophic levels were defined at three levels: (1) herbivores", "same words", ""),
    ("Uemori2022", "t3c1"): (W, "Trophic level | 1. herbivorous", "same words", ""),
    ("Uemori2022", "t3c5"): (W, "Nesting position | 1. below-ground", "same words", ""),
    ("Uemori2022", "t3c6"): (W, "Soil dependence of food resource | 1. herbivorous cycle", "same words",
                             "the text prints the opposite key (see audit)"),
    ("Vidal2023", "t11c7"): (A, "Diurnality | Categorical | (1) Non-strictly diurnal (NSD)", "other words",
                             "header 'diu'; S2 names the trait in the block's first row only"),
    ("Vidal2023", "t11c8"): (A, "Foraging strategy | Categorical | (1) Individual", "other words",
                             "header 'rec': nothing printed links it to 'Foraging strategy' (S2's abbreviation is "
                             "'for.str'); S2 names the trait in the block's first row only"),
    ("Vidal2023", "t11c9"): (A, "Seeds | Categorical | (0) No", "same words", "the '(1) Yes' row is printed identically for three traits"),
    ("Vidal2023", "t11c10"): (A, "Insects | Categorical | (0) No", "same words", "the '(1) Yes' row is printed identically for three traits"),
    ("Vidal2023", "t11c11"): (A, "Sugary liquids | Categorical | (0) No", "other words", "header 'liquids'"),
    ("Vidal2023", "t11c14"): (A, "Degree of worker polymorphism | Categorical | (1) Low", "other words", "header 'pol'"),
    ("Vidal2023", "t12c4"): (A, "Nesting site<sup>a</sup> | Categorical | (0) Ground", "other words",
                             "header 'nest_site'; the ants' table (S3) prints '(1) Ground' for its own nesting site"),
    ("Vidal2023", "t12c5"): (A, "Body size<sup>b</sup> | Categorical | (0) Very small", "same words", "'(2) Medium' is also an ant polymorphism row"),
    ("Vidal2023", "t12c6"): (A, "Tongue length<sup>a,e</sup> | Categorical | (1) Short", "same words", ""),
    ("Viza2023", "t5c4"): (W, "Columns of predictor variables showed variables selected and the corresponded distribution for each model. Distribution codes for GLM", "same words", ""),
    ("Wallon2024", "t24c14"): (W, "Dispersal ability | Nominal | Low dispersal ability (Ldisp)", "other words", "header 'Dispersaldisp' (two cells merged)"),
    ("Wallon2024", "t28c10"): (W, "Mode of ingestion (IngestFood) with Chewing and cutting (IngCC)", "lost",
                               "the continuation page prints no header; the gold quote's caption lists 'Chewing and cutting (CC)' among the traits without the variable's name"),
    ("Wallon2024", "t35c14"): (M, "Presence ( 1 ) or absence (0) of Iridescence", "lost", "the continuation page prints no header"),
    ("Wang2021", "t1c4"): (N, "carnivorous (C) and omnivorous (O)", "same words", "the caption lists the values without the variable's name"),
    ("Wang2021", "t1c5"): (N, "macropterous (M)", "same words", "the caption lists the values without the variable's name"),
}
AUDIT = {
    ("Uemori2022", "t3c6"): "conflicting key: the text gives 'detritivorous cycle … rank 1' and 'herbivorous cycle … rank 2'; "
                            "Table 2 prints '1. herbivorous cycle 2. detritivorous cycle'. The species data follow the "
                            "text (all 22 pollinator bees, which feed on flowers, are 2). The gold follows Table 2 and the "
                            "GT; the meanings are left as they are until the user decides.",
    ("Cao2024", "t7c1"): "M15 is described in the discussion ('a morphological type having narrow or foot-shaped "
                         "ventromental plates'); the gold keeps it not defined (the types come from an external reference).",
    ("Wallon2024", "t35c15"): "table 1 prints 'Reddish-brown refers to a main tendency orange/brown.': an answer giving it "
                              "for 'ReddishBrown' is the paper's own definition, not a hallucination.",
}

# a column whose paper prints two keys: status 'conflicting', both keys recorded, scored apart (neither key penalised)
# until the user decides which is authoritative (the review of 2026-12-01)
CONFLICT = {("Uemori2022", "t3c6"): {
    "1": ("herbivorous cycle", "detritivorous cycle",
          ["Soil dependence of food resource | 1. herbivorous cycle"],
          ["Aculeata feeding soil animals (detritivorous cycle; as in beetle larvae, flies, and non-nesting spiders; rank 1)"]),
    "2": ("detritivorous cycle", "herbivorous cycle", ["2. detritivorous cycle"],
          ["Aculeata feeding flowers and above-ground animals (herbivorous cycle; as in grasshoppers, caterpillars, and nesting spiders; rank 2)"])}}

G = json.loads((HERE / "gold_2026-11-30.json").read_text(encoding="utf-8"))
out = copy.deepcopy(G)
n = 0
for col in out["columns"]:
    key = (col["paper"], col["column"])
    if key in I:
        kind, words, header, note = I[key]
        col["identity"] = {"kind": kind, "words": words, "header": header, "note": note}
        n += 1
    if key in AUDIT:
        col["audit"] = AUDIT[key]
    for code, (m_table, m_text, q_table, q_text) in CONFLICT.get(key, {}).items():
        e = col["codes"][code]
        assert e["meaning"] == m_table
        e.update(status="conflicting", meaning=m_table, quotes=q_table, meaning_text=m_text, quotes_text=q_text)
need = {(c["paper"], c["column"]) for c in out["columns"]
        if any(e["status"] in ("defined", "abbreviation", "conflicting") for e in c["codes"].values())} - {("Chichorro2022", "t9c41"), ("Chichorro2022", "t9c59")}
assert need == set(I), (need ^ set(I))
out["revision"] = "2026-12-01: legend -> column evidence for the 64 columns with printed meanings; audit notes; Uemori2022 t3c6 conflicting"
(HERE / "gold_2026-12-01.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"{n} columns annotated -> gold_2026-12-01.json")
