"""Evidence audit, 2026-12-01 (after the review of the model comparison): no model, no judgement. For every code
that gemma4:e4b or granite4.2:8b (base prompt, gold 2026-11-30) got wrong, left unstated or invented
(audit_failures_2026-12-01.json), it dumps:
  - the extracted source: the units that print the gold quotes, with what precedes them in the unit;
  - the target context: the column's header path, the table's caption, example rows;
  - the retrieved bundle of each run: every passage, where it is printed, whether it holds a gold quote, and the
    window around each code it prints;
  - each model's answer, with the text of the passage it cited.
For every gold column (not only the failing ones) it also dumps the context of its legend (the units holding the gold
quotes, and the 300 characters before each quote) next to the column's header and caption, for the legend-to-column
annotation.

Run on the remote, from tree_extraction/src/v24:
    PYTHONPATH=. ../../../.venv/bin/python ../../output/decoding_bench/audit_gather_2026-12-01.py
-> audit_context_2026-12-01.txt, identity_context_2026-12-01.txt
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import column_reader as cr
import decode_bench as db
import full_run_v24 as fr

HERE = Path(__file__).resolve().parent
RUNS = {"gemma": "reader2_base-gemma4_2026-11-30_1344.json", "granite": "reader2_base-granite4.2_2026-11-30_1347.json"}
FAIL = json.loads((HERE / "audit_failures_2026-12-01.json").read_text(encoding="utf-8"))
G = {(c["paper"], c["column"]): c for c in db.gold()}
runs = {m: {(r["paper"], r["column"]): r for r in json.loads((HERE / f).read_text(encoding="utf-8"))["runs"]}
        for m, f in RUNS.items()}
head = fr.head_runs()
cache = {}


def paper(p):
    if p not in cache:
        cache[p] = db.Paper(p, head)
    return cache[p]


def windows(text, codes, w=110):
    out = []
    for code in codes:
        for rx in db.code_res(code):
            for m in list(rx.finditer(text))[:2]:
                out.append(f"[{code}] …{text[max(0, m.start() - w):m.end() + w]}…")
    return out


def quote_units(P, e):
    out = []
    for q in e.get("quotes") or []:
        for u in P.units:
            i = db.key(u["flat"]).find(db.key(q))
            if i >= 0:
                pos = len(u["flat"]) - len(u["flat"].lstrip())
                # the quote's start in the flat text (whitespace forgiven)
                n, j = 0, 0
                for j, ch in enumerate(u["flat"]):
                    if n == i:
                        break
                    n += not ch.isspace()
                out.append((q, u, j))
    return out


L = ["EVIDENCE AUDIT CONTEXT 2026-12-01: every failing code of gemma4:e4b and granite4.2:8b (base prompt, gold 2026-11-30)", ""]
bycol = collections.defaultdict(list)
for f in FAIL:
    bycol[(f["paper"], f["column"])].append(f)
for (p, cn), fs in sorted(bycol.items()):
    P = paper(p)
    col = G[(p, cn)]
    k, c = db.tk(cn)
    codes = db.column_codes(P, k, c, col)
    L += ["=" * 118, f"{p} {cn}   GT trait {col.get('traits_gt')}   note: {col.get('note', '')}",
          f"  header path: {P.header(k, c)!r}", f"  caption: {cr.caption_of(P, k)!r}",
          f"  values: {collections.Counter(P.body(k, c)).most_common(12)}", f"  example rows: {cr.examples(P, k, c)}",
          "  failing codes:"]
    for f in fs:
        e = col["codes"][f["code"]]
        L.append(f"    {f['code']!r} gold {e['status']} {e.get('meaning')!r} pairing {e.get('pairing')} | "
                 + " | ".join(f"{m}: {f[m]['outcome']} {f[m]['answer']!r}" for m in RUNS if m in f))
    L.append("  extracted source (units printing the gold quotes):")
    seen = set()
    for f in fs:
        e = col["codes"][f["code"]]
        for q, u, j in quote_units(P, e):
            if (u["uid"], q) in seen:
                continue
            seen.add((u["uid"], q))
            L.append(f"    {f['code']!r} quote {q!r} in {u['uid']} ({cr.where(u)}): …{u['flat'][max(0, j - 300):j + len(q) + 150]}…")
        if not e.get("quotes"):
            L.append(f"    {f['code']!r}: no gold quote ({e['status']})")
    for m, R in runs.items():
        r = R.get((p, cn))
        if not r:
            continue
        L.append(f"  bundle of {m} ({len(r['bundle'])} passages):")
        res = {code: db.code_res(code) for code in codes}
        units = {u["uid"]: u for u in P.units}
        for i, uid in enumerate(r["bundle"], 1):
            u = units[uid]
            t = db.shown(u, res)
            gold_in = sorted(code for code, e in col["codes"].items() if e.get("quotes") and db.covered([{"text": t}], e["quotes"]))
            L.append(f"    P{i} {uid} ({cr.where(u)}) gold quotes of {gold_in or '-'}; {len(t)} chars")
            for wtxt in windows(t, [f_["code"] for f_ in fs])[:4]:
                L.append(f"        {wtxt}")
        L.append(f"  answers of {m}:")
        for f in fs:
            a = r["codes"][f["code"]]["answer"]
            pid = a.get("passage", "")
            cited = ""
            try:
                n = int(pid.strip().lstrip("Pp"))
                cited = f" -> P{n} = {r['bundle'][n - 1]}"
            except (ValueError, IndexError):
                pass
            L.append(f"    {f['code']!r}: {a.get('status')} {a.get('meaning', '')[:90]!r} quote {a.get('quote', '')[:90]!r} passage {pid}{cited}")
    L.append("")
(HERE / "audit_context_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"audit context: {len(bycol)} columns", flush=True)

# --- legend context for every gold column (the legend -> column relation) ------------------------------------------
L = ["LEGEND CONTEXT 2026-12-01: for every gold column, its header and caption, and what precedes each gold quote", ""]
for (p, cn), col in sorted(G.items()):
    P = paper(p)
    k, c = db.tk(cn)
    L += [f"== {p} {cn}  GT {col.get('traits_gt')}", f"   header: {P.header(k, c)!r}", f"   caption: {cr.caption_of(P, k)[:200]!r}"]
    seen = set()
    for code, e in col["codes"].items():
        for q, u, j in quote_units(P, e):
            if u["uid"] in seen:
                continue
            seen.add(u["uid"])
            row_head = ""
            if u["structure"] == "table row":
                hs = [x["flat"] for x in P.units if x["table"] == u["table"] and x["structure"] == "head cell"]
                row_head = f" | table {u['table']} head: {' / '.join(hs)[:160]}"
            L.append(f"   {code!r} {u['uid']} ({cr.where(u)}){row_head}: …{u['flat'][max(0, j - 300):j + len(q) + 60]}…")
        if not e.get("quotes"):
            L.append(f"   {code!r}: {e['status']}, no quote")
(HERE / "identity_context_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"legend context: {len(G)} columns")
