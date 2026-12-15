"""codebook_verify.py — 2026-12-12 scratch, READ-ONLY (no inventory, decoder or src change): second, grounded question on
the tables nimble's codebook question accepted (codebook_tables.py candidates), plus control tables given on the line.

Per table, nimble must point at evidence, never write text:
  QR  which shown row prints a code together with its meaning (rows as options, plus none)      two orders
  QC  in that row, which cell holds the code (cells as options, plus none)                       two orders
  QM  which cell holds its meaning (other cells, 'same cell as the code', none)                 two orders
  QK  what the code stands for: trait value / column name / figure symbol / statistic / other    two orders
  QV  where the variable it belongs to is named: a cell of the row, the column heading, a row
      above, the text before the table, not named                                                 two orders
Two orders disagreeing = unresolved for that question. When the two row picks differ, both rows are followed.
Table status: verified (a row whose code and meaning cells agree in both orders), not_definition (both orders say no
row, on a table shown whole; or both say the picked row has no code), unresolved (anything else; a sampled table that
shows no row is unresolved, never a rejection). Code checks only that the picked cells exist and differ.
usage (remote, cwd tree_extraction/src/v24):
  python codebook_verify.py <CODEBOOK json> <legend gaps json> <verdicts json> <out prefix> [paper:table,...controls]
"""
import contextlib
import html
import io
import json
import re
import sys
import time
from collections import Counter, defaultdict

import os
sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import column_tree as ct
import head_to_table as h2t

CB, GAP, VERD, OUTP = sys.argv[1:5]
CONTROLS = [(x.split(":")[0], int(x.split(":")[1])) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 else []
MODEL = "nimble:9b-q4-gpu"
TAG = re.compile(r"<[^>]+>")
SIZES = [(80, 60), (40, 40), (20, 24)]          # rows shown, characters per cell, for state size 0 .. 2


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
        lines.append((f"r{r}: " + " | ".join((x[:w] + "…") if len(x) > w else x for x in cs))[:1200])
        kept.append(r)
        prev = r
        if sum(len(x) for x in lines) > 12000:
            lines.append("  … (more rows not shown)")
            how = "sampled"
            break
    return "\n".join(lines), kept, how


def ask(client, state_at, instr, crit):
    a = client.ask(state_at, {"q": {"type": "choice", "instructions": instr, "criteria": crit}}).get("q") or {}
    return a.get("choice"), {k: round(float(v or 0), 3) for k, v in (a.get("probabilities") or {}).items()}


def both(client, state_at, instr, crit):
    """the question in the listed order and reversed; returns (agreed answer or None, [a1, p1], [a2, p2])"""
    keys = list(crit)
    a1, p1 = ask(client, state_at, instr, {k: crit[k] for k in keys})
    a2, p2 = ask(client, state_at, instr, {k: crit[k] for k in reversed(keys)})
    return (a1 if a1 == a2 else None), [a1, p1], [a2, p2]


QR = ("Which row prints a code (an abbreviation, symbol, number or short label) TOGETHER WITH what it means? The code "
      "and its meaning may share one cell (for example 'pl = polylectic' or 'type 2 (small nest)') or sit in two cells "
      "of the row (for example 'R | riparian forest'). A row that only USES a code as a value for an organism, sample "
      "or site, without printing its meaning, does not count. If several rows do, pick any one of them.")
QK = {"value": "a value, state or category an organism (or sample) can have for a trait or variable, e.g. 'G = nests "
               "in the ground'",
      "column": "the name of a column, field or variable of a data table or data file, e.g. 'BL = body length in mm'",
      "figure": "a colour, symbol, line or area in a figure or map",
      "statistic": "a statistical term, test, model, index or environmental predictor",
      "other": "something else: a site, plot, country, species, reference or period"}

cb = json.load(open(CB))
verd = json.load(open(VERD))
gap = json.load(open(GAP))["entries"]
lost = defaultdict(Counter)
for paper, code, meaning, why, kind, nrows, loss in gap:
    if why.startswith("2") and kind == "table cell":
        lost[paper][(code, meaning)] += nrows
todo = [(r["paper"], r["table"], "candidate", r.get("known_rows", 0)) for r in cb if r["final"] in ("key", "unsure")]
known_of = {(r["paper"], r["table"]): r.get("known_rows", 0) for r in cb}
todo += [(p, j, "control", known_of.get((p, j), 0)) for p, j in CONTROLS if (p, j) not in {(a, b) for a, b, _, _ in todo}]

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
    seen, focus = {}, {}

    def state_at(size, g=g, caption=caption, seen=seen, focus=focus):
        text, rows, how = render(g, caption, size)
        seen.update(size=size, rows=rows, how=how)
        extra = ""
        if focus.get("row") is not None:
            r = focus["row"]
            extra = (f"\n\nLook at row r{r}: " + " | ".join(f"c{c} \"{cell(g, r, c)[:150]}\"" for c in range(g.ncols)
                                                           if cell(g, r, c)))
            if focus.get("code") is not None:
                extra += f"\nThe code is in cell c{focus['code']}: \"{cell(g, r, focus['code'])[:150]}\""
        return "A table from a scientific paper about organisms and their traits.\n" + text + extra

    rec = {"paper": p, "table": j, "why": why, "nrows": g.nrows, "ncols": g.ncols, "known_rows": known_rows,
           "verdict": (verd.get(f"{p}|t{j}") or {}).get("v"), "rows": []}
    try:
        state_at(0)
        shown = seen["rows"]
        ropts = {f"r{r}": (f"r{r}: " + " | ".join(x[:40] for x in (cell(g, r, c) for c in range(min(g.ncols, 30))) if x))[:150]
                 for r in shown}
        ropts["none"] = "none: no row shown prints a code together with its meaning"
        ra, r1, r2 = both(client, state_at, QR, ropts)
        rec.update(shown=seen["how"], rows_shown=len(shown), row_q=[r1, r2])
        picks = [x for x in dict.fromkeys([r1[0], r2[0]]) if x and x != "none" and x in ropts]
        if not picks:
            rec["status"] = "not_definition" if (ra == "none" and seen["how"] == "full") else "unresolved"
        elif r1[0] == "none" or r2[0] == "none":
            rec["status"] = "unresolved"
        for pk in picks if rec.get("status") is None else []:
            r = int(pk[1:])
            focus.clear()
            focus["row"] = r
            cells = {f"c{c}": f"c{c}: \"{cell(g, r, c)[:100]}\"" for c in range(g.ncols) if cell(g, r, c)}
            ev = {"row": r}
            ca, c1, c2 = both(client, state_at, f"In row r{r}, which cell holds the code (the abbreviation, symbol, "
                                                f"number or short label whose meaning the table prints)?",
                              dict(cells, none="none: this row prints no code with a meaning after all"))
            ev["code_q"] = [c1, c2]
            if ca is None or ca == "none":
                ev["status"] = "no_code" if ca == "none" else "unresolved"
                rec["rows"].append(ev)
                continue
            focus["code"] = int(ca[1:])
            mopts = {k: v for k, v in cells.items() if k != ca}
            mopts["same"] = "the code's own cell: the code and its meaning are written together there"
            mopts["none"] = "no cell of this row prints the meaning"
            ma, m1, m2 = both(client, state_at, f"In row r{r}, which cell prints what the code in c{focus['code']} "
                                                f"means?", mopts)
            ev.update(code=focus["code"], meaning_q=[m1, m2])
            if ma is None or ma == "none":
                ev["status"] = "no_meaning" if ma == "none" else "unresolved"
                rec["rows"].append(ev)
                continue
            ev["meaning"] = focus["code"] if ma == "same" else int(ma[1:])
            ok = (0 <= ev["meaning"] < g.ncols and cell(g, r, ev["code"]) and cell(g, r, ev["meaning"])
                  and (ma == "same" or ev["meaning"] != ev["code"]))
            ev["status"] = "verified" if ok else "bad_cells"
            ka, k1, k2 = both(client, state_at, f"What does the code in c{focus['code']} of row r{r} stand for?", QK)
            ev.update(kind=ka or "unsure", kind_q=[k1, k2])
            hd = cell(g, 0, ev["code"]) if r != 0 else ""
            vopts = {k: v for k, v in cells.items() if k not in (f"c{ev['code']}", f"c{ev['meaning']}")}
            vopts.update(heading=f"the heading of the code's column{(': ' + chr(34) + hd[:80] + chr(34)) if hd else ''}",
                         above="a row above this one (a group or section row) names it",
                         caption="the text before the table names it",
                         none="the variable is not named")
            va, v1, v2 = both(client, state_at, f"Which variable or trait does the code in c{focus['code']} of row "
                                                f"r{r} belong to: where is that variable named?", vopts)
            ev.update(variable=va or "unsure", variable_q=[v1, v2])
            rec["rows"].append(ev)
        if rec.get("status") is None:
            sts = [e["status"] for e in rec["rows"]]
            rec["status"] = ("verified" if "verified" in sts else
                             "not_definition" if sts and all(s == "no_code" for s in sts) else "unresolved")
    except RuntimeError as err:
        rec.update(status="error", error=str(err)[:200])
    # lost legend entries whose code sits in the picked code column (or inside a same-cell definition)
    if known_rows and rec["status"] == "verified":
        cols = {e["code"] for e in rec["rows"] if e.get("status") == "verified"}
        hit = 0
        for (code, meaning), n in lost[p].items():
            pat = re.compile(r"(?<![A-Za-z0-9.])" + re.escape(re.sub(r"\.0+$", "", code)) + r"(?![A-Za-z0-9])")
            if any(pat.search(cell(g, r, c)) for c in cols for r in range(g.nrows)):
                hit += n
        rec["lost_rows_in_code_col"] = hit
    out.append(rec)
    ev0 = next((e for e in rec["rows"] if e.get("status") == "verified"), rec["rows"][0] if rec["rows"] else {})
    print(f"{p:22s} t{j:<3} {why:9s} {rec['status']:14s} verdict={rec['verdict']} row={ev0.get('row')} "
          f"code=c{ev0.get('code')} mean=c{ev0.get('meaning')} kind={ev0.get('kind')} var={ev0.get('variable')}",
          flush=True)
json.dump(out, open(OUTP + ".json", "w"), ensure_ascii=False)

# ---------------------------------------------------------------- summary against the hand verdicts
D, P_, N = "defines codes", "partly (notes / one block)", "does not"
L = [f"Grounded follow-up (nimble, every question in two option orders), {len(out)} tables, {time.time() - t0:.0f}s, "
     f"{client.calls} calls.", ""]
tab = Counter((r["why"], r["status"], {D: "D", P_: "P", N: "N"}.get(r["verdict"], "-")) for r in out)
L.append("status x hand verdict (D defines codes, P partly, N does not)")
for why in ("candidate", "control"):
    for st in ("verified", "unresolved", "not_definition", "error"):
        row = [f"{v} {tab[(why, st, v)]}" for v in "DPN-" if tab[(why, st, v)]]
        if row:
            L.append(f"  {why:9s} {st:14s} " + ", ".join(row))
L.append("")
L.append("kind of the verified evidence rows: " + ", ".join(
    f"{k} {v}" for k, v in Counter(e.get("kind") for r in out for e in r["rows"] if e.get("status") == "verified").most_common()))
L.append("")
L.append("KNOWN TABLES")
for r in out:
    if r["known_rows"]:
        L.append(f"  {r['paper']} t{r['table']} ({r['why']}): {r['status']}; lost rows {r['known_rows']}, of which in the "
                 f"picked code column {r.get('lost_rows_in_code_col', 0)}")
L.append("")
for r in out:
    evs = "; ".join(f"r{e['row']} {e.get('status')} code c{e.get('code')} meaning c{e.get('meaning')} kind "
                    f"{e.get('kind')} variable {e.get('variable')}" for e in r["rows"])
    L.append(f"{r['paper']:22s} t{r['table']:<3} {r['why']:9s} {r['status']:14s} hand={r['verdict']} | {evs}")
open(OUTP + ".txt", "w").write("\n".join(L) + "\n")
print("\n".join(L[:30]))

# ---------------------------------------------------------------- page: evidence cells coloured
page = ["<!DOCTYPE html><html><head><meta charset=utf-8><title>Codebook verify</title><style>"
        "body{font:13px system-ui;margin:20px;max-width:1400px} .t{border-collapse:collapse;font-size:11px}"
        ".t td,.t th{border:1px solid #ccc;padding:2px 4px;vertical-align:top;max-width:240px}"
        ".code{background:#b9e6b9}.mean{background:#bcd7f5}.both{background:linear-gradient(90deg,#b9e6b9,#bcd7f5)}"
        ".ev th{background:#ffe08a} section{margin:18px 0;border-top:2px solid #888;padding-top:6px;overflow-x:auto}"
        "</style></head><body><h1>Grounded follow-up: evidence nimble pointed at</h1>"
        f"<p>{html.escape(L[0])} Green = code cell, blue = meaning cell, yellow row number = evidence row.</p>"]
for r in out:
    g = grids_cache[r["paper"]][r["table"]]
    ev = {e["row"]: e for e in r["rows"]}
    rows, _ = rows_to_show(g.nrows, SIZES[0][0])
    t = ["<table class=t><tr><th></th>" + "".join(f"<th>c{c}</th>" for c in range(g.ncols)) + "</tr>"]
    prev = None
    for rr in rows:
        if prev is not None and rr != prev + 1:
            t.append(f"<tr><td colspan={g.ncols + 1}>…</td></tr>")
        e = ev.get(rr, {})
        tds = []
        for c in range(g.ncols):
            cl = ("both" if e.get("code") == c and e.get("meaning") == c else "code" if e.get("code") == c else
                  "mean" if e.get("meaning") == c else "")
            tds.append(f"<td class='{cl}'>{html.escape(cell(g, rr, c)[:90])}</td>")
        t.append(f"<tr class='{'ev' if e else ''}'><th>r{rr}</th>" + "".join(tds) + "</tr>")
        prev = rr
    evs = "<br>".join(html.escape(f"r{e['row']}: {e.get('status')}, kind {e.get('kind')}, variable {e.get('variable')}"
                                  f" | code q {e.get('code_q')} | meaning q {e.get('meaning_q')}") for e in r["rows"])
    page.append(f"<section><h3>{r['paper']} t{r['table']} — {r['why']} — <b>{r['status']}</b> — hand verdict: "
                f"{r['verdict']}{' — KNOWN ' + str(r['known_rows']) if r['known_rows'] else ''}</h3>"
                f"<p>row question: {html.escape(str(r.get('row_q')))}</p><p>{evs}</p>{''.join(t)}</table></section>")
open(OUTP + "_PAGE.html", "w").write("\n".join(page) + "</body></html>")
print("->", OUTP + "_PAGE.html")
