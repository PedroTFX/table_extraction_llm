"""Legend -> column evidence, 2026-12-01 (no model, no judgement): for every gold column with printed meanings, where
the paper prints words that name the column's variable next to its legend. For each unit holding a gold quote:
  - the header's informative words (decode_bench / legend_coverage's informative());
  - which of them are printed in the legend's own clause (from the last sentence end or ';' before the quote), in
    the rest of the unit, in the three units before it (a heading split off), in the caption of the legend's table,
    or in the first cell of the legend's table row;
  - the 160 characters before the quote.
The by-eye annotation (gold_2026-12-01.json, 'identity') is made from this file.

    PYTHONPATH=. ../../../.venv/bin/python ../../output/decoding_bench/identity_gather_2026-12-01.py
-> identity_evidence_2026-12-01.txt
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import column_reader as cr
import decode_bench as db
import full_run_v24 as fr
import legend_coverage as lc

HERE = Path(__file__).resolve().parent
head = fr.head_runs()
G = [c for c in db.gold() if c["column"] and any(e["status"] in ("defined", "abbreviation") for e in c["codes"].values())]
cache = {}
L = ["LEGEND -> COLUMN EVIDENCE 2026-12-01: header words printed near each legend (no judgement)", ""]
for col in G:
    p, cn = col["paper"], col["column"]
    if (p, cn) in cr.SKIP:
        continue
    if p not in cache:
        cache[p] = db.Paper(p, head)
    P = cache[p]
    k, c = db.tk(cn)
    header = P.header(k, c)
    name = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", " ", header.split(" / ")[-1]) if header else ""
    words = sorted(lc.informative(name) | lc.informative(header or ""))
    L += [f"== {p} {cn}  header {header!r}  GT {col.get('traits_gt')}", f"   header words: {words}"]
    seen = set()
    for code, e in col["codes"].items():
        if e["status"] not in ("defined", "abbreviation"):
            continue
        for q in e.get("quotes") or []:
            for i, u in enumerate(P.units):
                j = db.key(u["flat"]).find(db.key(q))
                if j < 0 or (u["uid"], q[:20]) in seen or u["uid"] in {s for s, _ in seen}:
                    continue
                seen.add((u["uid"], q[:20]))
                n, pos = 0, 0
                for pos, ch in enumerate(u["flat"]):
                    if n == j:
                        break
                    n += not ch.isspace()
                before = u["flat"][:pos]
                cl = re.split(r"[.;]\s", before)[-1]
                prev = " ".join(x["flat"] for x in P.units[max(0, i - 3):i] if x["structure"] != "table row")
                cap = cr.caption_of(P, u["table"]) if u["table"] is not None else ""
                first = u["flat"].split(" | ")[0] if u["structure"] == "table row" else ""
                hit = lambda t: sorted(w for w in words if w in lc.informative(t))
                L.append(f"   {code!r} {u['uid']} ({cr.where(u)}): clause {hit(cl)} | unit {hit(u['flat'])} | 3 units before "
                         f"{hit(prev)} | table caption {hit(cap)} | row's first cell {hit(first)}")
                L.append(f"       …{before[-160:]}[{q[:50]}]")
    L.append("")
(HERE / "identity_evidence_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print(len(G), "columns")
