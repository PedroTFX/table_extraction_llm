"""Design B diagnostics (2026-12-01), against corrected A (A2, 'heading+rank'); no model.
  - labels: printed in the passage as shown; copied from the column header instead (not printed in the passage, but
    its words are the header's); label source and scope counts;
  - the review's diagnostic cases: A2's ten accepted sibling legends, the multi-variable true legends, Ambsperg's
    marked key, the same-unit controls;
  - every pair whose decision differs between A2 and B, with B's label, source and scope.
    python step3b_b_diagnostics_2026-12-01.py <runB file>   -> STEP3B_B_DIAGNOSTICS_2026-12-01.txt"""
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
P = {(r["paper"], r["column"], r["uid"]): r for r in json.loads((HERE / "identity_pairs_2026-12-01.json").read_text(encoding="utf-8"))}
AUD = json.loads((HERE / "identity_labels_audit_2026-12-01.json").read_text(encoding="utf-8"))
G = {(c["paper"], c["column"]): c for c in json.loads((HERE / "gold_2026-12-01.json").read_text(encoding="utf-8"))["columns"]}
A2 = {(r["paper"], r["column"], r["uid"]): r for r in json.loads((HERE / "identity_runA2_gemma4_2026-12-01_1750.json").read_text(encoding="utf-8"))["runs"]}
B = {(r["paper"], r["column"], r["uid"]): r for r in json.loads((HERE / sys.argv[1]).read_text(encoding="utf-8"))["runs"]}


def key(s):
    return "".join(str(s or "").split()).lower()


def gold(k):
    return AUD.get("|".join(k), P[k]["gold"])


def defines(k):
    """How many gold columns of the paper the passage, as shown, prints a gold quote of."""
    t = key(B[k]["passage_text"])
    return sum(1 for c in G.values() if c["paper"] == k[0] and any(key(q) in t for e in c["codes"].values()
               if e["status"] in ("defined", "abbreviation", "conflicting") for q in e.get("quotes") or []))


L = [f"Design {'B in two calls' if 'runB2' in sys.argv[1] else 'B'} diagnostics (gemma4, against corrected A)", ""]
segs = [s for r in B.values() for s in r["segments"]]
src = collections.Counter(s["label_source"] for s in segs)
printed = sum(s["label_printed"] for s in segs if s["label"])
from_header = sum(1 for r in B.values() for s in r["segments"] if s["label"] and not s["label_printed"]
                  and key(s["label"]) in key(r["header"]))
L += [f"spans {len(segs)}: label given {sum(bool(s['label']) for s in segs)}; printed in the passage {printed}; copied from the column "
      f"header instead {from_header}; scope given {sum(bool(s['scope']) for s in segs)}",
      "label sources: " + ", ".join(f"{k} {v}" for k, v in src.most_common()),
      f"'this column' decisions whose label is not printed in the passage: "
      f"{sum(1 for s in segs if s['decision'] == 'this column' and not s['label_printed'])}", ""]

if "role" in segs[0]:                               # two-call B: the role code gave each copied label
    L += ["roles: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(s["role"] for s in segs).most_common()),
          f"decision calls whose label was shown: {sum(bool(s['label_shown']) for s in segs)}; scope shown: "
          f"{sum(bool(s['scope_shown']) for s in segs)}", ""]
L.append("A2's accepted sibling legends, under B:")
for k, r in A2.items():
    if gold(k) == "sibling" and r["decision"] == "this column":
        b = B[k]
        best = next((s for s in b["segments"] if s["decision"] == b["decision"]), b["segments"][0])
        L.append(f"  {k[0]} {k[1]} {k[2]}: B {b['decision']} | label {best['label'][:50]!r} ({best['label_source']}) scope {best['scope'][:40]!r}")
L.append("")
for name, sel in (("true legends in passages that define several variables", lambda k: gold(k) == "this column" and defines(k) >= 2),
                  ("true legends on same-unit columns", lambda k: gold(k) == "this column" and P[k]["identity_kind"] == "named with the legend"),
                  ("Ambsperg's marked keys (t0c4 †, t0c5 ‡), all pairs", lambda k: k[0] == "AmbspergTraun1991")):
    ks = [k for k in B if sel(k) and not P[k]["compositional"]]
    a = sum(A2[k]["decision"] == "this column" for k in ks)
    b = sum(B[k]["decision"] == "this column" for k in ks)
    L.append(f"{name}: accepted A2 {a}/{len(ks)}, B {b}/{len(ks)}")
    if name.startswith("Ambsperg"):
        for k in ks:
            L.append(f"   {k[1]} {k[2]} gold {gold(k)}: A2 {A2[k]['decision']}, B {B[k]['decision']} | "
                     + "; ".join(f"{s['decision'][:4]} label {s['label'][:30]!r} ({s['label_source'][:12]})" for s in B[k]["segments"][:4]))
L += ["", "every pair whose decision differs between A2 and B (gold class; A2 -> B; B's deciding label, source, scope):"]
for k in sorted(B):
    if A2[k]["decision"] != B[k]["decision"] and not P[k]["compositional"]:
        b = B[k]
        best = next((s for s in b["segments"] if s["decision"] == b["decision"]), b["segments"][0])
        L.append(f"  [{gold(k):11s}] {k[0]} {k[1]} {k[2]}: {A2[k]['decision']} -> {b['decision']} | label {best['label'][:45]!r} "
                 f"({best['label_source']}) scope {best['scope'][:30]!r} | «{best['text'][:60]}»")
(HERE / ("STEP3B_B2_DIAGNOSTICS_2026-12-01.txt" if "runB2" in sys.argv[1] else "STEP3B_B_DIAGNOSTICS_2026-12-01.txt")).write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
