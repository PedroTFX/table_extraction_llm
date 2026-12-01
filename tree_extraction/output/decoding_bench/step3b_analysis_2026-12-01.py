"""Step 3B analysis (2026-12-01), from the committed runs; no model.
 1. Confusion matrices with the gold classes fixed before the run, and after Claude's by-eye audit of the
    disagreements (identity_labels_audit_2026-12-01.json: passages that, as shown, define this column too; every
    negative pair of those columns was checked, not only the ones a model accepted).
 2. The gate on the step 3A readers: C1-C4 after it, for each judge, and for a perfect judge (the audited gold
    classes) - the upper bound of a gate that decides per passage.
-> STEP3B_ANALYSIS_2026-12-01.txt"""
import collections
import json
from pathlib import Path

HERE = Path(__file__).parent
P = {(r["paper"], r["column"], r["uid"]): r for r in json.loads((HERE / "identity_pairs_2026-12-01.json").read_text(encoding="utf-8"))}
AUD = json.loads((HERE / "identity_labels_audit_2026-12-01.json").read_text(encoding="utf-8"))
RUNS = {"gemma4": "identity_run_gemma4_2026-12-01_1520.json", "granite4.2": "identity_run_granite4.2_2026-12-01_1524.json"}
J = {m: {(r["paper"], r["column"], r["uid"]): r for r in json.loads((HERE / f).read_text(encoding="utf-8"))["runs"]} for m, f in RUNS.items()}
READ = {"gemma4": "base-gemma4-struct_2026-12-01_1256", "granite4.2": "base-granite4.2-struct_2026-12-01_1258"}
RAWFIX = {"gemma4": {("Normandin2017", "t8c4", "P"), ("Normandin2017", "t8c4", "O")},
          "granite4.2": {("Tonelli2021", "t7c18", "3"), ("Wallon2024", "t35c14", "1")}}
DEC = ("this column", "another variable", "not established")
DEF = ("defined", "abbreviation")


def gold(key, audited):
    g = P[key]["gold"]
    return AUD.get("|".join(key), g) if audited else g


L = ["Step 3B analysis: the legend -> column decision", ""]
for m, D in J.items():
    for audited in (False, True):
        cm = collections.Counter()
        for key, r in D.items():
            if not P[key]["compositional"]:
                cm[(gold(key, audited), r["decision"])] += 1
        tp = cm[("this column", "this column")]
        pos = sum(cm[("this column", d)] for d in DEC)
        fa = cm[("sibling", "this column")] + cm[("other", "this column")]
        L.append(f"{m}, gold {'audited' if audited else 'as fixed before the run'}: recall {tp}/{pos} ({tp / pos:.0%}); precision "
                 f"{tp}/{tp + fa} ({tp / (tp + fa):.0%}); siblings accepted {cm[('sibling', 'this column')]}/"
                 f"{sum(cm[('sibling', d)] for d in DEC)}; others accepted {cm[('other', 'this column')]}/{sum(cm[('other', d)] for d in DEC)}")
        for g in ("this column", "sibling", "other"):
            L.append(f"      {g:12s} " + "  ".join(f"{cm[(g, d)]:4d}" for d in DEC))
L.append("")
L.append("the gate on the step 3A readers' accepted outputs (a meaning stands only if a passage it cites is judged 'this column'):")
L.append(f"  {'reader':10s} {'judge':12s} {'C1 right/198':>14s} {'C2 wrong codes, rows':>22s} {'C3':>3s} {'C4 rows right':>14s} | removed: right codes/rows, wrong+invented codes/rows")
for reader, stamp in READ.items():
    RR = json.loads((HERE / f"reader2_{stamp}.json").read_text(encoding="utf-8"))
    S = {(x["paper"], x["column"], x["code"]): x for x in json.loads((HERE / f"reader2_scored_{stamp}.json").read_text(encoding="utf-8"))}
    cite = {}
    for r in RR["runs"]:
        for code, d in r["codes"].items():
            a = d["answer"]
            import re
            mm = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
            if mm and 1 <= int(mm.group(1)) <= len(r["bundle"]):
                cite[(r["paper"], r["column"], code)] = [(r["paper"], r["column"], r["bundle"][int(mm.group(1)) - 1])]
            else:
                q = "".join(str(a.get("quote") or "").split()).lower()
                cite[(r["paper"], r["column"], code)] = [(r["paper"], r["column"], u) for u in r["bundle"]
                                                        if q and q in "".join(J["gemma4"].get((r["paper"], r["column"], u), {}).get("passage_text", "").split()).lower()]
    judges = {"none": None, **{j: j for j in J}, "perfect": "perfect"}
    for jname, j in judges.items():
        def keep(key):
            if j is None:
                return True
            ks = cite.get(key, [])
            if j == "perfect":
                return any(gold(k, True) == "this column" for k in ks)
            return any(J[j].get(k, {}).get("decision") == "this column" for k in ks)
        c1 = c2 = c2r = c3 = c4r = 0
        rem = collections.Counter()
        ev = rows = n = 0
        for key, x in S.items():
            st, out = x["status"], x["outcome"]
            k = keep(key)
            if st in DEF:
                n += 1
                rows += x["rows"]
                ev += bool(x["evidence"])
                if out == "right":
                    if k:
                        c4r += x["rows"]
                        c1 += bool(x["evidence"])
                    else:
                        rem["right"] += 1
                        rem["right rows"] += x["rows"]
                elif out == "wrong legend":
                    if k:
                        c2 += 1
                        c2r += x["rows"]
                    else:
                        rem["wrong"] += 1
                        rem["wrong rows"] += x["rows"]
            elif st in ("not defined", "convention", "readable") and out == "hallucination":
                if k:
                    c3 += 1
                else:
                    rem["wrong"] += 1
                    rem["wrong rows"] += x["rows"]
        ok = lambda b: "PASS" if b else "FAIL"
        L.append(f"  {reader:10s} {jname:12s} {c1:4d} {c1 / ev:5.1%} {ok(c1 >= 0.9 * ev)} {c2:3d}, {c2r / rows:5.2%} {ok(c2 <= 0.03 * n and c2r <= 0.015 * rows)} "
                 f"{c3:2d} {ok(c3 <= 2)} {c4r / rows:6.1%} {ok(c4r >= 0.83 * rows)} | {rem['right']}/{rem['right rows']}, {rem['wrong']}/{rem['wrong rows']}")
(HERE / "STEP3B_ANALYSIS_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
