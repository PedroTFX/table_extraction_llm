"""Step 3A comparison (2026-12-01): flat bundles against structured bundles, gemma4:e4b and granite4.2:8b, base prompt
and check v3, gold 2026-12-01 (201 codes / 7,836 rows; Uemori2022 t3c6 'conflicting', apart). Raw readings judged by
meaning with the audit's corrections (a legend's whole phrase, 'no/yes', another item that holds the gold's words);
accepted outputs as scored, with the same corrections. Writes STEP3A_COMPARE_2026-12-01.txt."""
import collections
import json
from pathlib import Path

HERE = Path(__file__).parent
R = {("gemma", "flat"): "base-gemma4_2026-11-30_1344_g1201", ("gemma", "struct"): "base-gemma4-struct_2026-12-01_1256",
     ("granite", "flat"): "base-granite4.2_2026-11-30_1347_g1201", ("granite", "struct"): "base-granite4.2-struct_2026-12-01_1258"}
WRONG = {("gemma", "flat"): {("Normandin2017", "t8c4", "P"), ("Normandin2017", "t8c4", "O"), ("Wallon2024", "t35c14", "1"), ("Wallon2024", "t35c14", "0")},
         ("gemma", "struct"): {("Normandin2017", "t8c4", "P"), ("Normandin2017", "t8c4", "O")},
         ("granite", "flat"): {("Gathof2022", "t6c4", "1")},
         ("granite", "struct"): {("Tonelli2021", "t7c18", "3"), ("Wallon2024", "t35c14", "1")}}
DEF = ("defined", "abbreviation")
D = {k: {(x["paper"], x["column"], x["code"]): x for x in json.loads((HERE / f"reader2_scored_{s}.json").read_text(encoding="utf-8"))}
     for k, s in R.items()}
for k, d in D.items():
    for key, x in d.items():
        x["raw_c"] = "wrong" if key in WRONG[k] else x["raw"]
        x["acc_c"] = "wrong legend" if key in WRONG[k] and x["outcome"] == "right" else x["outcome"]
L = ["Step 3A: flat against structured bundles (base prompt, check v3, gold 2026-12-01: 201 codes / 7,836 rows)", ""]
for m in ("gemma", "granite"):
    L.append(f"== {m}")
    for cond in ("flat", "struct"):
        d = D[(m, cond)]
        dd = [x for x in d.values() if x["status"] in DEF]
        rows = sum(x["rows"] for x in dd)
        ev = [x for x in dd if x["evidence"]]
        acc, accw = collections.Counter(x["acc_c"] for x in dd), collections.Counter()
        raw, raww = collections.Counter(x["raw_c"] for x in dd), collections.Counter()
        for x in dd:
            accw[x["acc_c"]] += x["rows"]; raww[x["raw_c"]] += x["rows"]
        hall = sum(x["outcome"] == "hallucination" for x in d.values() if x["status"] in ("not defined", "convention", "readable"))
        c1 = sum(x["acc_c"] == "right" for x in ev)
        rc1 = sum(x["raw_c"] == "right" for x in ev)
        L += [f"  {cond:6s} accepted: right {acc['right']} codes / {accw['right']} rows ({accw['right'] / rows:.1%}); wrong {acc['wrong legend']} / "
              f"{accw['wrong legend']} ({accw['wrong legend'] / rows:.2%}); refused right {acc['grounding: check refused a right answer']} / "
              f"{accw['grounding: check refused a right answer']}; caught wrong {acc['grounding: check caught a wrong answer']} / "
              f"{accw['grounding: check caught a wrong answer']}; reading failure {acc['reading failure']}; retrieval failure {acc['retrieval failure']}",
              f"         raw:      right {raw['right']} codes / {raww['right']} rows ({raww['right'] / rows:.1%}); wrong {raw['wrong']} / {raww['wrong']} "
              f"({raww['wrong'] / rows:.2%}); not stated {raw['not stated']} / {raww['not stated']}",
              f"         C1 {c1}/{len(ev)} ({c1 / len(ev):.1%}) {'PASS' if c1 >= 0.9 * len(ev) else 'FAIL'} [raw {rc1}/{len(ev)} = {rc1 / len(ev):.1%}]; "
              f"C2 {acc['wrong legend']} codes, {accw['wrong legend'] / rows:.2%} rows {'PASS' if acc['wrong legend'] <= 0.03 * len(dd) and accw['wrong legend'] <= 0.015 * rows else 'FAIL'}; "
              f"C3 {hall} {'PASS' if hall <= 2 else 'FAIL'}; C4 {accw['right'] / rows:.1%} {'PASS' if accw['right'] >= 0.83 * rows else 'FAIL'}"]
    # code transitions of the raw reading
    t = collections.Counter()
    moves = collections.defaultdict(list)
    for key, x in D[(m, "flat")].items():
        if x["status"] not in DEF:
            continue
        y = D[(m, "struct")][key]
        t[(x["raw_c"], y["raw_c"])] += 1
        if x["raw_c"] != y["raw_c"]:
            moves[(x["raw_c"], y["raw_c"])].append(f"{key[0]} {key[1]} {key[2]!r} ({x['rows']})")
    L.append("  raw reading, flat -> structured: " + "; ".join(f"{a}->{b} {n}" for (a, b), n in sorted(t.items()) if a != b))
    for (a, b), ks in sorted(moves.items()):
        L.append(f"     {a} -> {b}: " + ", ".join(ks))
    L.append("")
L.append("examined cases (raw reading flat -> structured; accepted outcome flat -> structured):")
for p, cols in (("Tonelli2021", ("t7c13", "t7c14", "t7c18")), ("Vidal2023", None), ("Wallon2024", ("t28c10", "t28c11", "t28c5", "t35c14")),
                ("Uemori2022", ("t3c1",)), ("Guariento2020", ("t4c17",)), ("Fiedler2021", ("t7c2",))):
    for key in sorted(k for k in D[("gemma", "flat")] if k[0] == p and (cols is None or k[1] in cols)):
        parts = []
        for m in ("gemma", "granite"):
            x, y = D[(m, "flat")][key], D[(m, "struct")][key]
            parts.append(f"{m}: {x['raw_c']} -> {y['raw_c']} | {x['acc_c']} -> {y['acc_c']} {y['a_meaning'][:38]!r}")
        L.append(f"  {key[0]} {key[1]} {key[2]!r} [{D[('gemma', 'flat')][key]['status']}]  " + "  ||  ".join(parts))
(HERE / "STEP3A_COMPARE_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
