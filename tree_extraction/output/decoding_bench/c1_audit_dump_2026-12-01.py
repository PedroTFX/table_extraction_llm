"""C1 error audit, step 1 (2026-12-01): the ungated structured gemma reader (step 3A, base-gemma4-struct_2026-12-01_1256),
before any gate. No model; reads recorded outputs only.
  - every gold code of the benchmark in one of four groups: definition present in the structured bundle (the C1
    denominator), missing from the bundle, no printed definition (not defined / convention / readable), compositional
    (Noriega2023 t7c11, Normandin2017 t8c4, as in the evidence audit) or other statuses (compound, conflicting);
  - for every eligible code the reader got wrong or missed: the gold meaning and quotes, the reader's answer, check
    v3's verdict and reason, the cited passage, and every bundle passage that prints a gold quote (passage texts as
    shown to the reader come from the identity runs, which rebuilt the same frozen bundles).
    python c1_audit_dump_2026-12-01.py   -> C1_AUDIT_CASES_2026-12-01.txt"""
import collections
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
STAMP = "base-gemma4-struct_2026-12-01_1256"
S = json.loads((HERE / f"reader2_scored_{STAMP}.json").read_text(encoding="utf-8"))
R = {(r["paper"], r["column"]): r for r in json.loads((HERE / f"reader2_{STAMP}.json").read_text(encoding="utf-8"))["runs"]}
G = {(c["paper"], c["column"]): c for c in json.loads((HERE / "gold_2026-12-01.json").read_text(encoding="utf-8"))["columns"]}
T = {}
for f in ("identity_runA2_gemma4_2026-12-01_1750.json", "identity_runB_gemma4_2026-12-01_1801.json"):
    for r in json.loads((HERE / f).read_text(encoding="utf-8"))["runs"]:
        T.setdefault((r["paper"], r["column"], r["uid"]), (r["passage_text"], r["header"]))
COMPOSITIONAL = {("Noriega2023", "t7c11"), ("Normandin2017", "t8c4")}
ELIGIBLE = ("defined", "abbreviation")


def key(s):
    return "".join(str(s or "").split()).lower()


def group(x):
    if (x["paper"], x["column"]) in COMPOSITIONAL:
        return "compositional"
    if x["status"] in ELIGIBLE:
        return "definition in the bundle" if x["evidence"] else "definition missing from the bundle"
    if x["status"] in ("not defined", "convention", "readable"):
        return f"no printed definition ({x['status']})"
    return f"other ({x['status']})"


def window(text, q, n=260):
    i = key(text).find(key(q))
    if i < 0:
        return text[:n]
    # map the index in the whitespace-free key back to the text
    j = c = 0
    while j < len(text) and c < i:
        c += not text[j].isspace()
        j += 1
    return ("…" if j > 120 else "") + text[max(0, j - 120): j + n]


L = ["C1 audit cases (ungated structured gemma reader, " + STAMP + ")", ""]
cnt = collections.Counter()
rows = collections.Counter()
for x in S:
    g = group(x)
    cnt[g] += 1
    rows[g] += x["rows"]
L.append("all gold codes by group (codes / rows):")
L += [f"  {g:45s} {cnt[g]:4d} / {rows[g]:6d}" for g in sorted(cnt)]
c1 = [x for x in S if x["status"] in ELIGIBLE and x["evidence"]]
L += ["", f"C1 denominator as fixed: {len(c1)} codes / {sum(x['rows'] for x in c1)} rows, right {sum(x['outcome'] == 'right' for x in c1)}; "
      f"of these compositional {sum(group(x) == 'compositional' for x in c1)}", ""]
fails = sorted((x for x in c1 if x["outcome"] != "right"), key=lambda x: (group(x), x["paper"], x["column"], x["code"]))
for n, x in enumerate(fails, 1):
    col, run = G[(x["paper"], x["column"])], R[(x["paper"], x["column"])]
    e = col["codes"][x["code"]]
    d = run["codes"][x["code"]]
    a = d["answer"]
    L.append(f"#{n:02d} [{group(x)}] {x['paper']} {x['column']} code {x['code']!r} ({x['rows']} rows; {x['status']}) header shown {run['header_shown'][:70]!r}")
    L.append(f"    gold meaning {e.get('meaning')!r}; quotes {[q[:110] for q in (e.get('quotes') or []) + (e.get('quotes_text') or [])][:3]}")
    L.append(f"    reader: {a.get('status')} | meaning {str(a.get('meaning'))[:150]!r} | passage {a.get('passage')} | quote {str(a.get('quote'))[:150]!r}")
    L.append(f"    outcome {x['outcome']} | raw {x['raw']} | check {d.get('check')} pairing_ok {d.get('pairing_ok')} | why {d.get('why')!r}")
    others = {k: v.get("meaning") for k, v in col["codes"].items() if k != x["code"] and v.get("meaning")}
    if others:
        L.append(f"    other codes of the column: {dict(list(others.items())[:8])}")
    m = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
    if m and 1 <= int(m.group(1)) <= len(run["bundle"]):
        u = run["bundle"][int(m.group(1)) - 1]
        t = T.get((x["paper"], x["column"], u), ("?", ""))[0]
        L.append(f"    cited {u}: {window(t, a.get('quote') or '')!r}")
    for i, u in enumerate(run["bundle"], 1):
        t = T.get((x["paper"], x["column"], u), ("", ""))[0]
        for q in (e.get("quotes") or []) + (e.get("quotes_text") or []):
            if q and key(q) in key(t):
                L.append(f"    gold quote in P{i} {u}: {window(t, q)!r}")
                break
    L.append("")
(HERE / "C1_AUDIT_CASES_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L[:14]))
print(f"{len(fails)} failing cases written")
