"""legend_unit_probe.py — 2026-12-12 scratch, NO MODEL: why the printed legend entries behind the legend-list misses never
became an inventory unit (legend_gap_check step 2), and what two code-only changes would capture:
  A  tables of any width as units (today: only tables with <= 4 columns, plus one-cell footnote rows)
  B  dk.SAFE_TAGS (tag strip removes markup only; today the old '<[^>]+>' strip deletes text from a '<' to the next '>')
For each lost entry: where it is printed (table index, its columns and rows, whether the head reader read it as a data
table), and whether it is in a unit under today's cut, under A, under B, under A+B. Also the cost: units and characters
the inventory would gain (gemma reads every unit once per paper).
usage (remote, cwd tree_extraction/src/v24): python legend_unit_probe.py <legend gap json> <out.txt>
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import decode_key as dk
import header_tree as ht
import header_tree_bench as hb
import legend_inventory as li
import full_run_v24 as frv

GAP, OUT = sys.argv[1], sys.argv[2]
gap = json.load(open(GAP))
TAG = re.compile(r"<[^>]+>")


def mtokens(m):
    return [w.lower() for w in re.findall(r"[A-Za-z]{3,}|\d+", str(m or ""))][:8]


def covers(win, toks):
    w = win.lower()
    return bool(toks) and sum(1 for t in toks if t in w) >= max(1, round(0.7 * len(toks)))


def code_forms(code):
    c = str(code or "").strip()
    out = [c]
    c2 = re.sub(r"\[\d+\]|\^\S*|[*†‡§¶]+$", "", c).strip()
    if c2 and c2 not in out:
        out.append(c2)
    if re.fullmatch(r"-?\d+\.0+", c2):
        out.append(c2.split(".")[0])
    return [x for x in out if x]


def in_text(text, code, meaning):
    toks = mtokens(meaning)
    for c in code_forms(code):
        for mm in re.finditer(r"(?<![A-Za-z0-9.])" + re.escape(c) + r"(?![A-Za-z0-9])", text, flags=re.I):
            after = re.sub(r"\s+", " ", TAG.sub(" ", text[mm.end():mm.end() + 400]))[:max(70, 12 * len(toks))]
            before = re.sub(r"\s+", " ", TAG.sub(" ", text[max(0, mm.start() - 400):mm.start()]))[-90:] \
                if text[max(0, mm.start() - 1):mm.start()] == "(" else ""
            if covers(after, toks) or (before and covers(before, toks)):
                return mm.start()
    return None


def units_variant(paper, wide, safe):
    """li.units with every table cut into units (wide) and / or the safe tag strip (safe)."""
    was_safe = dk.SAFE_TAGS
    dk.SAFE_TAGS = safe
    try:
        us = li.units(paper)
        if wide:
            have = {u["text"] for u in us}
            for j, h in enumerate(hb.html_tables(paper)):
                g = ht.grid_from_html(h)
                if g.ncols <= 4:
                    continue                                    # already cut by li.units
                lines = []
                for r in range(g.nrows):
                    cells = [" ".join(str(g.at(r, c).text).split()) for c in range(g.ncols)
                             if g.at(r, c) and (g.at(r, c).r, g.at(r, c).c) == (r, c)
                             and str(g.at(r, c).text or "").strip()]
                    if cells:
                        lines.append(" | ".join(cells))
                for i in range(0, len(lines), li.TABLE_LINES):
                    t = "\n".join(lines[i:i + li.TABLE_LINES])
                    if t not in have:
                        us.append({"id": f"w{j}.{i}", "kind": f"wide table {j}", "text": t})
        return us
    finally:
        dk.SAFE_TAGS = was_safe


head = frv.head_runs()
entries = gap["entries"]                      # [paper, code, meaning, step, kind, rows, loss]
by_paper = defaultdict(list)
for e in entries:
    if e[3].startswith("2"):
        by_paper[e[0]].append(e)
res, rows_, loss_, exs = Counter(), Counter(), Counter(), defaultdict(list)
cost = {}
for p, es in by_paper.items():
    md = (_paths.PAPERS / p / f"{p}_full.md").read_text(encoding="utf-8", errors="replace")
    spans = [(m.start(), m.end()) for m in re.finditer(r"<table.*?</table>", md, flags=re.S | re.I)]
    grids = [ht.grid_from_html(h) for h in hb.html_tables(p)]
    built = {e["table"] for e in head.get(p, [])}
    V = {(w, s): units_variant(p, w, s) for w in (False, True) for s in (False, True)}
    cost[p] = {k: (len(v), sum(len(u["text"]) for u in v)) for k, v in V.items()}
    for (paper, code, meaning, step, kind, nrows, loss) in es:
        pos = in_text(md, code, meaning)
        where = "not found again"
        if pos is not None:
            j = next((i for i, (s, e_) in enumerate(spans) if s <= pos < e_), None)
            if j is not None:
                g = grids[j]
                where = (f"table {j} ({g.ncols} cols x {g.nrows} rows, "
                         f"{'read as a data table' if j in built else 'not a data table for the head reader'})")
            else:
                where = "text"
        got = {k: any(in_text(u["text"], code, meaning) is not None for u in v) for k, v in V.items()}
        tag = ("today" if got[(False, False)] else "A wide tables" if got[(True, False)] else
               "B safe tags" if got[(False, True)] else "A+B" if got[(True, True)] else "neither")
        reason = (f"{kind}: " + ("table wider than 4 columns" if kind == "table cell" and "table" in where
                                 and int(re.search(r"\((\d+) cols", where).group(1)) > 4 else
                                 "table of <= 4 columns" if "table" in where else "text"))
        key = f"{reason} | captured by: {tag}"
        res[key] += 1
        rows_[key] += nrows
        loss_[key] += loss
        if len(exs[key]) < 6:
            exs[key].append((paper, code, meaning[:40], where))

L = ["Why printed legend entries never became an inventory unit (legend_gap_check step 2), gemma e2e run 2026-12-11.",
     "A = cut tables of any width into units (today <= 4 columns); B = dk.SAFE_TAGS (markup-only tag strip).", "",
     f"{'reason | first variant that captures it':80s} {'entries':>8} {'rows':>6} {'loss':>7}"]
for k in sorted(res):
    L.append(f"{k:80s} {res[k]:>8} {rows_[k]:>6} {loss_[k]:>7.4f}")
    for e in exs[k]:
        L.append(f"      e.g. {e[0]}: {e[1]!r} = {e[2]!r} — {e[3]}")
L += ["", "COST: units and characters per paper (today -> A, B, A+B); gemma reads every unit once per paper"]
tot = Counter()
for p, c in sorted(cost.items()):
    L.append(f"  {p:22s} " + "  ".join(f"{('today' if k == (False, False) else 'A' if k == (True, False) else 'B' if k == (False, True) else 'A+B')}"
                                       f" {v[0]} u / {v[1]:,} ch" for k, v in c.items()))
open(OUT, "w").write("\n".join(L) + "\n")
print("\n".join(L))
