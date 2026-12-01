"""Design A analysis (2026-12-01): one legend within a passage, against 3B's whole-passage decision. No model.
Same 536 pairs and gold (as fixed before the run, and audited: identity_labels_audit_2026-12-01.json). Measures, per
judge: recall and precision; sibling legends accepted; false rejection of true legends on same-unit columns; decisions
that contradict their own evidence (a true legend judged not 'this column' while the evidence quoted names the column);
and the gate on the step 3A readers' accepted outputs, at the passage (any span 'this column') and at the span that holds
the reader's quote, with C1-C4 after it.
    python step3b_a_analysis_2026-12-01.py <runA gemma> <runA granite>   -> STEP3B_A_ANALYSIS_2026-12-01.txt"""
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
P = {(r["paper"], r["column"], r["uid"]): r for r in json.loads((HERE / "identity_pairs_2026-12-01.json").read_text(encoding="utf-8"))}
AUD = json.loads((HERE / "identity_labels_audit_2026-12-01.json").read_text(encoding="utf-8"))
G = {(c["paper"], c["column"]): c for c in json.loads((HERE / "gold_2026-12-01.json").read_text(encoding="utf-8"))["columns"]}
if any("=" in a for a in sys.argv[1:]):              # label=file[#version] (corrected A: version 'heading' or 'heading+rank')
    RUNS = dict(a.split("=", 1) for a in sys.argv[1:])
else:
    RUNS = {"3B gemma4": "identity_run_gemma4_2026-12-01_1520.json", "3B granite4.2": "identity_run_granite4.2_2026-12-01_1524.json",
            "A gemma4": sys.argv[1], "A granite4.2": sys.argv[2]}


def load(spec):
    f, _, v = spec.partition("#")
    out = {}
    for r in json.loads((HERE / f).read_text(encoding="utf-8"))["runs"]:
        if v:
            r = dict(r, decision=r[f"decision_{v}"], evidence=r[f"evidence_{v}"], segments=r[f"segments_{v}"])
        out[(r["paper"], r["column"], r["uid"])] = r
    return out


J = {m: load(spec) for m, spec in RUNS.items()}
OUTF = HERE / ("STEP3B_B2_ANALYSIS_2026-12-01.txt" if any(m.startswith("B2") for m in RUNS) else
               "STEP3B_B_ANALYSIS_2026-12-01.txt" if any(m.startswith("B") for m in RUNS) else
               "STEP3B_A2_ANALYSIS_2026-12-01.txt" if any("#" in v for v in RUNS.values()) else "STEP3B_A_ANALYSIS_2026-12-01.txt")
LIST_REMOVED = any(m.startswith("B") for m in RUNS)   # design B: also list the decodes each passage gate removes
READ = {"gemma4": "base-gemma4-struct_2026-12-01_1256", "granite4.2": "base-granite4.2-struct_2026-12-01_1258"}
DEC = ("this column", "another variable", "not established")
DEF = ("defined", "abbreviation")
STOP = set("the of and in a an to for with by on as at or is are was were be this that from table column".split())


def key(s):
    return "".join(str(s or "").split()).lower()


def words(t):
    return {w for w in re.findall(r"[a-z]{4,}", str(t).lower()) if w not in STOP}


def gold(k, audited):
    return AUD.get("|".join(k), P[k]["gold"]) if audited else P[k]["gold"]


def names_column(k, r, ev):
    col = G[k[:2]]
    return bool(words(ev) & words((col.get("identity") or {}).get("words", "") + " " + str(r["header"]).split("(the head")[0]))


L = ["Design A (one legend within a passage) against 3B (the whole passage); same pairs, gold and bundles", ""]
L.append(f"{'judge':15s} {'gold':8s} {'recall':>13s} {'precision':>13s} {'siblings acc.':>14s} {'others acc.':>12s} "
         f"{'same-unit rejected':>19s} {'contradicting':>14s}")
for m, D in J.items():
    for audited in (False, True):
        cm = collections.Counter()
        su_rej = su_n = contra = rej = 0
        for k, r in D.items():
            if P[k]["compositional"]:
                continue
            g = gold(k, audited)
            cm[(g, r["decision"])] += 1
            if g == "this column":
                same = P[k]["identity_kind"] == "named with the legend"
                su_n += same
                if r["decision"] != "this column":
                    rej += 1
                    su_rej += same
                    evs = [s["evidence"] for s in r.get("segments", [])] or [r["evidence"]]
                    contra += any(names_column(k, r, e) for e in evs)
        tp = cm[("this column", "this column")]
        pos = sum(cm[("this column", d)] for d in DEC)
        fa = cm[("sibling", "this column")] + cm[("other", "this column")]
        L.append(f"{m:15s} {'audited' if audited else 'fixed':8s} {tp:4d}/{pos} {tp / pos:4.0%} {tp:4d}/{tp + fa} {tp / (tp + fa):4.0%} "
                 f"{cm[('sibling', 'this column')]:5d}/{sum(cm[('sibling', d)] for d in DEC):<8d} {cm[('other', 'this column')]:4d}/"
                 f"{sum(cm[('other', d)] for d in DEC):<7d} {su_rej:6d}/{su_n:<12d} {contra:5d}/{rej}")
L += ["", "the gate on the step 3A readers' accepted outputs:",
      f"  {'reader':10s} {'judge':16s} {'level':8s} {'C1 right/198':>15s} {'C2 wrong codes, rows':>22s} {'C3':>7s} {'C4 rows':>13s} | removed right (codes/rows; same-unit), wrong+invented"]
for reader, stamp in READ.items():
    RR = json.loads((HERE / f"reader2_{stamp}.json").read_text(encoding="utf-8"))
    S = {(x["paper"], x["column"], x["code"]): x for x in json.loads((HERE / f"reader2_scored_{stamp}.json").read_text(encoding="utf-8"))}
    cited = {}
    for r in RR["runs"]:
        for code, d in r["codes"].items():
            a = d["answer"]
            mm = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
            q = key(a.get("quote"))
            if mm and 1 <= int(mm.group(1)) <= len(r["bundle"]):
                ks = [(r["paper"], r["column"], r["bundle"][int(mm.group(1)) - 1])]
            else:
                ks = [(r["paper"], r["column"], u) for u in r["bundle"]
                      if q and q in key(next(iter(J.values())).get((r["paper"], r["column"], u), {}).get("passage_text"))]
            cited[(r["paper"], r["column"], code)] = (ks, q)
    combos = [("none", None, "-")] + [(j, j, lvl) for j in J for lvl in (("passage", "span") if j.startswith("A") else ("passage",))] + \
             [("perfect", "perfect", "passage")]
    for jname, j, lvl in combos:
        def keep(k):
            if j is None:
                return True
            ks, q = cited.get(k, ([], ""))
            if j == "perfect":
                return any(gold(x, True) == "this column" for x in ks)
            out = []
            for x in ks:
                r = J[j].get(x)
                if not r:
                    continue
                if lvl == "span":
                    hit = [s for s in r.get("segments", []) if q and q in key(s["text"])]
                    if hit:
                        out.append(any(s["decision"] == "this column" for s in hit))
                        continue
                out.append(r["decision"] == "this column")
            return any(out)
        c1 = c2 = c2r = c3 = c4r = ev = rows = n = 0
        rem = collections.Counter()
        gone = []
        for k, x in S.items():
            st, o, kp = x["status"], x["outcome"], keep(k)
            if st in DEF:
                n += 1
                rows += x["rows"]
                ev += bool(x["evidence"])
                if o == "right":
                    if kp:
                        c4r += x["rows"]
                        c1 += bool(x["evidence"])
                    else:
                        gone.append(f"right {k[0]} {k[1]} '{k[2]}' ({x['rows']} rows, cited {', '.join(u for _, _, u in cited.get(k, ([], ''))[0]) or '-'})")
                        rem["right"] += 1
                        rem["rows"] += x["rows"]
                        rem["same-unit"] += (G[k[:2]].get("identity") or {}).get("kind") == "named with the legend"
                elif o == "wrong legend":
                    if kp:
                        c2 += 1
                        c2r += x["rows"]
                    else:
                        rem["wrong"] += 1
            elif st in ("not defined", "convention", "readable") and o == "hallucination":
                if kp:
                    c3 += 1
                else:
                    rem["wrong"] += 1
        ok = lambda b: "PASS" if b else "FAIL"
        L.append(f"  {reader:10s} {jname:16s} {lvl:8s} {c1:4d} {c1 / ev:5.1%} {ok(c1 >= 0.9 * ev)} {c2:3d}, {c2r / rows:5.2%} "
                 f"{ok(c2 <= 0.03 * n and c2r <= 0.015 * rows)} {c3:2d} {ok(c3 <= 2)} {c4r / rows:6.1%} {ok(c4r >= 0.83 * rows)} | "
                 f"{rem['right']}/{rem['rows']}; {rem['same-unit']}, {rem['wrong']}")
        if LIST_REMOVED and reader == "gemma4" and lvl == "passage" and j not in (None, "perfect"):
            L += [f"      removed: {g}" for g in gone]
OUTF.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
