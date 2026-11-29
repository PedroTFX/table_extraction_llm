"""Writes the decoding benchmark's gold (Claude's labels by eye, 2026-11-29) for the 78 GT-coded key columns.
Statuses per code:
  defined        a minimal quote pairs this code with its meaning (pairing: separator, bracket, enumeration, row,
                 header, parallel, sentence, rank)
  abbreviation   the paper names the category without the code; the code abbreviates it (quote names it)
  compound       a code made of defined codes (Teder 'LP' = L + P); the paper does not spell it out
  convention     no printed key, but the column's own header makes it two-valued has-it / hasn't (v18) or one-hot
  readable       the value is readable as printed (a count, a month number, a word): not a code
  not defined    the paper never says what this code means (checked by eye over the whole paper)
  set aside      in-row key (Chichorro2022), set aside by the user
Plain Python, data only."""
import json
import re

ROOT = r"C:\Users\Pedro Trindade\Documents\github\table_extraction_llm"
SEL = ROOT + r"\tree_extraction\output\legend_coverage\selector_misses_2026-11-26.json"
OUT = ROOT + r"\tree_extraction\output\decoding_bench\gold_2026-11-29.json"


def d(meaning, *quotes, pairing="separator"):
    return {"status": "defined", "meaning": meaning, "quotes": list(quotes), "pairing": pairing}


def ab(meaning, *quotes):
    return {"status": "abbreviation", "meaning": meaning, "quotes": list(quotes), "pairing": "abbreviation"}


def comp(meaning, parts):
    return {"status": "compound", "meaning": meaning, "parts": parts, "quotes": []}


def conv(meaning, *quotes):
    return {"status": "convention", "meaning": meaning, "quotes": list(quotes)}


READ = {"status": "readable", "meaning": None, "quotes": []}
ND = {"status": "not defined", "meaning": None, "quotes": []}


def aside(meaning, *quotes):
    return {"status": "set aside", "meaning": meaning, "quotes": list(quotes), "pairing": "in-row"}


# (paper, column): (column note, {code: label}); a key code not listed takes the column's 'all' label
G = {
    ("AmbspergTraun1991", "t0c4"): ("table note under the table; the header carries the mark † that opens the note", {
        "W": d("wood", "W, wood"), "S": d("soil", "S, soil"), "W/S": d("wood/soil interface", "W/S, wood/soil interface"),
        "P": d("polyphagous", "P, polyphagous")}),
    ("AmbspergTraun1991", "t0c5"): ("table note; the header carries the mark ‡; 'H, M(O)' is a list of two codes", {
        "W": d("wood", "W, wood"), "M": d("mound", "M, mound"), "H": d("hypogeal", "H, hypogeal"),
        "M(O)": d("found in mounds of other termites", "M(O), found in mounds of other termites"),
        "A": d("arboreal", "A, arboreal")}),
    ("Arnan2012", "t5c2"): ("several numeric legends in one paragraph and in a numbered list", {
        "1": d("monomorphism", "1, monomorphism"), "2": d("low polymorphism", "2, low polymorphism"),
        "3": d("high polymorphism", "3, high polymorphism")}),
    ("Arnan2012", "t5c3"): ("", {
        "1": d("hundreds", "Colony population: 1, hundreds", "1, hundreds of workers"),
        "2": d("thousands", "2, thousands;", "2, thousands of workers"),
        "3": d("tens of thousands", "3, tens of thousands")}),
    ("Arnan2012", "t5c4"): ("", {
        "1": d("larvae in the nests from March to September", "1, larvae in the nests from March to September"),
        "2": d("larvae in the nests during the whole year", "2, larvae in the nests during the whole year")}),
    ("Arnan2012", "t6c1"): ("", {"1": d("none", "1, none"), "2": d("food and/or territory", "2, food and/or territory")}),
    ("Arnan2012", "t6c3"): ("", {
        "D": d("diurnal", "D, diurnal"),
        "DC": d("diurnal in spring and continuous or with a midday drop in summer",
                "DC, diurnal in spring and continuous or with a midday drop in summer"),
        "CN": d("continuous in spring and nocturnal in summer", "CN, continuous in spring and nocturnal in summer"),
        "N": d("nocturnal", "N, nocturnal")}),
    ("Cao2024", "t7c1"): ("morphological types M1-M16 taken from an external reference ('M1-M16 Antczak-Orlewska et "
                          "al. (2021)'); the paper does not define them", {"all": ND}),
    ("Cao2024", "t7c2"): ("definitions table: one row per code, the trait name only on the first row (rowspan)", {
        "CG": d("collector-gatherers", "Collector-gatherers | CG", "Collector-gatherers (CG)", pairing="row"),
        "CF": d("collector-filterers", "Collector-filterers | CF", "Collector-filterers CF", pairing="row"),
        "Shr": d("shredders", "Shredders | Shr", "shredders (Shr)", "Shredders Shr", pairing="row"),
        "Prd": d("predators", "Predators | Prd", "Predators Prd", pairing="row"),
        "Scr": d("scrapers", "Scrapers | Scr", "Scrapers Scr", pairing="row")}),   # 'X CODE': the table's text layer
                                                                                   # printed as prose (added after
                                                                                   # step 1, 2026-11-29)
    ("Cappellari2022", "t3c4"): ("code and meaning separated by a space only", {
        "C": d("central-place forager", "C central-place forager"),
        "NC": d("non-central-place forager", "NC non-central-place forager")}),
    ("Chichorro2022", "t9c41"): ("in-row key of a long table (set aside by the user)", {
        "1.0": aside("monophagous", "1: monophagous"), "2.0": aside("oligophagous", "2:oligophagous"),
        "3.0": aside("polyphagous", "3: polyphagous")}),
    ("Chichorro2022", "t9c59"): ("in-row key of a long table (set aside by the user)", {
        "1.0": aside("troglobiont", "1 = troglobiont"), "2.0": aside("terricolous", "2 = terricolous"),
        "3.0": aside("graminicolous/forbicolous", "3 = graminicolous/forbicolous"),
        "4.0": aside("arbusticolous", "4 = arbusticolous"), "5.0": aside("arboricolous", "5 = arboricolous")}),
    ("Derhe2016", "t1c8"): ("list cells ('YR; MR; OR; RF') decode part by part; the GT misspells 'restoration'", {
        "P": d("pasture", "P = pasture"), "YR": d("young restoration", "YR = young restoration"),
        "MR": d("mid-age restoration", "MR = mid-age restoration"), "OR": d("old restoration", "OR = old restoration"),
        "RF": d("rainforest", "RF = rainforest")}),
    ("Espinosa2023", "t7c4"): ("lowercase codes", {
        "og": d("opercular gill", "opercular gill (og)", pairing="bracket"),
        "nog": d("non-opercular gill", "nog: non-opercular gill", "non-opercular gill (nog)")}),
    ("Fiedler2021", "t7c15"): ("not a code column: the number of associated ant genera (a count); the GT traits "
                               "'Associated ants' and 'Number of associated ant genera' were keyed to it by chance",
                               {"all": READ}),
    ("Fiedler2021", "t7c2"): ("a region column ('Palaearctic', 0/1); the note says region occurrence is a binary "
                              "variable; the GT trait 'Obligate myrmecophile' belongs to another column", {
        "1": conv("occurs in the Palaearctic (yes)",
                  "its occurrence in gross biogeographical regions is also noted as a binary variable"),
        "0": conv("does not occur in the Palaearctic (no)",
                  "its occurrence in gross biogeographical regions is also noted as a binary variable")}),
    ("Forrest2015", "t4c10"): ("the trait table names the categories without codes", {
        "poly": ab("polylectic", "Polylectic (pollen generalist)", "Lecty (oligolectic or polylectic)"),
        "oligo": ab("oligolectic", "Oligolectic (pollen specialist)", "Lecty (oligolectic or polylectic)")}),
    ("Gathof2022", "t6c4"): ("a parallel list in the trait table", {
        "0": d("no", "0/1 (no/yes)", pairing="parallel"), "1": d("yes", "0/1 (no/yes)", pairing="parallel")}),
    ("Graf2021", "t8c1"): ("the GT misspells 'eusocial'", {
        "SO": d("solitary", "(SO) solitary", pairing="bracket"),
        "P_E": d("primitively eussocial", "(P_E) primitively eussocial", pairing="bracket"),
        "A_E": d("highly eusocial", "(A_E) highly eusocial", pairing="bracket"),
        "CL": d("cleptoparasitic", "(CL) cleptoparasitic", pairing="bracket")}),
    ("Graf2021", "t8c2"): ("the legend names the variable 'Nidification' (synonym of the header)", {
        "G": d("ground", "(G) ground", pairing="bracket"), "A": d("above ground", "(A) above ground", pairing="bracket")}),
    ("Graf2021", "t8c3"): ("", {
        "GE": d("generalist", "(GE) generalist", pairing="bracket"), "S": d("specialist", "(S) specialist", pairing="bracket"),
        "NA": d("not specified", "(NA) not specified", pairing="bracket")}),
    ("Guariento2020", "t4c17"): ("one 0/1 legend per variable, all in the same section", {
        "0": d("adults feed on flower nectar", "0 – adults feed on flower nectar"),
        "1": d("adult moths known to regularly visit rotting fruits and related non-floral nutrient sources",
               "1 – adult moths known to regularly visit rotting fruits")}),
    ("Guariento2020", "t4c7"): ("", {
        "0": d("no hibernation in larval stage recorded", "0 – no hibernation in larval stage recorded"),
        "1": d("hibernation in larval stage recorded", "1 – hibernation in larval stage recorded")}),
    ("Guariento2020", "t4c8"): ("", {
        "0": d("no hibernation in pupal stage recorded", "0 – no hibernation in pupal stage recorded"),
        "1": d("hibernation in pupal stage recorded", "1 – hibernation in pupal stage recorded")}),
    ("Heiva2013", "t0c1"): ("", {
        "CCS/SH": d("cold-climate specialists and/or shade habitats", "cold-climate specialists and/or shade habitats (CCS/SH)",
                    "CCS/SH cold-climate specialists and/or shade habitats", pairing="bracket"),
        "C": d("cryptic", "cryptic (C)", "C cryptic", pairing="bracket"),
        "GO": d("generalists and/or opportunistic", "generalists and/or opportunistic (GO)",
                "GO generalists and/or opportunistic", pairing="bracket"),
        "HCS/OH": d("hot climate specialists and/or open habitats", "hot climate specialists and/or open habitats (HCS/OH)",
                    "HCS/OH hot climate specialists and/or open habitats", pairing="bracket")}),
    ("Keller1998", "t1c4"): ("a list cell printed as one code is defined as a whole", {
        "M": d("primarily monogynous", "M: species that are primarily monogynous"),
        "P": d("primarily polygynous", "P: species that are primarily polygynous"),
        "M, P": d("commonly both monogyne and polygyne colonies",
                  "Species that commonly have both monogyne and polygyne colonies are referred as M, P", pairing="sentence")}),
    ("Keller1998", "t1c6"): ("'I, D^b' is 'I, D' with a reference mark", {
        "I": d("found new colonies primarily through independent colony founding",
               "I: species that found new colonies primarily through independent colony founding"),
        "D": d("generally use a dependent colony founding", "D : species that generally use a dependent colony founding"),
        "I, D": d("found new colonies independently and dependently",
                  "species that found new colonies independently and dependently are referred as I, D", pairing="sentence"),
        "I, D^b": d("found new colonies independently and dependently",
                    "species that found new colonies independently and dependently are referred as I, D", pairing="sentence")}),
    ("Korosi2022", "t5c2"): ("", {
        "M": d("monophagous", "M: monophagous"), "NO": d("narrowly oligophagous", "NO: narrowly oligophagous"),
        "O": d("oligophagous", "O: oligophagous"), "P": d("polyphagous", "P: polyphagous")}),
    ("Kratschmer2019", "t13c2"): ("a codebook row whose cells each hold one definition", {
        "G": d("ground-nesting", "G= Ground-nesting"), "A": d("above-ground nesting", "A= Above-ground nesting"),
        "P": d("parasitic", "P= Parasitic")}),
    ("Lizee2016", "t6c4"): ("functional groups; the GT trait 'Voltinism' was keyed to this column through the groups' "
                            "definitions (key artefact): the meaning scored is the group's name", {
        "TG": d("typical generalists", "typical generalists (TG)", pairing="bracket"),
        "SeG": d("selective generalists", "selective generalists (SeG)", pairing="bracket"),
        "RS": d("rebound specialists", "rebound specialists (RS)", pairing="bracket"),
        "TS": d("typical specialists", "typical specialists (TS)", pairing="bracket")}),
    ("Lizee2016", "t7c5"): ("", {
        "TG": d("typical generalists", "typical generalists (TG)", pairing="bracket"),
        "SeG": d("selective generalists", "selective generalists (SeG)", pairing="bracket"),
        "RS": d("rebound specialists", "rebound specialists (RS)", pairing="bracket"),
        "TS": d("typical specialists", "typical specialists (TS)", pairing="bracket")}),
    ("McCune2023", "t0c5"): ("", {
        "I": d("insectivores", "insectivores (I)", pairing="bracket"),
        "TS": d("terrestrial saprophagous", "terrestrial saprophagous (TS)", pairing="bracket"),
        "AS": d("aquatic saprophagous", "aquatic saprophagous (AS)", pairing="bracket"),
        "P": d("phytophagous", "phytophagous (P)", pairing="bracket")}),
    ("Noriega2023", "t7c11"): ("codes abbreviate the guild and the size class the methods name", {
        "all": ab(None, "large, medium, and small paracoprids, telecoprids, endocoprids, and kleptocoprids")}),
    ("Normandin2017", "t8c4"): ("the categories are named without codes", {
        "P": ab("polylectic", "pollen specialization (oligolectic, polylectic)"),
        "O": ab("oligolectic", "pollen specialization (oligolectic, polylectic)")}),
    ("Scalercio2020", "t1c8"): ("month numbers in a month column", {"all": READ}),
    ("Schirmel2012", "t1c8"): ("a word in a feeding column", {"all": READ}),
    ("Taillefer2018", "t13c8"): ("page-split table: the header is on the first part only (upstream)", {
        "U": d("univoltine", "U: univoltine"), "M": d("bivoltine/multivoltine", "M: bivoltine/ multivoltine")}),
    ("Taillefer2018", "t15c10"): ("page-split table (upstream)", {
        "F": d("facultative", "F: facultative"), "O": d("obligate", "O: obligate"), "A": d("amphibious", "A: amphibious")}),
    ("Taillefer2018", "t15c3"): ("page-split table (upstream); 'Spe/Gen: Specialist/ Generalist' names both, the "
                                 "text after 'G' is cut by the PDF reader", {
        "S": d("specialist (feeds on one genus/type of plant, animal or substrate)",
               "S: feed on one genus/type of plant, animal or substrate"),
        "G": ab("generalist", "Spe/Gen: Specialist/ Generalist")}),
    ("Taillefer2018", "t17c1"): ("page-split table (upstream)", {
        "SA": d("saprophage", "SA: saprophage", "saprophages (SA)"), "PA": d("parasite/parasitoid", "PA: parasite/parasitoid",
                                                                           "parasites (PA)"),
        "PH": d("phytophage", "PH : phytophage", "phytophages (PH)")}),
    ("Taillefer2018", "t8c4"): ("page-split table (upstream)", {
        "L": d("lentic", "L: lentic"), "T": d("terrestrial", "T: terrestrial"), "M": d("moist", "M: moist")}),
    ("Taillefer2018", "t8c9"): ("page-split table (upstream)", {
        "A": d("adults", "A: adults"), "L": d("larvae", "L: larvae"), "P": d("pupae", "P: pupae")}),
    ("Teder2020", "t6c6"): ("one paragraph defines four variables whose codes share letters (M, P, L)", {
        "E": d("egg", "E = egg"), "P": d("pupa", "P = pupa"), "L": d("larva", "L = larva"), "A": d("adult", "A = adult"),
        "AP": d("adult within pupal case", "AP = adult within pupal case"),
        "LP": comp("larva / pupa", ["L", "P"]), "EL": comp("egg / larva", ["E", "L"])}),
    ("Teder2020", "t6c7"): ("", {
        "F": d("forbs", "F = forbs"), "G": d("grasses", "G = grasses"), "W": d("woody plants", "W = woody plants"),
        "WH": d("woody + herbaceous plants", "WH = woody + herbaceous plants"), "L": d("lichens", "L = lichens")}),
    ("Teder2020", "t6c8"): ("", {
        "M": d("monophagous", "M = monophagous"), "O": d("oligophagous", "O = oligophagous"),
        "P": d("polyphagous", "P = polyphagous")}),
    ("Teder2020", "t6c9"): ("", {"U": d("univoltine", "U = univoltine"), "M": d("multivoltine", "M = multivoltine")}),
    ("Tonelli2021", "t7c11"): ("the legend is printed in the column's own header cell and in the methods", {
        "1": d("underdeveloped", "1: underdeveloped", "1) underdeveloped", pairing="header"),
        "2": d("developed", "2: developed", "2) developed", pairing="header")}),
    ("Tonelli2021", "t7c13"): ("a numbered list in the supplement; items 10 and 11 after a page break (boundary queue)", {
        "2": d("Telecoprid 2", "2. Telecoprid 2", pairing="enumeration"),
        "5": d("Paracoprid 1", "5. Paracoprid 1", pairing="enumeration"),
        "7": d("Paracoprid 3", "7. Paracoprid 3", pairing="enumeration"),
        "8": d("Paracoprid 4", "8. Paracoprid 4", pairing="enumeration"),
        "10": d("Cleptocoprid", "10. Cleptocoprid", pairing="enumeration"),
        "11": d("No-nest building", "11. No-nest building", pairing="enumeration")}),
    ("Tonelli2021", "t7c14"): ("a numbered list; '0. No-nester' is its own paragraph (boundary queue)", {
        "0": d("no-nester", "0. No-nester", pairing="enumeration"),
        "1": d("nest composed of a single brood mass located within the excrement",
               "1. Nest composed of a single brood mass located within the excrement", pairing="enumeration"),
        "3": d("nest composed of a single brood mass located underground in a simple nest",
               "3. Nest composed of a single brood mass located underground in a simple nest",
               "Nest type 3 (Nest composed of a single brood mass located underground in a simple nest)",
               pairing="enumeration"),
        "5": d("nest composed of several isolated brood masses located underground in a compound nest",
               "5. Nest composed of several isolated brood masses located underground in a compound nest",
               pairing="enumeration"),
        "7": d("nest composed of a single brood ball located underground in a simple nest",
               "7. Nest composed of a single brood ball located underground in a simple nest",
               "Nest type 7 (Nest composed of a single brood ball located underground in a simple nest)",
               pairing="enumeration"),
        "9": d("nest composed of several brood balls per chamber located underground in a simple nest",
               "9. Nest composed of several brood balls per chamber located underground in a simple nest",
               pairing="enumeration")}),
    ("Tonelli2021", "t7c15"): ("the legend is printed in the column's own header cell and in the methods", {
        "0": d("within excrement", "0=within excrement", "0) within excrement", "Nest depth 0 (within excrement)", pairing="header"),
        "1": d("dung soil interphase", "1=dung soil interphase", "1) dungsoil interphase", pairing="header"),
        "2": d("little depth", "2=little depth", "2) little depth", pairing="header"),
        "3": d("great depth", "3=great depth", "3) great depth", pairing="header")}),
    ("Tonelli2021", "t7c17"): ("the legend is printed in the column's own header cell and in the methods", {
        "1": d("diurnal", "1: diurnal", "1) diurnal", pairing="header"),
        "2": d("crepuscular/nocturnal", "2: crepuscolar/nocturnal", "2) crepuscular/nocturnal", pairing="header")}),
    ("Tonelli2021", "t7c18"): ("a numbered list; its name only in a separate heading (boundary queue)", {
        "1": d("autumn, winter and spring", "1. Autumn, winter and spring", "Phenology 1 (Autumn, winter and spring)",
               pairing="enumeration"),
        "2": d("winter and spring", "2. Winter and spring", pairing="enumeration"),
        "3": d("spring", "3. Spring;", pairing="enumeration"),
        "5": d("spring and summer", "5. Spring and summer", pairing="enumeration"),
        "7": d("spring, summer and autumn", "7. Spring, summer and autumn", pairing="enumeration"),
        "8": d("summer and autumn", "8. Summer and autumn", "Phenology 8 (Summer and autumn)", pairing="enumeration"),
        "11": d("autumn", "11. Autumn;", pairing="enumeration"),
        "14": d("all year", "14. All year", "Phenology 14 (All year)", pairing="enumeration")}),
    ("Uemori2021", "t10c6"): ("the GT's 'hyper predator' is the paper's 'secondary predators'", {
        "1.0": d("herbivores", "(1) herbivores", pairing="bracket"),
        "2.0": d("primary predators", "(2) primary predators", pairing="bracket"),
        "3.0": d("secondary predators", "(3) secondary predators", pairing="bracket")}),
    ("Uemori2022", "t3c1"): ("definitions table rows whose numbers are glued to the words", {
        "1": d("herbivorous", "Trophic level | 1. herbivorous", "pollinator bees (rank 1)", pairing="enumeration"),
        "2": d("primary predators", "2. primary predators", pairing="enumeration"),
        "3": d("hyper predators", "3. hyper predators", pairing="enumeration")}),
    ("Uemori2022", "t3c5"): ("printed: the GT-wording check missed it ('below-ground' against the GT's 'below ground')", {
        "1": d("below-ground", "Nesting position | 1. below-ground", "below-ground nesting (including parasitoids of soil insects; rank 1)",
               pairing="enumeration"),
        "2": d("above-ground", "2. above-ground", "above-ground nesting (e.g. stems and wood; rank 2)", pairing="enumeration")}),
    ("Uemori2022", "t3c6"): ("", {
        "1": d("herbivorous cycle", "Soil dependence of food resource | 1. herbivorous cycle", pairing="enumeration"),
        "2": d("detritivorous cycle", "2. detritivorous cycle", pairing="enumeration")}),
    ("Vidal2023", "t11c7"): ("the text names 'strictly diurnal'; 'non-strictly diurnal' is never printed", {
        "SD": ab("strictly diurnal", "diurnality (strictly diurnal)"), "NSD": ND}),
    ("Vidal2023", "t11c8"): ("the categories are in a supplement table the paper does not print; numbers never mapped",
                             {"all": ND}),
    ("Vidal2023", "t11c9"): ("a two-valued property column (header 'seeds')", {
        "1.0": conv("seeds in diet: yes"), "0.0": conv("seeds in diet: no")}),
    ("Vidal2023", "t11c10"): ("a two-valued property column (header 'insects')", {
        "1.0": conv("insects in diet: yes"), "0.0": conv("insects in diet: no")}),
    ("Vidal2023", "t11c11"): ("a two-valued property column (header 'liquids')", {
        "1.0": conv("sugary liquids in diet: yes"), "0.0": conv("sugary liquids in diet: no")}),
    ("Vidal2023", "t11c14"): ("numbers never mapped to the polymorphism degrees", {"all": ND}),
    ("Vidal2023", "t12c4"): ("the text lists nesting sites but never maps the numbers", {"all": ND}),
    ("Vidal2023", "t12c5"): ("'four categories' never listed with their numbers", {"all": ND}),
    ("Vidal2023", "t12c6"): ("numbers never mapped to short/long", {"all": ND}),
    ("Viza2023", "t5c4"): ("a predictor column of a model table; the GT trait 'Flight Season' was keyed to it by chance "
                           "(key artefact); 'x' is also BRT's selection mark", {
        "x2 + x": d("quadratic regression", "x2 + x =: quadratic regression"),
        "x": d("linear regression", "x =: linear regression")}),
    ("Viza2023", "t7c34"): ("a one-hot category column: an abbreviated header under its trait group; 1.0 = has it",
                            {"all": conv("has the column's category (1.0) / has not (0.0)")}),
    ("Viza2023", "t7c7"): ("a one-hot category column: an abbreviated header under its trait group; 1.0 = has it",
                           {"all": conv("has the column's category (1.0) / has not (0.0)")}),
    ("Wallon2024", "t24c14"): ("the header is printed glued ('Dispersaldisp', upstream)", {
        "Hdisp": d("high dispersal ability", "High dispersal ability (Hdisp)", pairing="bracket"),
        "Ldisp": d("low dispersal ability", "Low dispersal ability (Ldisp)", pairing="bracket")}),
    ("Wallon2024", "t28c10"): ("", {
        "CC": d("chewing and cutting", "Chewing and cutting (CC)", pairing="bracket"),
        "PS": d("piercing and sucking", "Piercing and sucking (PS)", pairing="bracket")}),
    ("Wallon2024", "t28c11"): ("a one-hot column (ActDay) of a continuation table that prints no header (upstream)",
                               {"all": conv("active during the day: yes (1) / no (0)")}),
    ("Wallon2024", "t28c5"): ("a one-hot column (FoodPl) of a continuation table that prints no header (upstream)",
                              {"all": conv("feeds on plants: yes (1) / no (0)")}),
    ("Wallon2024", "t35c14"): ("printed in the caption; the GT-wording check missed it (GT 'Yes'/'No')", {
        "1": d("presence", "Presence ( 1 ) or absence (0) of Iridescence", pairing="bracket"),
        "0": d("absence", "Presence ( 1 ) or absence (0) of Iridescence", pairing="bracket")}),
    ("Wallon2024", "t35c15"): ("a word printed glued ('ReddishBrown')", {"all": READ}),
    ("Wang2021", "t1c4"): ("the caption gives only the values, never the variable's name", {
        "C": d("carnivorous", "carnivorous (C)", pairing="bracket"), "O": d("omnivorous", "omnivorous (O)", pairing="bracket")}),
    ("Wang2021", "t1c5"): ("the caption gives only the values, never the variable's name", {
        "M": d("macropterous", "macropterous (M)", pairing="bracket"),
        "B": d("brachypterous", "brachypterous (B)", pairing="bracket")}),
    ("Wijas2021", "t12c2"): ("not a code: 'NA' is a missing value; the GT term was keyed to it by chance", {"all": READ}),
}
LIST_SPLIT = re.compile(r"\s*[;,]\s*")       # list cells: Derhe 'YR; MR', Ambsperg 'H, M(O)'


def main():
    A = json.load(open(SEL, encoding="utf-8"))["A"]["safe"]
    by = {}
    for r in A:
        by.setdefault((r["paper"], r["column"]), []).append(r)
    out, missing = [], []
    for key, rs in sorted(by.items()):
        note, labels = G[key]
        codes = {}
        for r in rs:
            for code, term in r["pairs"].items():
                parts = [code] if code in labels or "all" in labels else LIST_SPLIT.split(code)
                for part in parts:
                    lab = labels.get(part) or labels.get("all")
                    if lab is None:
                        missing.append((key, part))
                        continue
                    e = codes.setdefault(part, dict(lab, gt=[]))
                    if term not in e["gt"]:
                        e["gt"].append(term)
        for part, lab in labels.items():                     # codes labelled though the key lists them only in lists
            if part != "all" and part not in codes:
                codes[part] = dict(lab, gt=[])
        out.append({"paper": key[0], "column": key[1], "traits_gt": sorted({r["trait"] for r in rs}),
                    "species": max(r["species"] for r in rs), "note": note, "codes": codes})
    assert not missing, missing
    import os
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"version": "2026-11-29, Claude's labels by eye (the user to check)", "columns": out},
              open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    st = {}
    for c in out:
        for e in c["codes"].values():
            st[e["status"]] = st.get(e["status"], 0) + 1
    print(len(out), "columns;", sum(len(c["codes"]) for c in out), "codes;", st)


if __name__ == "__main__":
    main()
