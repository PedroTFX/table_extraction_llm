"""codebook_verify2.py — 2026-12-12 scratch, READ-ONLY: revision of codebook_verify.py after its first run.
Changes, all general:
  * two row questions instead of one: QRV a row that prints a code for a VALUE of a trait with its meaning; QRC a row
    that explains a COLUMN / variable name (a data dictionary). Each in two orders; 'none' is an option only here.
  * the cell questions (code cell, meaning cell, variable) have no 'none' option: in run 1 'none' placed last pulled
    the answer (0.89-0.95 'none' in one order, a real cell in the other). Two orders that pick different real cells
    are both kept as alternatives.
  * a made-up bracket example ('Tree nesters (TN)') in the value question; note rows ('Abbreviations: ...') named.
  * the table and the row options shrink together so wide tables fit nimble's context.
Status per question: verified (both orders pick a row), not_definition (both say none on a table shown whole),
unresolved (otherwise; a sampled table never becomes not_definition).
usage: python codebook_verify2.py <CODEBOOK json> <legend gaps json> <verdicts json> <out prefix> [paper:table,...]
"""
import contextlib
import html
import io
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import column_tree as ct
import head_to_table as h2t

CB, GAP, VERD, OUTP = sys.argv[1:5]
CONTROLS = [(x.split(":")[0], int(x.split(":")[1])) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 else []
MODEL = "nimble:9b-q4-gpu"
TAG = re.compile(r"<[^>]+>")
SIZES = [(60, 50), (30, 30), (16, 20)]
BUDGET = 14000                                   # characters of table + row options


def cell(g, r, c):
    x = g.at(r, c)
    return re.sub(r"\s+", " ", str(x.text if x else "") or "").strip()


def rows_to_show(n, k):
    if n <= k:
        return list(range(n)), "full"
    head, mid, tail = k // 2, k // 4, k - k // 2 - k // 4
    m0 = max(head, n // 2 - mid // 2)
    rows = list(range(head)) + list(range(m0, m0 + mid)) + list(range(n - tail, n))
    return sorted(set(r for r in rows if 0 <= r < n)), "sampled"


def render(g, caption, size):
    k, w = SIZES[size]
    rows, how = rows_to_show(g.nrows, k)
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
        cs = [cell(g, r, c) for c in range(nc)]
        lines.append((f"r{r}: " + " | ".join((x[:w] + "…") if len(x) > w else x for x in cs))[:600])
        kept.append(r)
        prev = r
    return "\n".join(lines), kept, how


def row_opts(g, rows, w):
    o = {f"r{r}": (f"r{r}: " + " | ".join(x[:w] for x in (cell(g, r, c) for c in range(min(g.ncols, 30))) if x))[:110]
         for r in rows}
    return o


def ask(client, state_at, instr, crit):
    a = client.ask(state_at, {"q": {"type": "choice", "instructions": instr, "criteria": crit}}).get("q") or {}
    return a.get("choice"), {k: round(float(v or 0), 3) for k, v in (a.get("probabilities") or {}).items()}


def both(client, state_at, instr, crit):
    keys = list(crit)
    a1, p1 = ask(client, state_at, instr, {k: crit[k] for k in keys})
    a2, p2 = ask(client, state_at, instr, {k: crit[k] for k in reversed(keys)})
    return [a1, p1], [a2, p2]


QRV = ("Which row prints a code for a VALUE or CATEGORY of a trait (something an organism, sample or site is given, "
       "such as a habitat, a diet or a nesting type) TOGETHER WITH what that code means? The code and its meaning may "
       "share one cell (for example 'pl = polylectic', 'type 2 (small nest)' or 'Tree nesters (TN)'), sit in two cells "
       "of the row (for example 'R | riparian forest'), or be listed in a note row (for example 'Abbreviations: ...'). "
       "A row that only USES a code as the value of an organism, sample or site, without its meaning, does not count. "
       "A row that only explains what a column or variable name means does not count either.")
QRC = ("Which row explains what a COLUMN, FIELD or VARIABLE NAME of a data table or data file means (a data dictionary "
       "row, for example 'BL | body length in mm' or 'NestT = the nest type')? A row that only holds data does not "
       "count.")

cb = json.load(open(CB))
verd = json.load(open(VERD))
gap = json.load(open(GAP))["entries"]
lost = defaultdict(Counter)
for paper, code, meaning, why, kind, nrows, loss in gap:
    if why.startswith("2") and kind == "table cell":
        lost[paper][(code, meaning)] += nrows
todo = [(r["paper"], r["table"], "candidate", r.get("known_rows", 0)) for r in cb if r["final"] in ("key", "unsure")]
known_of = {(r["paper"], r["table"]): r.get("known_rows", 0) for r in cb}
have = {(a, b) for a, b, _, _ in todo}
todo += [(p, j, "control", known_of.get((p, j), 0)) for p, j in CONTROLS if (p, j) not in have]

client = ct.DecisionClient(MODEL, 1)
grids_cache, mds, out, t0 = {}, {}, [], time.time()
for p, j, why, known_rows in todo:
    if p not in grids_cache:
        with contextlib.redirect_stdout(io.StringIO()):
            grids_cache[p] = h2t.grids_of(p)
        mds[p] = (_paths.PAPERS / p / f"{p}_full.md").read_text(encoding="utf-8", errors="replace")
    g, md = grids_cache[p][j], mds[p]
    spans = [(m.start(), m.end()) for m in re.finditer(r"<table.*?</table>", md, flags=re.S | re.I)]
    before = TAG.sub(" ", md[max(0, spans[j][0] - 1500):spans[j][0]]) if j < len(spans) else ""
    caption = re.sub(r"\s+", " ", before.strip().split("\n\n")[-1] if before.strip() else "")
    s0 = 0                                           # one size for the table and its row options, so both match
    while s0 < len(SIZES) - 1:
        text, rows, _ = render(g, caption, s0)
        if len(text) + sum(len(v) for v in row_opts(g, rows, SIZES[s0][1]).values()) <= BUDGET:
            break
        s0 += 1
    focus = {}
    seen = {}

    def state_at(size, g=g, caption=caption, focus=focus, seen=seen, s0=s0):
        text, rows, how = render(g, caption, max(size, s0))
        seen.update(rows=rows, how=how, size=max(size, s0))
        extra = ""
        if focus.get("row") is not None:
            r = focus["row"]
            extra = f"\n\nLook at row r{r}: " + " | ".join(f"c{c} \"{cell(g, r, c)[:150]}\"" for c in range(g.ncols)
                                                          if cell(g, r, c))
        return "A table from a scientific paper about organisms and their traits.\n" + text + extra

    rec = {"paper": p, "table": j, "why": why, "nrows": g.nrows, "ncols": g.ncols, "known_rows": known_rows,
           "verdict": (verd.get(f"{p}|t{j}") or {}).get("v")}
    try:
        state_at(0)
        rec.update(shown=seen["how"], rows_shown=len(seen["rows"]), size=seen["size"])
        ropts = row_opts(g, seen["rows"], SIZES[seen["size"]][1])
        for qn, instr in (("value", QRV), ("column", QRC)):
            focus.clear()
            r1, r2 = both(client, state_at, instr, dict(ropts, none="none: no row shown does this"))
            picks = [x for x in dict.fromkeys([r1[0], r2[0]]) if x in ropts]
            if r1[0] in ropts and r2[0] in ropts:
                st = "verified"
            elif r1[0] == "none" and r2[0] == "none":
                st = "not_definition" if seen["how"] == "full" else "unresolved"
            else:
                st = "unresolved"
            q = {"status": st, "row_q": [r1, r2], "rows": []}
            for pk in (picks if st == "verified" else []):
                r = int(pk[1:])
                focus.clear()
                focus["row"] = r
                cells = {f"c{c}": f"c{c}: \"{cell(g, r, c)[:100]}\"" for c in range(g.ncols) if cell(g, r, c)}
                ev = {"row": r}
                what = ("the code of that value or category (the abbreviation, symbol, number or short label; if it is "
                        "written together with its meaning, that cell)") if qn == "value" else \
                       "the column or variable name that the row explains"
                c1, c2 = both(client, state_at, f"In row r{r}, which cell holds {what}?", cells)
                ev["code"] = sorted({int(a[1:]) for a, _ in (c1, c2) if a in cells})
                ev["code_q"] = [c1, c2]
                m_opts = dict(cells, same="the same cell as the code: the code and its meaning are written together")
                m1, m2 = both(client, state_at, f"In row r{r}, which cell prints what "
                                                f"{'that code' if qn == 'value' else 'that name'} means?", m_opts)
                ev["meaning"] = sorted({("same" if a == "same" else int(a[1:])) for a, _ in (m1, m2) if a in m_opts},
                                       key=str)
                ev["meaning_q"] = [m1, m2]
                if qn == "value":
                    hd = cell(g, 0, ev["code"][0]) if r != 0 and ev["code"] else ""
                    vopts = {k: v for k, v in cells.items()}
                    vopts.update(heading=f"the heading of the code's column{(': ' + chr(34) + hd[:80] + chr(34)) if hd else ''}",
                                 above="a row above this one (a group or section row) names it",
                                 caption="the text before the table names it")
                    v1, v2 = both(client, state_at, f"In row r{r}, which trait or variable does the code belong to: "
                                                    f"where is that variable named?", vopts)
                    ev["variable"] = sorted({a for a, _ in (v1, v2) if a in vopts})
                    ev["variable_q"] = [v1, v2]
                q["rows"].append(ev)
            rec[qn] = q
        rec["status"] = ("value" if rec["value"]["status"] == "verified" else
                         "column" if rec["column"]["status"] == "verified" else
                         "not_definition" if rec["value"]["status"] == rec["column"]["status"] == "not_definition"
                         else "unresolved")
    except RuntimeError as err:
        rec.update(status="error", error=str(err)[:200])
    if known_rows and rec.get("value", {}).get("status") == "verified":
        cols = {c for e in rec["value"]["rows"] for c in e["code"]}
        hit = 0
        for (code, meaning), n in lost[p].items():
            pat = re.compile(r"(?<![A-Za-z0-9.])" + re.escape(re.sub(r"\.0+$", "", code)) + r"(?![A-Za-z0-9])")
            if any(pat.search(cell(g, r, c)) for c in cols for r in range(g.nrows)):
                hit += n
        rec["lost_rows_in_code_col"] = hit
    out.append(rec)
    v = rec.get("value", {})
    ev0 = (v.get("rows") or [{}])[0]
    print(f"{p:22s} t{j:<3} {why:9s} {rec['status']:14s} hand={str(rec['verdict'])[:7]:7s} value={v.get('status')} "
          f"column={rec.get('column', {}).get('status')} row={ev0.get('row')} code={ev0.get('code')} "
          f"mean={ev0.get('meaning')} var={ev0.get('variable')}", flush=True)
json.dump(out, open(OUTP + ".json", "w"), ensure_ascii=False)

D, P_, N = "defines codes", "partly (notes / one block)", "does not"
L = [f"Grounded follow-up, revision 2 (nimble, two orders), {len(out)} tables, {time.time() - t0:.0f}s, "
     f"{client.calls} calls.", ""]
tab = Counter((r["why"], r["status"], {D: "D", P_: "P", N: "N"}.get(r["verdict"], "-")) for r in out)
L.append("status x hand verdict (value = a value codebook row verified; column = only a column-dictionary row)")
for why in ("candidate", "control"):
    for st in ("value", "column", "unresolved", "not_definition", "error"):
        row = [f"{x} {tab[(why, st, x)]}" for x in "DPN-" if tab[(why, st, x)]]
        if row:
            L.append(f"  {why:9s} {st:14s} " + ", ".join(row))
L.append("")
L.append("KNOWN TABLES")
for r in out:
    if r["known_rows"]:
        L.append(f"  {r['paper']} t{r['table']} ({r['why']}): {r['status']}; lost rows {r['known_rows']}, of which in a "
                 f"picked code column {r.get('lost_rows_in_code_col', 0)}")
L.append("")
for r in out:
    parts = []
    for qn in ("value", "column"):
        q = r.get(qn)
        if q:
            parts.append(f"{qn} {q['status']}: " + "; ".join(
                f"r{e['row']} code {e['code']} meaning {e['meaning']}" + (f" var {e['variable']}" if 'variable' in e else "")
                for e in q["rows"]))
    L.append(f"{r['paper']:22s} t{r['table']:<3} {r['why']:9s} {r['status']:14s} hand={r['verdict']} | " + " | ".join(parts))
open(OUTP + ".txt", "w").write("\n".join(L) + "\n")
print("\n".join(L[:24]))

page = ["<!DOCTYPE html><html><head><meta charset=utf-8><title>Codebook verify 2</title><style>"
        "body{font:13px system-ui;margin:20px;max-width:1400px} .t{border-collapse:collapse;font-size:11px}"
        ".t td,.t th{border:1px solid #ccc;padding:2px 4px;vertical-align:top;max-width:240px}"
        ".code{background:#b9e6b9}.mean{background:#bcd7f5}.both{background:linear-gradient(90deg,#b9e6b9,#bcd7f5)}"
        ".ev th{background:#ffe08a} .evc th{background:#e6c8f5}"
        "section{margin:18px 0;border-top:2px solid #888;padding-top:6px;overflow-x:auto}</style></head><body>"
        "<h1>Grounded follow-up, revision 2: evidence nimble pointed at</h1>"
        f"<p>{html.escape(L[0])} Yellow row number = value-code evidence row, purple = column-dictionary row; green = "
        "code cell, blue = meaning cell.</p>"]
for r in out:
    g = grids_cache[r["paper"]][r["table"]]
    evv = {e["row"]: e for e in r.get("value", {}).get("rows", [])}
    evc = {e["row"]: e for e in r.get("column", {}).get("rows", [])}
    rows, _ = rows_to_show(g.nrows, SIZES[0][0])
    t = ["<table class=t><tr><th></th>" + "".join(f"<th>c{c}</th>" for c in range(g.ncols)) + "</tr>"]
    prev = None
    for rr in rows:
        if prev is not None and rr != prev + 1:
            t.append(f"<tr><td colspan={g.ncols + 1}>…</td></tr>")
        e = evv.get(rr) or evc.get(rr) or {}
        tds = []
        for c in range(g.ncols):
            isc = c in e.get("code", [])
            ism = c in e.get("meaning", []) or (isc and "same" in e.get("meaning", []))
            cl = "both" if isc and ism else "code" if isc else "mean" if ism else ""
            tds.append(f"<td class='{cl}'>{html.escape(cell(g, rr, c)[:90])}</td>")
        cls = "ev" if rr in evv else "evc" if rr in evc else ""
        t.append(f"<tr class='{cls}'><th>r{rr}</th>" + "".join(tds) + "</tr>")
        prev = rr
    info = " · ".join(f"{qn}: {r.get(qn, {}).get('status')} (rows {[x[0] for x in r.get(qn, {}).get('row_q', [])]})"
                      for qn in ("value", "column"))
    page.append(f"<section><h3>{r['paper']} t{r['table']} — {r['why']} — <b>{r['status']}</b> — hand verdict: "
                f"{r['verdict']}{' — KNOWN ' + str(r['known_rows']) if r['known_rows'] else ''}</h3>"
                f"<p>{html.escape(info)}</p>{''.join(t)}</table></section>")
open(OUTP + "_PAGE.html", "w").write("\n".join(page) + "</body></html>")
print("->", OUTP + "_PAGE.html")
