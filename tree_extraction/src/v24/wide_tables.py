"""
wide_tables.py — which tables wider than 4 columns the legend inventory also cuts into passages (2026-12-12).
OFF by default: legend_inventory uses it only when TREE_WIDE_TABLES=1.

Why: legend_inventory.units() cuts only tables of up to 4 columns, so code meanings printed in wider tables
(Kratschmer t8, Tonelli t5, Vidal t16/t17, Guareschi t2) never reach the reader; on the 80 tuning papers that is
0.0068 mean F1 of misses. Cutting every wide table multiplies the reader's input 5-14x. So nimble decides, per
table, with two questions, each asked in two option orders (output/eval_split/miss_sources_2026-12-11/
codebook_tables/README.md):
  QD   does the table itself print what a code means? (yes / no)
  QRV  which shown row prints a code for a value of a trait together with its meaning? (rows, or none)
A table passes when QD says yes in either order (yes in both, or the orders disagree) OR QRV picks a row in both
orders. Neither question vetoes the other: each misses real tables the other finds (QD misses Vidal t17 and
Guareschi t2, QRV misses Cajaiba's 'Name (CODE)' table). On the tuning papers 75 of 718 tables pass. The rule is
wide on purpose: it is meant for a reader that writes (almost) nothing from a table that defines nothing — Bonsai
kept about 10 entries from 39 such tables, gemma about 172 — so with gemma it lets wrong entries in.
Nimble only decides; it writes no entries and its row picks are not used (its cell roles were unreliable).
"""

from __future__ import annotations

import re

import _paths
import column_tree as ct

MODEL = "nimble:9b-q4-gpu"
TAG = re.compile(r"<[^>]+>")
QD_SIZES = [(40, 60), (24, 40), (14, 24)]        # rows shown, characters per cell, for state size 0 .. 2
QRV_SIZES = [(60, 50), (30, 30), (16, 20)]
QRV_BUDGET = 14000                               # characters of table + row options
QD = ("Does this table itself say what some code, abbreviation, symbol, number or short label MEANS? Answer yes only "
      "if a cell, a row or the table's notes print the meaning of a code, for example 'x = present', 'R | riparian "
      "forest' or 'type 2 (small nest)'. A table that only USES codes or categories as values for organisms, samples "
      "or sites, without saying what they mean, is no.")
QD_OPTS = {"yes": "yes: the table prints what at least one code or label means",
           "no": "no: the table only uses codes or categories, or has none"}
QRV = ("Which row prints a code for a VALUE or CATEGORY of a trait (something an organism, sample or site is given, "
       "such as a habitat, a diet or a nesting type) TOGETHER WITH what that code means? The code and its meaning may "
       "share one cell (for example 'pl = polylectic', 'type 2 (small nest)' or 'Tree nesters (TN)'), sit in two cells "
       "of the row (for example 'R | riparian forest'), or be listed in a note row (for example 'Abbreviations: ...'). "
       "A row that only USES a code as the value of an organism, sample or site, without its meaning, does not count. "
       "A row that only explains what a column or variable name means does not count either.")


def _cell(g, r, c):
    x = g.at(r, c)
    return re.sub(r"\s+", " ", str(x.text if x else "") or "").strip()


def _rows_to_show(n, k):
    if n <= k:
        return list(range(n)), "full"
    head, mid, tail = k // 2, k // 4, k - k // 2 - k // 4
    m0 = max(head, n // 2 - mid // 2)
    rows = list(range(head)) + list(range(m0, m0 + mid)) + list(range(n - tail, n))
    return sorted(set(r for r in rows if 0 <= r < n)), "sampled"


def _render(g, caption, k, w, row_cap, char_cap=None):
    rows, how = _rows_to_show(g.nrows, k)
    nc = min(g.ncols, 30)
    lines = [f"Text just before the table: \"{caption[-300:]}\"" if caption else "No text before the table.",
             f"The table has {g.nrows} rows and {g.ncols} columns"
             + ("; all rows are shown" if how == "full" else f"; {len(rows)} rows are shown (row numbers kept)")
             + (f"; only the first {nc} columns are shown." if nc < g.ncols else "."),
             "Columns: " + " | ".join(f"c{c}" for c in range(nc))]
    prev, kept = None, []
    for r in rows:
        if prev is not None and r != prev + 1:
            lines.append("  …")
        cs = [_cell(g, r, c) for c in range(nc)]
        lines.append((f"r{r}: " + " | ".join((x[:w] + "…") if len(x) > w else x for x in cs))[:row_cap])
        kept.append(r)
        prev = r
        if char_cap and sum(len(x) for x in lines) > char_cap:
            lines.append("  … (more rows not shown)")
            how = "sampled"
            break
    return "\n".join(lines), kept, how


def _row_opts(g, rows, w):
    return {f"r{r}": (f"r{r}: " + " | ".join(x[:w] for x in (_cell(g, r, c) for c in range(min(g.ncols, 30))) if x))[:110]
            for r in rows}


def _ask(client, state_at, instr, crit):
    a = client.ask(state_at, {"q": {"type": "choice", "instructions": instr, "criteria": crit}}).get("q") or {}
    return a.get("choice"), {k: round(float(v or 0), 3) for k, v in (a.get("probabilities") or {}).items()}


def _both(client, state_at, instr, crit):
    keys = list(crit)
    return (_ask(client, state_at, instr, {k: crit[k] for k in keys}),
            _ask(client, state_at, instr, {k: crit[k] for k in reversed(keys)}))


def caption_of(md, j):
    """The paragraph just before the paper's j-th <table> (tags removed)."""
    spans = [m.start() for m in re.finditer(r"<table", md, flags=re.I)]
    if j >= len(spans):
        return ""
    before = TAG.sub(" ", md[max(0, spans[j] - 1500):spans[j]]).strip()
    return re.sub(r"\s+", " ", before.split("\n\n")[-1]) if before else ""


def decide(client, g, caption):
    """{'pass', 'qd': [[answer, probs], [answer, probs]], 'qrv': [...], 'shown'} for one table."""
    def qd_state(size):
        k, w = QD_SIZES[size]
        return "A table from a scientific paper about organisms and their traits.\n" + _render(g, caption, k, w, 1200,
                                                                                               12000)[0]
    s0 = 0
    while s0 < len(QRV_SIZES) - 1:
        text, rows, _ = _render(g, caption, *QRV_SIZES[s0], 600)
        if len(text) + sum(len(v) for v in _row_opts(g, rows, QRV_SIZES[s0][1]).values()) <= QRV_BUDGET:
            break
        s0 += 1
    seen = {}

    def qrv_state(size):
        s = max(size, s0)
        text, rows, how = _render(g, caption, *QRV_SIZES[s], 600)
        seen.update(rows=rows, how=how, size=s)
        return "A table from a scientific paper about organisms and their traits.\n" + text

    try:
        d1, d2 = _both(client, qd_state, QD, QD_OPTS)
        qrv_state(0)
        ro = _row_opts(g, seen["rows"], QRV_SIZES[seen["size"]][1])
        r1, r2 = _both(client, qrv_state, QRV, dict(ro, none="none: no row shown does this"))
    except RuntimeError as err:                   # prompt too long even when smallest: the table is not cut
        return {"pass": False, "error": str(err)[:200]}
    qd_yes = "yes" in (d1[0], d2[0])
    qrv_row = r1[0] in ro and r2[0] in ro
    return {"pass": bool(qd_yes or qrv_row), "qd": [list(d1), list(d2)], "qrv": [list(r1), list(r2)],
            "shown": seen.get("how")}


def gate(paper, grids, min_cols=5):
    """{table index: decision} for every table with at least min_cols columns; nimble is unloaded afterwards."""
    md = (_paths.PAPERS / paper / f"{paper}_full.md").read_text(encoding="utf-8", errors="replace")
    client, out = None, {}
    for j, g in grids.items():
        if g.ncols < min_cols or g.nrows == 0:
            continue
        client = client or ct.DecisionClient(MODEL, 1)
        out[j] = decide(client, g, caption_of(md, j))
    if client is not None:
        import decoder as v1
        v1.unload(MODEL)
    return out
