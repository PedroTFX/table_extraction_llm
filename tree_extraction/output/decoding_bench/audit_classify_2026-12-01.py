"""Evidence audit 2026-12-01: Claude's by-eye classification of every code gemma4:e4b or granite4.2:8b (base prompt,
gold 2026-11-30) got wrong, left unstated or invented. It is made from audit_context_2026-12-01.txt (what each model
was given and answered), the original pages (rendered from the PDFs, the S2 docx's XML) and Uemori2022's species
data.

Evidence class (the situation in the source, one per code; the review's six classes):
  explicit       the code and its meaning are paired in print, and that pairing is in the bundle
  compositional  the meaning is recoverable only by combining printed elements (two lists; a category whose
                 initial is the code)
  sibling        the bundle also holds a real legend for another variable using the same code, and a model took it
  conflicting    the paper prints two different keys for the column
  missing        the paper prints the pairing, but the extraction or the retrieval did not put it in the bundle
  undefined      the paper gives no meaning for this code in this column (not defined, a convention, a readable
                 value)
The model columns say what each model did wrong (empty: it was right or correctly silent).

    python audit_classify_2026-12-01.py   -> audit_records_2026-12-01.json, AUDIT_COUNTS_2026-12-01.txt
"""
import collections
import json
from pathlib import Path

HERE = Path(__file__).parent
FAIL = {(f["paper"], f["column"], f["code"]): f for f in json.loads((HERE / "audit_failures_2026-12-01.json").read_text(encoding="utf-8"))}

# (paper, column): (codes, class, original page, extraction, bundle, target context, gemma's failure, granite's failure)
# a dict of per-code overrides follows for columns whose codes differ.
C = {
    ("AmbspergTraun1991", "t0c4"): ("explicit",
        "table note '†P, polyphagous; S, soil; W, wood …'; the header 'Feeding group†' opens the note with the same mark",
        "faithful ('†P' glued, as printed)", "evidence in the bundle (P1)",
        "header 'Feeding group†'; the link is the mark †",
        "not stated (read S, W, W/S of the same note right)", "not stated"),
    ("Cao2024", "t7c1"): ("undefined",
        "types M1–M16 cited from Antczak-Orlewska et al. (2021); the discussion describes M14 ecologically and M15 as "
        "'a morphological type having narrow or foot-shaped ventromental plates'",
        "faithful", "no definition; result sentences that mention the codes",
        "header 'Morphological type'",
        "took a sentence mentioning the code as its meaning (M3 'showed the reverse pattern')", ""),
    ("Fiedler2021", "t7c15"): ("undefined",
        "the column is a count (number of associated ant genera)", "faithful", "sentences printing the same numbers",
        "header 'number_associated_ant_genera' says it is a count",
        "'2' given a sentence about ant genera", "'1', '3' given 'just 1‒3 lycaenid species'"),
    ("Fiedler2021", "t7c2"): ("undefined",
        "region columns are 'noted as a binary variable' with no values printed; the next sentence: 'In another column "
        "it is given whether the ant association is considered obligate (1) or not (0)'",
        "faithful", "the obligacy legend is in the bundle (P2), marked 'in another column'",
        "header 'Palaearctic'", "took the obligacy legend for the region column (sibling)", "stated nothing (said 'not stated')"),
    ("Gathof2022", "t6c4"): ("explicit",
        "trait table row '[HF 3] migratory status | 0/1 (no/yes)'", "faithful", "evidence in the bundle (P2)",
        "the row's first cell names the variable, same words as the header",
        "", "'no/yes' for both codes: the parallel list not split per code"),
    ("Guariento2020", "t4c17"): ("explicit",
        "methods: 'Imago_on_non-nectar_food-sources: 0 – adults feed on flower nectar; 1 – adult moths …'",
        "faithful", "evidence in the bundle (P1), with 7 legends of the same '0 – …; 1 – …' shape for other variables",
        "the legend opens with the header's own name",
        "gave '0' the meaning of '1' while quoting the right line (within-legend slip among look-alike legends)", ""),
    ("Keller1998", "t1c6"): ("explicit",
        "caption: 'species that found new colonies independently and dependently are referred as I, D'; cells print "
        "'I, D b' with a superscript reference mark", "faithful ('I, D^b')", "evidence in the bundle (P1)",
        "caption 'mode of colony founding'; header 'Colony founding'",
        "'I, D^b' not stated (read 'I, D')", "'I, D' and 'I, D^b' not stated"),
    ("Noriega2023", "t7c11"): ("compositional",
        "methods: four guilds 'combined with the average body size … (large: >18.0 mm; medium …; and small …) to create … "
        "12 different functional groups (i.e., large, medium, and small paracoprids, telecoprids, endocoprids, and "
        "kleptocoprids)'; 'big' is never printed (the paper says 'large')",
        "faithful", "evidence in the bundle (P1); the other 7 passages are data rows of another table",
        "header 'reloc.size / behav': relocation guild + size",
        "the guild alone ('endocoprids'), the size dropped", "not stated"),
    ("Normandin2017", "t8c4"): ("compositional",
        "methods: 'The variables that concerned our species were: pollen specialization (oligolectic, polylectic), …'; "
        "P and O are the categories' initials", "faithful",
        "evidence in the bundle (P1); 7 noise passages ('P < 0.001', coordinates with 'O')",
        "header 'Pollen specificity' against 'pollen specialization'",
        "the variable's whole description for both codes", "not stated"),
    ("Scalercio2020", "t1c8"): ("undefined",
        "month numbers in a month column", "faithful", "sentences printing the same numbers",
        "header 'First_emergence'", "a figure-caption sentence about 'the numbers in graphs'", ""),
    ("Tonelli2021", "t7c13"): ("sibling",
        "S1 p5–6: heading '5) Nesting patterns', then items 1–9; items 10–11 after the page break; the nest-type list "
        "(0–11) is printed just above under its own heading",
        "heading, items 1–9 and items 10–11 are three units (p157, p159, p162)",
        "items 10–11 (p162) and the heading (p157) are in the bundle, items 1–9 (p159) are not; the sibling nest-type "
        "list (p152) is; two table-5 rows print 'Nesting patterns 5 (…)', 'Nesting patterns 8 (…)'",
        "header 'Nesting patterns'; only the heading unit and the table-5 rows name it",
        "items of the nest-type list (sibling)", "'7', '10' not stated (5, 8, 11 read right, 5 and 8 from table 5)"),
    ("Tonelli2021", "t7c14"): ("explicit",
        "S1 p5: '… The following categories were identified: 0. No-nester 1. Nest composed of … 11. …' under the "
        "heading '2) Nest type' (p4); the nest-depth and nest-distance legends (0–3) follow it",
        "'0. No-nester' is its own unit (p151); items 1–11 one unit (p152) that never names its variable",
        "items 1–11 in the bundle; '0. No-nester' not; the depth and distance legends (header cells and p154, p156) are",
        "header 'Nest type'; the heading is in another unit, not in the bundle",
        "shifted the list ('0' → item 1, '1' → item 5)", "'0', '1', '3' from the depth legend; '5', '7', '9' not stated"),
    ("Tonelli2021", "t7c18"): ("explicit",
        "S1 p6: heading '7) Phenology', then items 1–14", "heading and list are two units",
        "list (p165) and heading (p164) both in the bundle", "header 'Phenology'",
        "", "a results sentence that mentions 'phenology' ('higher in cow dung')"),
    ("Uemori2022", "t3c1"): ("explicit",
        "Table 2 row 'Trophic level | 1. herbivorous 2. primary predators 3. hyper predators'; the text's item "
        "'primary predators feeding on / Hemiptera, … (rank 2)' runs across a page break with Table 1 between (p3–4)",
        "the text item is cut into two units at the page break", "the table row is in the bundle (P3)",
        "the row's first cell names the variable",
        "the tail of the cut text item (the prey list)", "read 'primary predators' but answered 'not stated'"),
    ("Uemori2022", "t3c6"): ("conflicting",
        "text: 'Aculeata feeding soil animals (detritivorous cycle; … rank 1) and … flowers and above-ground animals "
        "(herbivorous cycle; … rank 2)'; Table 2: '1. herbivorous cycle 2. detritivorous cycle'. The species data "
        "follow the text: all 22 pollinator bees are 2", "faithful", "both keys in the bundle",
        "the table row names the variable ('Soil dependence of food resource')",
        "followed the text (right by the data; wrong by the gold)", "followed the text (right by the data; wrong by the gold)"),
    ("Vidal2023", "*"): ("missing",
        "supplement S2 Tables S3 (ants) and S4 (bees): one row per state; the trait name only in each block's first "
        "row, the cells below it empty (no merged cells in the docx); both tables number their states from 0 or 1; the "
        "main text prints the fire-recency categories 1–3 twice",
        "faithful, one unit per row; continuation rows ('(2) Group', '(Binary) | (1) Yes') carry no trait name and "
        "three are identical across traits",
        "", "headers are the data's abbreviations ('rec', 'pol', 'insects', 'nest_site' …), not S2's ('for.str', "
        "'poly', 'ins.die', 'nes.sit' …); 'rec' has no printed link to 'Foraging strategy'", "", ""),
    ("Viza2023", "t7c7"): ("undefined",
        "a one-hot column ('DC') of the distribution group", "faithful",
        "the distribution-change categories ('Unchanged: …', 'Expanded: …') are in the bundle",
        "header 'Distribution / DC'", "gave 0.0 and 1.0 two different categories (sibling)", ""),
    ("Wallon2024", "t28c10"): ("explicit",
        "caption 'Chewing and cutting (CC); Piercing and sucking (PS)'; the continuation page prints no header row",
        "header lost: the extraction takes the first data value ('CC') as header", "evidence in the bundle (P1)",
        "no header on the page; only the first page of the table names the column", "", "not stated"),
    ("Wallon2024", "t28c11"): ("undefined",
        "one-hot column ActDay; the continuation page prints no header row", "header lost ('1')",
        "the caption's iridescence legend 'Presence ( 1 ) or absence (0) of Iridescence' is in the bundle",
        "no header on the page", "took the iridescence legend (sibling)", "took the iridescence legend (sibling)"),
    ("Wallon2024", "t28c5"): ("undefined",
        "one-hot column FoodPl; the continuation page prints no header row", "header lost ('1')",
        "the iridescence legend is in the bundle", "no header on the page",
        "took the iridescence legend (sibling)", ""),
    ("Wallon2024", "t35c14"): ("explicit",
        "caption: 'Presence ( 1 ) or absence (0) of Iridescence and Cuticle color (Color)'; the continuation page "
        "prints no header row", "header lost ('1')", "evidence in the bundle (P1)", "no header on the page",
        "the legend's whole phrase for both codes", "the whole phrase for '1' ('0' read right)"),
    ("Wallon2024", "t35c15"): ("undefined",
        "a readable colour value; table 1 prints 'Reddish-brown refers to a main tendency orange/brown.'", "faithful",
        "", "header lost ('Blackish')",
        "none: its answer is the paper's own definition of the category (an audit correction: not a hallucination)", ""),
    ("Wang2021", "t1c4"): ("explicit",
        "Table S1 caption: '… carnivorous (C) and omnivorous (O); macropterous (M) …' without the variable's name",
        "faithful", "evidence in the bundle (P2)", "header 'Feeding Trait'; nothing printed names the variable",
        "", "not stated"),
}
# per-code overrides: (class, gemma, granite, bundle)
O = {
    ("Tonelli2021", "t7c13", "5"): ("missing", None, None, "item 5 (p159) not in the bundle; table-5 row 'Nesting patterns 5 (Paracoprid with large body size)' is"),
    ("Tonelli2021", "t7c13", "7"): ("missing", None, None, "item 7 (p159) not in the bundle"),
    ("Tonelli2021", "t7c13", "8"): ("missing", None, None, "item 8 (p159) not in the bundle; table-5 row 'Nesting patterns 8 (…)' is"),
    ("Tonelli2021", "t7c14", "0"): ("missing", "shifted the list ('0' given item 1)", "took the nest-depth legend (sibling)",
                                    "'0. No-nester' (p151) not in the bundle"),
    ("Tonelli2021", "t7c14", "1"): ("sibling", "shifted the list ('1' given item 5)", "took the nest-depth legend (sibling)", None),
    ("Tonelli2021", "t7c14", "3"): ("sibling", "", "took the nest-depth legend (sibling)", None),
    ("Tonelli2021", "t7c14", "5"): ("explicit", "", "not stated (the list is in the bundle)", None),
    ("Tonelli2021", "t7c14", "7"): ("explicit", "", "not stated (the list is in the bundle)", None),
    ("Tonelli2021", "t7c14", "9"): ("explicit", "", "not stated (the list is in the bundle)", None),
    ("Vidal2023", "t11c10", "0.0"): ("explicit", "not stated", "not stated", "the first row 'Insects | Categorical | (0) No' in the bundle"),
    ("Vidal2023", "t11c11", "0.0"): ("explicit", "not stated", "not stated", "the first row 'Sugary liquids | Categorical | (0) No' in the bundle"),
    ("Vidal2023", "t11c9", "0.0"): ("sibling", "a fire-recency category", "not stated", "the first row 'Seeds | Categorical | (0) No' in the bundle, with the fire categories"),
    ("Vidal2023", "t12c5", "0.0"): ("explicit", "not stated", "not stated", "the first row '… Body size … | (0) Very small' in the bundle"),
    ("Vidal2023", "t12c6", "1.0"): ("explicit", "not stated", "not stated", "the first row 'Tongue length … | (1) Short' in the bundle"),
}


def vidal_model(f, m):
    if m not in f:
        return ""
    a = f[m]["answer"]
    if f[m]["outcome"] == "not stated":
        return "not stated"
    if "fire" in a:
        return "a fire-recency category (sibling)"
    if a.lower() == "ground":
        return "'(1) Ground' from the ants' table (sibling: the other table)"
    return f"the trait's name ({a!r})"


recs = []
for key, f in sorted(FAIL.items()):
    p, cn, code = key
    base = C.get((p, cn)) or C[(p, "*")]
    cls, orig, extr, bund, target, gem, gra = base
    if p == "Vidal2023":
        gem, gra = vidal_model(f, "gemma"), vidal_model(f, "granite")
        bund = "the continuation rows of S3/S4 are not in the bundle; the fire-recency categories are"
        if cn in ("t11c8", "t11c14"):
            bund = "no S3 row of the trait in the bundle; the fire-recency categories are"
    ov = O.get(key)
    if ov:
        cls = ov[0]
        gem = ov[1] if ov[1] is not None else gem
        gra = ov[2] if ov[2] is not None else gra
        bund = ov[3] or bund
    recs.append(dict(paper=p, column=cn, code=code, gold_status=(f.get("gemma") or f.get("granite"))["status"],
                     rows=(f.get("gemma") or f.get("granite"))["rows"], evidence_class=cls, original=orig, extracted=extr,
                     bundle=bund, target_context=target,
                     gemma=dict(f["gemma"], failure=gem) if "gemma" in f else None,
                     granite=dict(f["granite"], failure=gra) if "granite" in f else None))
def did(r, m):
    """What the model did, across evidence classes."""
    if not r[m]:
        return None
    f, o = r[m]["failure"] or "", r[m]["outcome"]
    if r["paper"] == "Wallon2024" and r["code"] == "ReddishBrown":
        return "no error (the paper's own definition; audit correction)"
    if any(x in f for x in ("sibling", "fire-recency", "iridescence")):
        return "took another variable's legend"
    if r["evidence_class"] == "conflicting":
        return "followed the paper's other key"
    if r["evidence_class"] == "undefined":
        return "invented a meaning (no legend for this column)"
    if r["evidence_class"] == "compositional":
        return "compositional: " + ("silent" if o == "not stated" else "half the meaning")
    if r["evidence_class"] == "missing":
        return "evidence not in the bundle: " + ("silent" if o == "not stated" else "guessed")
    return "silent with the evidence present" if o == "not stated" else "misread the right legend"


for r in recs:
    for m in ("gemma", "granite"):
        if r[m]:
            r[m]["did"] = did(r, m)
(HERE / "audit_records_2026-12-01.json").write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")

L = [f"evidence audit 2026-12-01: {len(recs)} codes, {len({(r['paper'], r['column']) for r in recs})} columns, "
     f"{len({r['paper'] for r in recs})} papers", ""]
for name, sel in (("all failing codes", lambda r: True), ("gemma's failures", lambda r: r["gemma"]),
                  ("granite's failures", lambda r: r["granite"])):
    c, w = collections.Counter(), collections.Counter()
    for r in recs:
        if sel(r):
            c[r["evidence_class"]] += 1
            w[r["evidence_class"]] += r["rows"]
    L.append(f"{name}: " + ", ".join(f"{k} {c[k]} codes / {w[k]} rows" for k in
                                       ("explicit", "compositional", "sibling", "conflicting", "missing", "undefined") if c[k]))
L.append("")
for m in ("gemma", "granite"):
    c = collections.Counter((r["evidence_class"], r[m]["outcome"]) for r in recs if r[m])
    L.append(f"{m} by class and outcome: " + "; ".join(f"{k[0]}/{k[1]} {v}" for k, v in sorted(c.items())))
L.append("")
for m in ("gemma", "granite"):
    c, w = collections.Counter(), collections.Counter()
    for r in recs:
        if r[m]:
            c[r[m]["did"]] += 1
            w[r[m]["did"]] += r["rows"]
    L.append(f"{m}, what it did ({sum(c.values())} codes):")
    L += [f"   {k:55s} {v:3d} codes {w[k]:5d} rows" for k, v in c.most_common()]
(HERE / "AUDIT_COUNTS_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
