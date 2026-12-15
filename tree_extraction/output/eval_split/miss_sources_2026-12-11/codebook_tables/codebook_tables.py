"""codebook_tables.py — 2026-12-12 scratch, READ-ONLY (no inventory, decoder or src change): does nimble recognise the
tables that define codes (a key / codebook), on every table of the tuning papers?

Per table, one closed question (QT) in two option orders; the two answers disagreeing = 'unsure'. The table is shown as
its caption (the text just before it) and its grid: every row when it is small, else rows from the head, the middle and
the end with their original row numbers (what was shown is recorded). For candidates (key, partly a key, unsure, cannot
tell) nimble picks the orientation and the code / meaning / variable columns from the table's real columns (QO, QC,
QM, QV), so every role points at cells that exist. nimble generates no text.
Known positives: the tables that print the legend entries the inventory lost (legend_gap_check step 2, table cells).
usage (remote, cwd tree_extraction/src/v24): python codebook_tables.py <legend gaps json> <out prefix> [papers] [--leave a,b]
"""
import contextlib
import html
import io
import json
import os
import random
import re
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import column_tree as ct
import header_tree_bench as hb
import head_to_table as h2t

args = sys.argv[1:]
leave = set()
if "--leave" in args:
    i = args.index("--leave")
    leave = set(args[i + 1].split(","))
    args = args[:i] + args[i + 2:]
GAP, OUTP = args[0], args[1]
PAPERS = args[2].split(",") if len(args) > 2 else [
    ln.split(",")[0] for ln in (_paths.SUB / "output_frozen_109" / "tuning_summary.csv").read_text(
        encoding="utf-8").splitlines()[1:] if ln.strip() and ln.split(",")[0] not in leave]
MODEL = "nimble:9b-q4-gpu"
TAG = re.compile(r"<[^>]+>")
SIZES = [(40, 60), (24, 40), (14, 24)]          # rows shown, characters per cell, for state size 0 .. 2

KINDS = {
    "key": "a key or codebook: the table says what codes, abbreviations, symbols, numbers or category names MEAN, for one "
           "or several variables (for example a row 'R | riparian forest' or a cell 'x = present')",
    "partly": "partly a key: one block of rows, some columns, or the notes inside the table say what codes or categories "
              "mean; the rest of the table records data",
    "data_coded": "data recorded with codes or categories: each row (or column) is an organism, sample or site, and its "
                  "cells hold codes or category values, but the table does not say what they mean",
    "matrix": "a matrix of categories: one column (or row) per category, with marks, counts or scores per organism or "
              "sample",
    "no_codes": "no codes or categories: numbers, measurements, statistics, or free descriptions",
    "cannot_tell": "cannot tell from the rows shown",
}
QD = ("Does this table itself say what some code, abbreviation, symbol, number or short label MEANS? Answer yes only "
      "if a cell, a row or the table's notes print the meaning of a code, for example 'x = present', 'R | riparian "
      "forest' or 'type 2 (small nest)'. A table that only USES codes or categories as values for organisms, samples "
      "or sites, without saying what they mean, is no.")
QD_OPTS = {"yes": "yes: the table prints what at least one code or label means",
           "no": "no: the table only uses codes or categories, or has none"}
CANDIDATE = {"key", "unsure"}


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
    prev = None
    for r in rows:
        if prev is not None and r != prev + 1:
            lines.append("  …")
        cs = [cell(g, r, c) for c in range(nc)]
        lines.append((f"r{r}: " + " | ".join((x[:w] + "…") if len(x) > w else x for x in cs))[:1200])
        prev = r
        if sum(len(x) for x in lines) > 12000:
            lines.append("  … (more rows not shown)")
            how = "sampled"
            break
    return "\n".join(lines), rows, how


def ask_choice(client, state_at, instr, crit):
    a = client.ask(state_at, {"q": {"type": "choice", "instructions": instr, "criteria": crit}}).get("q") or {}
    return a.get("choice"), {k: round(float(v or 0), 3) for k, v in (a.get("probabilities") or {}).items()}


def col_options(g, rows, extra):
    out = {}
    for c in range(g.ncols):
        vals = [cell(g, r, c) for r in rows if cell(g, r, c)][:4]
        out[f"c{c}"] = f"column c{c}: " + "; ".join(v[:30] for v in vals) if vals else f"column c{c} (empty)"
    out.update(extra)
    return out


# known definition tables: where the lost table-cell entries are printed
gap = json.load(open(GAP))["entries"]
known = defaultdict(Counter)
for paper, code, meaning, why, kind, nrows, loss in gap:
    if why.startswith("2") and kind == "table cell":
        known[paper][(code, meaning)] += nrows


def known_tables(paper, md):
    spans = [(m.start(), m.end()) for m in re.finditer(r"<table.*?</table>", md, flags=re.S | re.I)]
    out = Counter()
    for (code, meaning), n in known.get(paper, {}).items():
        toks = [w.lower() for w in re.findall(r"[A-Za-z]{3,}|\d+", meaning)][:8]
        for mm in re.finditer(r"(?<![A-Za-z0-9.])" + re.escape(re.sub(r"\.0+$", "", code)) + r"(?![A-Za-z0-9])", md):
            after = re.sub(r"\s+", " ", TAG.sub(" ", md[mm.end():mm.end() + 400]))[:max(70, 12 * len(toks))].lower()
            if toks and sum(t in after for t in toks) >= max(1, round(0.7 * len(toks))):
                j = next((i for i, (s, e) in enumerate(spans) if s <= mm.start() < e), None)
                if j is not None:
                    out[j] += n
                    break
    return out


client = ct.DecisionClient(MODEL, 1)
results, t0 = [], time.time()
if os.path.exists(OUTP + ".json"):                       # resume: papers already done are kept
    results = json.load(open(OUTP + ".json"))
done_papers = {r["paper"] for r in results}
for p in PAPERS:
    if p in done_papers:
        continue
    md = (_paths.PAPERS / p / f"{p}_full.md").read_text(encoding="utf-8", errors="replace")
    spans = [(m.start(), m.end()) for m in re.finditer(r"<table.*?</table>", md, flags=re.S | re.I)]
    with contextlib.redirect_stdout(io.StringIO()):
        grids = h2t.grids_of(p)
    kt = known_tables(p, md)
    for j, g in sorted(grids.items()):
        if g.nrows == 0 or g.ncols == 0:
            continue
        before = TAG.sub(" ", md[max(0, spans[j][0] - 1500):spans[j][0]]) if j < len(spans) else ""
        caption = re.sub(r"\s+", " ", before.strip().split("\n\n")[-1] if before.strip() else "")
        seen = {}

        def state_at(size, g=g, caption=caption, seen=seen):
            text, rows, how = render(g, caption, size)
            seen.update(size=size, rows=rows, how=how)
            return "A table from a scientific paper about organisms and their traits.\n" + text

        try:
            kind, pk = ask_choice(client, state_at, "What kind of table is this? Decide from the cells and the text "
                                                    "before it.", KINDS)      # description only, one order
            a1, p1 = ask_choice(client, state_at, QD, {k: QD_OPTS[k] for k in ("yes", "no")})
            a2, p2 = ask_choice(client, state_at, QD, {k: QD_OPTS[k] for k in ("no", "yes")})
        except RuntimeError as err:
            results.append({"paper": p, "table": j, "nrows": g.nrows, "ncols": g.ncols, "shown": "error",
                            "rows_shown": 0, "state_size": None, "kind": [None, {}], "order1": [None, {}],
                            "order2": [None, {}], "final": "error", "error": str(err)[:200],
                            "known_rows": kt.get(j, 0)})
            print(f"{p:22s} t{j:<3} ERROR {str(err)[:80]}", flush=True)
            continue
        final = {"yes": "key", "no": "no_key"}.get(a1, "unsure") if a1 == a2 else "unsure"
        rec = {"paper": p, "table": j, "nrows": g.nrows, "ncols": g.ncols, "shown": seen.get("how"),
               "rows_shown": len(seen.get("rows") or []), "state_size": seen.get("size"), "kind": [kind, pk],
               "order1": [a1, p1], "order2": [a2, p2], "final": final, "known_rows": kt.get(j, 0)}
        if final in CANDIDATE:
            rows = seen.get("rows") or list(range(min(g.nrows, 20)))
            o, po = ask_choice(client, state_at, "In this table, where are the codes and their meanings?", {
                "down": "codes run down one column (one code per row) and their meanings sit in another column",
                "across": "codes run across one row (one code per column) and their meanings sit in another row",
                "same_cell": "a code and its meaning are written inside the same cell (for example 'x = present')",
                "named": "categories are named without codes",
                "none": "the table defines no codes or categories after all"})
            rec["orientation"] = [o, po]
            if o in ("down", "same_cell"):
                for qk, instr2, extra in (
                        ("code_col", "Which column holds the codes (or, if code and meaning share a cell, those cells)?", {}),
                        ("meaning_col", "Which column holds the meanings of the codes?",
                         {"same": "the same column as the codes (code and meaning in one cell)"}),
                        ("variable_col", "Which column names the variable (the trait) each code belongs to?",
                         {"heading": "no column: a heading, section row or the text before the table names it",
                          "none": "no variable is named"})):
                    ch, pr = ask_choice(client, state_at, instr2, col_options(g, rows, extra))
                    rec[qk] = [ch, pr]
        results.append(rec)
        print(f"{p:22s} t{j:<3} {g.nrows:>4}x{g.ncols:<3} {seen.get('how'):7s} {a1}/{a2} -> {final}"
              + (f"  KNOWN {kt.get(j)}" if kt.get(j) else "") + (f"  {rec.get('orientation', [''])[0]}" if
                                                                  'orientation' in rec else ""), flush=True)
    json.dump(results, open(OUTP + ".json", "w"), ensure_ascii=False)

# ---------------------------------------------------------------- summary
fin = Counter(r["final"] for r in results)
kn = [r for r in results if r["known_rows"]]
L = [f"Codebook-table question (nimble, two option orders), {len(PAPERS)} papers, {len(results)} tables, "
     f"{time.time() - t0:.0f}s, {client.calls} calls.", "",
     "Final answers: " + ", ".join(f"{k} {v}" for k, v in fin.most_common()),
     f"Order disagreement: {sum(r['order1'][0] != r['order2'][0] for r in results)} of {len(results)} tables",
     f"Shown fully: {sum(r['shown'] == 'full' for r in results)}; sampled: {sum(r['shown'] == 'sampled' for r in results)}",
     "", "KNOWN DEFINITION TABLES (where the inventory lost table-held entries)"]
for r in kn:
    L.append(f"  {r['paper']} t{r['table']} ({r['nrows']}x{r['ncols']}, {r['shown']}) lost rows {r['known_rows']}: "
             f"{r['order1'][0]} / {r['order2'][0]} -> {r['final']}; orientation {r.get('orientation', ['-'])[0]}; "
             f"code {r.get('code_col', ['-'])[0]}, meaning {r.get('meaning_col', ['-'])[0]}, "
             f"variable {r.get('variable_col', ['-'])[0]}")
L.append(f"  recall: {sum(r['final'] in CANDIDATE for r in kn)} of {len(kn)} known tables are candidates "
         f"({sum(r['known_rows'] for r in kn if r['final'] in CANDIDATE)} of {sum(r['known_rows'] for r in kn)} lost rows)")
open(OUTP + ".txt", "w").write("\n".join(L) + "\n")
print("\n".join(L))

# ---------------------------------------------------------------- audit page: candidates, and a sample of rejected tables
random.seed(20261212)
rej = [r for r in results if r["final"] not in CANDIDATE]
sample = random.sample(rej, min(40, len(rej)))
grids_cache = {}


def table_html(r):
    p = r["paper"]
    if p not in grids_cache:
        with contextlib.redirect_stdout(io.StringIO()):
            grids_cache[p] = h2t.grids_of(p)
    g = grids_cache[p][r["table"]]
    rows, how = rows_to_show(g.nrows, SIZES[r.get("state_size") or 0][0])
    out = ["<table class=t><tr><th></th>" + "".join(f"<th>c{c}</th>" for c in range(g.ncols)) + "</tr>"]
    prev = None
    for rr in rows:
        if prev is not None and rr != prev + 1:
            out.append(f"<tr><td colspan={g.ncols + 1}>…</td></tr>")
        out.append(f"<tr><th>r{rr}</th>" + "".join(f"<td>{html.escape(cell(g, rr, c)[:80])}</td>"
                                                    for c in range(g.ncols)) + "</tr>")
        prev = rr
    return "".join(out) + "</table>"


def block(r, title):
    roles = (f"orientation {r.get('orientation', ['-'])[0]}, code {r.get('code_col', ['-'])[0]}, meaning "
             f"{r.get('meaning_col', ['-'])[0]}, variable {r.get('variable_col', ['-'])[0]}")
    return (f"<section><h3>{html.escape(title)}: {r['paper']} t{r['table']} — {r['nrows']}×{r['ncols']}, {r['shown']}"
            f"{' — KNOWN (' + str(r['known_rows']) + ' lost rows)' if r['known_rows'] else ''}</h3>"
            f"<p>order 1: <b>{r['order1'][0]}</b> {r['order1'][1]} · order 2: <b>{r['order2'][0]}</b> {r['order2'][1]}"
            f" → <b>{r['final']}</b>{' · ' + roles if 'orientation' in r else ''}</p>"
            f"<p class=v data-k='{r['paper']}|t{r['table']}'>Your verdict: "
            + "".join(f"<label><input type=radio name='{r['paper']}|t{r['table']}' value='{v}'> {v}</label> "
                      for v in ("defines codes", "partly (notes / one block)", "does not"))
            + f"<input class=note placeholder='note' size=40></p>{table_html(r)}</section>")


cands = [r for r in results if r["final"] in CANDIDATE]
page = ["<!DOCTYPE html><html><head><meta charset=utf-8><title>Codebook tables audit</title><style>"
        "body{font:13px system-ui;margin:20px;max-width:1400px} .t{border-collapse:collapse;font-size:11px}"
        ".t td,.t th{border:1px solid #ccc;padding:2px 4px;vertical-align:top;max-width:220px}"
        "section{margin:18px 0;border-top:2px solid #888;padding-top:6px;overflow-x:auto}</style></head><body>",
        f"<h1>Codebook-table question — audit</h1><p>{html.escape(L[0])}</p>",
        f"<h2>Candidates ({len(cands)}): check each really defines codes</h2>"]
page += [block(r, "candidate") for r in cands]
page += [f"<h2>Seeded sample of {len(sample)} tables rejected in both orders: look for missed keys</h2>"]
page += [block(r, "rejected") for r in sample]
page.append("""<p><button id=exp>Export verdicts</button> <span id=cnt></span></p><script>
const K='codebook_audit_2026-12-12';let V={};try{V=JSON.parse(localStorage.getItem(K)||'{}')}catch(e){}
function save(){try{localStorage.setItem(K,JSON.stringify(V))}catch(e){}
document.getElementById('cnt').textContent=Object.keys(V).filter(k=>V[k].v).length+' tables judged'}
document.querySelectorAll('p.v').forEach(p=>{const k=p.dataset.k,v=V[k]||{};
p.querySelectorAll('input[type=radio]').forEach(i=>{if(i.value===v.v)i.checked=true;
i.addEventListener('change',()=>{V[k]=Object.assign(V[k]||{},{v:i.value});save()})});
const n=p.querySelector('.note');n.value=v.note||'';n.addEventListener('input',()=>{V[k]=Object.assign(V[k]||{},{note:n.value});save()})});
document.getElementById('exp').onclick=()=>{const a=document.createElement('a');
a.href=URL.createObjectURL(new Blob([JSON.stringify(V,null,1)],{type:'application/json'}));a.download='CODEBOOK_VERDICTS.json';a.click()};
save();</script>""")
open(OUTP + "_AUDIT.html", "w").write("\n".join(page) + "</body></html>")
print("->", OUTP + "_AUDIT.html")
