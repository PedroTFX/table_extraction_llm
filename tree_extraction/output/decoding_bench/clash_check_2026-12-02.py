"""Tuning only: would a same-meaning clash rule (two codes of one column cannot share one meaning) catch the errors a
trusted reader makes? Reads the frozen step-3A answers, their scored raw readings, check L's geometry (quote printed),
and A2's recorded decisions. No model."""
import collections
import json
import re

n = lambda s: " ".join(re.sub(r"[^\w]+", " ", str(s or "").lower()).split())
DEF, NOM = ("defined", "abbreviation"), ("not defined", "convention", "readable")
COMP = {("Noriega2023", "t7c11"), ("Normandin2017", "t8c4")}
A2 = {}
for r in json.load(open("identity_runA2_gemma4_2026-12-01_1750.json"))["runs"]:
    A2[(r["paper"], r["column"], r["uid"])] = r["decision_heading+rank"]

for name, st in (("gemma4", "base-gemma4-struct_2026-12-01_1256"), ("granite4.2", "base-granite4.2-struct_2026-12-01_1258")):
    S = {(x["paper"], x["column"], x["code"]): x for x in json.load(open(f"reader2_scored_{st}_L.json"))}
    R = {(r["paper"], r["column"]): r for r in json.load(open(f"checkL_run_{st}_L.json"))["runs"]}
    S3 = {(x["paper"], x["column"], x["code"]): x for x in json.load(open(f"reader2_scored_{st}.json"))}
    R3 = {(r["paper"], r["column"]): r for r in json.load(open(f"reader2_{st}.json"))["runs"]}

    def cited(RR, k):
        r = RR[k[:2]]
        a = r["codes"][k[2]]["answer"]
        m = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
        return [r["bundle"][int(m.group(1)) - 1]] if m and 1 <= int(m.group(1)) <= len(r["bundle"]) else []

    geo = {k for k in S if (R[k[:2]]["codes"][k[2]].get("L") or {}).get("passage")}
    groups = collections.defaultdict(list)
    for k in geo:
        groups[(k[0], k[1], n(R[k[:2]]["codes"][k[2]]["answer"].get("meaning")))].append(k)
    clash = {k for g in groups.values() if len(g) > 1 for k in g}
    v3acc = {k for k in S3 if R3[k[:2]]["codes"][k[2]]["check"]}

    def met(acc, RR, gate):
        if gate:
            acc = {k for k in acc if any(A2.get((k[0], k[1], u)) == "this column" for u in cited(RR, k))}
        d = [k for k in S if S[k]["status"] in DEF]
        clean = [k for k in d if S[k]["evidence"] and k[:2] not in COMP]
        c1 = sum(1 for k in clean if k in acc and S[k]["raw"] == "right")
        wrong = [k for k in d if k in acc and S[k]["raw"] == "wrong"]
        hall = [k for k in S if S[k]["status"] in NOM and k in acc]
        rows = sum(S[k]["rows"] for k in d)
        wr = sum(S[k]["rows"] for k in wrong)
        rr = sum(S[k]["rows"] for k in d if k in acc and S[k]["raw"] == "right")
        return f"C1 {c1}/{len(clean)} | C2 {len(wrong)} codes {wr / rows:.2%} rows | C3 {len(hall)} | C4 {rr / rows:.2%}"

    print(f"== {name} reader: answers with the quote printed {len(geo)}; in a same-meaning clash {len(clash)}")
    for gate in (False, True):
        g = " + A2" if gate else ""
        print(f"  {'v3' + g:28s}", met(v3acc, R3, gate))
        print(f"  {'trust reader' + g:28s}", met(geo, R, gate))
        print(f"  {'trust reader - clashes' + g:28s}", met(geo - clash, R, gate))
    kind = lambda k: ("hallucination" if S[k]["status"] in NOM else str(S[k]["raw"]) if S[k]["status"] in DEF
                      else S[k]["status"])
    print("  clash codes by outcome:", dict(collections.Counter(kind(k) for k in clash)))
    print("  right codes in clashes:", sorted(f"{k[0]} {k[1]} {k[2]}" for k in clash if kind(k) == "right"))
    left = [k for k in geo - clash if kind(k) in ("wrong", "hallucination")]
    print("  wrong / hallucinated left after the clash rule:", sorted(f"{k[0]} {k[1]} {k[2]} ({kind(k)})" for k in left))
