# usage (from decoding_bench): python3 decoder_miss_groups_2026-12-03.py decoder_miss_mechanism_2026-12-03.jsonl reader2_scored_base-gemma4-struct_2026-12-01_1256.json
import json, collections, sys
R = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
G = {  # (paper, column) -> group; per-code overrides below
 ("Chichorro2022","t9c59"): "1a in-row key", ("Chichorro2022","t9c41"): "1a in-row key",
 ("Taillefer2018","t13c8"): "1b page-split table", ("Taillefer2018","t15c10"): "1b page-split table", ("Taillefer2018","t15c3"): "1b page-split table",
 ("Tonelli2021","t7c11"): "2a header cell / inline 1) x, 2) y", ("Tonelli2021","t7c15"): "2a header cell / inline 1) x, 2) y", ("Tonelli2021","t7c17"): "2a header cell / inline 1) x, 2) y",
 ("Tonelli2021","t7c13"): "2b numbered list under a heading", ("Tonelli2021","t7c14"): "2b numbered list under a heading", ("Tonelli2021","t7c18"): "2b numbered list under a heading",
 ("Uemori2022","t3c1"): "2c definitions-table cell", ("Uemori2022","t3c5"): "2c definitions-table cell", ("Uemori2022","t3c6"): "2c definitions-table cell",
 ("Vidal2023","t11c7"): "2d key file absent at run time", ("Vidal2023","t11c8"): "2d key file absent at run time", ("Vidal2023","t11c9"): "2d key file absent at run time",
 ("Vidal2023","t11c11"): "2d key file absent at run time", ("Vidal2023","t11c14"): "2d key file absent at run time", ("Vidal2023","t12c4"): "2d key file absent at run time",
 ("Vidal2023","t12c5"): "2d key file absent at run time", ("Vidal2023","t12c6"): "2d key file absent at run time",
 ("Taillefer2018","t8c9"): "2e letters shared by several keys", ("Teder2020","t6c7"): "2e letters shared by several keys",
 ("Forrest2015","t4c10"): "3 abbreviation of a named category", ("Noriega2023","t7c11"): "3 abbreviation of a named category",
 ("Normandin2017","t8c4"): "x excluded paper (Normandin2017)",
 ("Arnan2012","t5c2"): "4 offered but kept", ("Arnan2012","t5c3"): "4 offered but kept", ("Uemori2021","t10c6"): "4 offered but kept", ("Graf2021","t8c3"): "4 offered but kept",
 ("Teder2020","t6c6"): "5 combined code / footnote mark", ("Keller1998","t1c6"): "5 combined code / footnote mark",
 ("Viza2023","t5c4"): "x not a decoding target (GT key artefact)",
}
OV = {("Uemori2022","t3c1","1"): "4 offered but kept", ("Uemori2022","t3c6","1"): "4 offered but kept"}
agg = collections.defaultdict(lambda: collections.Counter())
for r in R:
    if r["out"] == "right": continue
    g = OV.get((r["paper"], r["column"], r["code"])) or G.get((r["paper"], r["column"]), "?? " + r["paper"] + " " + r["column"])
    a = agg[g]; a["codes"] += 1; a["rows"] += r["rows"]; a[r["out"]] += r["rows"]; a["cols"] += 0
    a["offered"] += r["offered"]
cols = collections.defaultdict(set)
for r in R:
    if r["out"] != "right":
        g = OV.get((r["paper"], r["column"], r["code"])) or G.get((r["paper"], r["column"]))
        cols[g].add((r["paper"], r["column"]))
T = collections.Counter()
for g in sorted(agg):
    a = agg[g]; T["codes"] += a["codes"]; T["rows"] += a["rows"]
    print(f"{g:42s} cols {len(cols[g]):2d} codes {a['codes']:3d} rows {a['rows']:5d}  never {a['never decoded']:4d} left {a['left as the code']:4d} wrong {a['wrong meaning']:4d}  offered {a['offered']}  papers {sorted({p for p, c in cols[g]})}")
print("total", dict(T))
RS = {(x["paper"], x["column"], x["code"]): x for x in json.load(open(sys.argv[2], encoding="utf-8"))}
print("\nreader (gemma, column-scoped, raw) per group: codes / rows")
rd = collections.defaultdict(collections.Counter)
for r in R:
    if r["out"] == "right": continue
    g = OV.get((r["paper"], r["column"], r["code"])) or G.get((r["paper"], r["column"]))
    raw = (RS.get((r["paper"], r["column"], r["code"])) or {}).get("raw") or "not read"
    rd[g][raw + " codes"] += 1; rd[g][raw + " rows"] += r["rows"]
for g in sorted(rd): print(f"  {g:42s}", dict(sorted(rd[g].items())))
