"""C1 error audit, step 2 (2026-12-01): tables from the by-eye labels (c1_audit_labels_2026-12-01.json) of every
failing eligible code of the ungated structured gemma reader; code- and row-weighted. No model.
    python c1_audit_tables_2026-12-01.py   -> C1_AUDIT_TABLES_2026-12-01.txt"""
import collections
import json
from pathlib import Path

HERE = Path(__file__).parent
STAMP = "base-gemma4-struct_2026-12-01_1256"
S = json.loads((HERE / f"reader2_scored_{STAMP}.json").read_text(encoding="utf-8"))
LAB = json.loads((HERE / "c1_audit_labels_2026-12-01.json").read_text(encoding="utf-8"))
COMPOSITIONAL = {("Noriega2023", "t7c11"), ("Normandin2017", "t8c4")}
lab = {(x["paper"], x["column"], c): x for x in LAB for c in x["codes"]}
elig = [x for x in S if x["status"] in ("defined", "abbreviation") and x["evidence"]]
fails = [x for x in elig if x["outcome"] != "right"]
k = lambda x: (x["paper"], x["column"], x["code"])
assert {k(x) for x in fails} == set(lab), (len(fails), len(lab), {k(x) for x in fails} ^ set(lab))
clean = [x for x in elig if (x["paper"], x["column"]) not in COMPOSITIONAL]
rows = lambda xs: sum(x["rows"] for x in xs)
right = lambda xs: [x for x in xs if x["outcome"] == "right"]

L = [f"C1 audit tables (ungated structured gemma reader, {STAMP})", ""]
L += ["C1:",
      f"  as fixed (definition in the bundle, compositional included): {len(right(elig))}/{len(elig)} codes "
      f"({len(right(elig)) / len(elig):.1%}); rows {rows(right(elig))}/{rows(elig)} ({rows(right(elig)) / rows(elig):.1%})",
      f"  definitions in the bundle only (the review's denominator):  {len(right(clean))}/{len(clean)} codes "
      f"({len(right(clean)) / len(clean):.1%}); rows {rows(right(clean))}/{rows(clean)} ({rows(right(clean)) / rows(clean):.1%})", ""]

CLASSES = ["validator refusal", "reading error", "omission", "pairing error", "structural interpretation",
           "genuine ambiguity or conflict", "compositional code"]
by = collections.defaultdict(list)
for x in fails:
    by[lab[k(x)]["primary"]].append(x)
nf, rf = len([x for x in fails if lab[k(x)]["primary"] != "compositional code"]), rows([x for x in fails if lab[k(x)]["primary"] != "compositional code"])
L.append(f"failing codes by primary cause (codes / rows; share of the {nf} non-compositional failures, {rf} rows):")
for c in CLASSES:
    xs = by.get(c, [])
    share = "" if c == "compositional code" else f"  ({len(xs) / nf:5.1%} of codes, {rows(xs) / rf:5.1%} of rows)"
    L.append(f"  {c:32s} {len(xs):3d} / {rows(xs):5d}{share}")
L.append(f"  {'total':32s} {len(fails):3d} / {rows(fails):5d}")
model = [x for x in fails if lab[k(x)]["primary"] in ("reading error", "omission", "pairing error", "structural interpretation",
                                                     "genuine ambiguity or conflict")]
L += ["", f"model errors (reading, omission, pairing, structural, ambiguity): {len(model)} / {rows(model)}; "
          f"validator refusals: {len(by['validator refusal'])} / {rows(by['validator refusal'])}", ""]

L.append("secondary causes (codes / rows; any primary):")
sec = collections.defaultdict(list)
for x in fails:
    for s in lab[k(x)]["secondary"]:
        sec[s].append(x)
L += [f"  {s:32s} {len(xs):3d} / {rows(xs):5d}" for s, xs in sorted(sec.items())]

L += ["", "mechanism within each primary cause (codes / rows):"]
mech = collections.defaultdict(list)
for x in fails:
    mech[(lab[k(x)]["primary"], lab[k(x)]["mechanism"])].append(x)
for (p, m), xs in sorted(mech.items(), key=lambda t: (CLASSES.index(t[0][0]), -len(t[1]))):
    L.append(f"  {p:30s} | {m:45s} {len(xs):3d} / {rows(xs):5d}  " + ", ".join(sorted({x["paper"] + " " + x["column"] for x in xs})))

L += ["", "upper bound on C1 (definitions in the bundle only) if one primary cause were removed entirely:"]
for c in CLASSES[:-1]:
    xs = by.get(c, [])
    if xs:
        n = len(right(clean)) + len(xs)
        L.append(f"  {c:32s} {n}/{len(clean)} codes ({n / len(clean):.1%}); rows {(rows(right(clean)) + rows(xs)) / rows(clean):.1%}")
(HERE / "C1_AUDIT_TABLES_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
