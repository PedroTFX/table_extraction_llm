"""Check v4, offline result (2026-12-01), against the criteria fixed in CHECK_V4_PLAN_2026-12-01.md. No model; reads the
v3 and v4 scored files of both step-3A structured readers, the A2 gate run and the C1 audit labels.
    python check_v4_analysis_2026-12-01.py   -> CHECK_V4_ANALYSIS_2026-12-01.txt"""
import collections
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
READ = {"gemma4": "base-gemma4-struct_2026-12-01_1256", "granite4.2": "base-granite4.2-struct_2026-12-01_1258"}
COMPOSITIONAL = {("Noriega2023", "t7c11"), ("Normandin2017", "t8c4")}
DEF, NO_MEANING = ("defined", "abbreviation"), ("not defined", "convention", "readable")
A2, TXT = {}, {}
for r in json.loads((HERE / "identity_runA2_gemma4_2026-12-01_1750.json").read_text(encoding="utf-8"))["runs"]:
    A2[(r["paper"], r["column"], r["uid"])] = r["decision_heading+rank"]
    TXT[(r["paper"], r["column"], r["uid"])] = r["passage_text"]
LAB = {(x["paper"], x["column"], c): x for x in json.loads((HERE / "c1_audit_labels_2026-12-01.json").read_text(encoding="utf-8"))
       for c in x["codes"]}


def key(s):
    return "".join(str(s or "").split()).lower()


def load(stamp):
    S = {(x["paper"], x["column"], x["code"]): x for x in json.loads((HERE / f"reader2_scored_{stamp}.json").read_text(encoding="utf-8"))}
    R = {(r["paper"], r["column"]): r for r in json.loads((HERE / f"reader2_{stamp}.json").read_text(encoding="utf-8"))["runs"]}
    return S, R


def cited(R, k):
    r = R[k[:2]]
    a = r["codes"][k[2]]["answer"]
    m = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
    if m and 1 <= int(m.group(1)) <= len(r["bundle"]):
        return [r["bundle"][int(m.group(1)) - 1]]
    q = key(a.get("quote"))
    return [u for u in r["bundle"] if q and q in key(TXT.get((k[0], k[1], u)))]


def metrics(S, R, gate):
    keep = (lambda k: True) if not gate else (lambda k: any(A2.get((k[0], k[1], u)) == "this column" for u in cited(R, k)))
    d = [k for k, x in S.items() if x["status"] in DEF]
    ev = [k for k in d if S[k]["evidence"]]
    clean = [k for k in ev if k[:2] not in COMPOSITIONAL]
    right = lambda k: S[k]["outcome"] == "right" and keep(k)
    rows = sum(S[k]["rows"] for k in d)
    wrong = [k for k in d if S[k]["outcome"] == "wrong legend" and keep(k)]
    hall = [k for k, x in S.items() if x["status"] in NO_MEANING and x["outcome"] == "hallucination" and keep(k)]
    review = [k for k, x in S.items() if (x["outcome"] == "review") and keep(k)]
    return {"c1": (sum(map(right, clean)), len(clean)), "c1_198": (sum(map(right, ev)), len(ev)),
            "c2": (len(wrong), len(d), sum(S[k]["rows"] for k in wrong), rows), "c3": len(hall),
            "c4": (sum(S[k]["rows"] for k in d if right(k)), rows), "review": review}


def line(name, m):
    c1, c2 = m["c1"], m["c2"]
    ok2 = c2[0] <= 0.03 * c2[1] and c2[2] <= 0.015 * c2[3]
    return (f"  {name:24s} C1 {c1[0]}/{c1[1]} {c1[0] / c1[1]:.1%} {'PASS' if c1[0] >= 0.9 * c1[1] else 'FAIL'} "
            f"(198: {m['c1_198'][0]}/{m['c1_198'][1]} {m['c1_198'][0] / m['c1_198'][1]:.1%}) | C2 {c2[0]} codes, {c2[2] / c2[3]:.2%} "
            f"rows {'PASS' if ok2 else 'FAIL'} | C3 {m['c3']} {'PASS' if m['c3'] <= 2 else 'FAIL'} | C4 {m['c4'][0] / m['c4'][1]:.2%} "
            f"{'PASS' if m['c4'][0] >= 0.83 * m['c4'][1] else 'FAIL'}" + (f" | review {len(m['review'])}" if m["review"] else ""))


L = ["Check v4, offline (frozen answers), against CHECK_V4_PLAN_2026-12-01.md", ""]
for reader, stamp in READ.items():
    S3, R3 = load(stamp)
    S4, R4 = load(f"{stamp}_v4")
    L.append(f"== {reader} reader ({stamp})")
    for gate in (False, True):
        L.append(line(f"v3{' + A2' if gate else ''}", metrics(S3, R3, gate)))
        L.append(line(f"v4{' + A2' if gate else ''}", metrics(S4, R4, gate)))
    changed = [k for k in S3 if S3[k]["outcome"] != S4[k]["outcome"] or R3[k[:2]]["codes"][k[2]]["check"] != R4[k[:2]]["codes"][k[2]]["check"]]
    lost = [k for k in S3 if R3[k[:2]]["codes"][k[2]]["check"] and not R4[k[:2]]["codes"][k[2]]["check"]]
    L.append(f"  verdicts changed: {len(changed)}; accepted by v3 but refused by v4: {len(lost)}")
    caught = [k for k in S3 if S3[k]["outcome"] == "grounding: check caught a wrong answer"]
    newly = [k for k in caught if R4[k[:2]]["codes"][k[2]]["check"]]
    L.append(f"  answers v3 caught as wrong: {len(caught)}; accepted by v4: {len(newly)} " + str([f'{k[0]} {k[1]} {k[2]}' for k in newly]))
    rec = collections.Counter()
    if reader == "gemma4":
        refused = [k for k in S3 if S3[k]["outcome"] == "grounding: check refused a right answer"]
        L.append("  the audit's refused right readings, by mechanism (recovered = right under v4):")
        by = collections.defaultdict(list)
        for k in refused:
            by[(LAB[k]["primary"], LAB[k]["mechanism"])].append(k)
        for (p, mech), ks in sorted(by.items()):
            got = [k for k in ks if S4[k]["outcome"] == "right"]
            L.append(f"    {p:20s} {mech:46s} {len(got)}/{len(ks)} codes, {sum(S4[k]['rows'] for k in got)}/"
                     f"{sum(S3[k]['rows'] for k in ks)} rows" + ("" if len(got) == len(ks) else "  not recovered: " +
                     ", ".join(f"{k[0]} {k[1]} {k[2]!r}" for k in ks if k not in got)))
    L.append("  every changed verdict (gold status; rows; v3 outcome -> v4 outcome; rule; answer -> v4 answer):")
    for k in sorted(changed):
        x3, x4 = S3[k], S4[k]
        ext = R4[k[:2]]["codes"][k[2]].get("v4") or {}
        a3, a4 = R3[k[:2]]["codes"][k[2]]["answer"], R4[k[:2]]["codes"][k[2]]["answer"]
        rec[(x3["outcome"], x4["outcome"])] += 1
        L.append(f"    {k[0]} {k[1]} {k[2]!r} ({x3['status']}; gold {x3['gold']!r}; {x3['rows']} rows): {x3['outcome']} -> {x4['outcome']} "
                 f"[{ext.get('rule', '-')}] meaning {a3.get('meaning')!r:.70} -> {a4.get('meaning')!r:.60}; passage {a3.get('passage')} -> "
                 f"{a4.get('passage')}")
    L.append("  changes by outcome: " + "; ".join(f"{a} -> {b}: {n}" for (a, b), n in rec.most_common()))
    L.append("")
(HERE / "CHECK_V4_ANALYSIS_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
