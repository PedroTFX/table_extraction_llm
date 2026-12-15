"""codebook_rowscan.py — 2026-12-12 scratch, READ-ONLY: the revision-2 value-row question (QRV of codebook_verify2.py)
on every table stage 1 rejected, so the two nimble questions can be judged as independent evidence, not in series.
Only the row question, two option orders ('none' an option); cell roles are not asked (they were unreliable).
Status: found (both orders pick a row), split (one row, one none), none (both none on a table shown whole),
none_sampled (both none on a sampled table). Also, with no model: how many tables each stage-1 yes-probability
threshold would pass (mean of the two orders), against the hand verdicts.
usage: python codebook_rowscan.py <CODEBOOK json> <VERIFY2 json> <verdicts json> <out prefix>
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
from collections import Counter

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import column_tree as ct
import head_to_table as h2t

CB, V2, VERD, OUTP = sys.argv[1:5]
MODEL = "nimble:9b-q4-gpu"
TAG = re.compile(r"<[^>]+>")
SIZES = [(60, 50), (30, 30), (16, 20)]
BUDGET = 14000
QRV = ("Which row prints a code for a VALUE or CATEGORY of a trait (something an organism, sample or site is given, "
       "such as a habitat, a diet or a nesting type) TOGETHER WITH what that code means? The code and its meaning may "
       "share one cell (for example 'pl = polylectic', 'type 2 (small nest)' or 'Tree nesters (TN)'), sit in two cells "
       "of the row (for example 'R | riparian forest'), or be listed in a note row (for example 'Abbreviations: ...'). "
       "A row that only USES a code as the value of an organism, sample or site, without its meaning, does not count. "
       "A row that only explains what a column or variable name means does not count either.")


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
        lines.append((f"r{r}: " + " | ".join((x[:w] + "…") if len(x) > w else x for x in cs))[:600])
        prev = r
    return "\n".join(lines), rows, how


def row_opts(g, rows, w):
    return {f"r{r}": (f"r{r}: " + " | ".join(x[:w] for x in (cell(g, r, c) for c in range(min(g.ncols, 30))) if x))[:110]
            for r in rows}


def ask(client, state_at, instr, crit):
    a = client.ask(state_at, {"q": {"type": "choice", "instructions": instr, "criteria": crit}}).get("q") or {}
    return a.get("choice"), {k: round(float(v or 0), 3) for k, v in (a.get("probabilities") or {}).items()}


cb = json.load(open(CB))
v2 = {(r["paper"], r["table"]): r for r in json.load(open(V2))}
verd = json.load(open(VERD))
neg = [r for r in cb if r["final"] == "no_key"]
client = ct.DecisionClient(MODEL, 1)
grids, mds, out, t0 = {}, {}, [], time.time()
if os.path.exists(OUTP + ".json"):
    out = json.load(open(OUTP + ".json"))
done = {(r["paper"], r["table"]) for r in out}
for i, x in enumerate(neg):
    p, j = x["paper"], x["table"]
    if (p, j) in done:
        continue
    if p not in grids:
        with contextlib.redirect_stdout(io.StringIO()):
            grids[p] = h2t.grids_of(p)
        mds[p] = (_paths.PAPERS / p / f"{p}_full.md").read_text(encoding="utf-8", errors="replace")
    g, md = grids[p][j], mds[p]
    spans = [(m.start(), m.end()) for m in re.finditer(r"<table.*?</table>", md, flags=re.S | re.I)]
    before = TAG.sub(" ", md[max(0, spans[j][0] - 1500):spans[j][0]]) if j < len(spans) else ""
    caption = re.sub(r"\s+", " ", before.strip().split("\n\n")[-1] if before.strip() else "")
    s0 = 0
    while s0 < len(SIZES) - 1:
        text, rows, _ = render(g, caption, s0)
        if len(text) + sum(len(v) for v in row_opts(g, rows, SIZES[s0][1]).values()) <= BUDGET:
            break
        s0 += 1
    seen = {}

    def state_at(size, g=g, caption=caption, seen=seen, s0=s0):
        text, rows, how = render(g, caption, max(size, s0))
        seen.update(rows=rows, how=how, size=max(size, s0))
        return "A table from a scientific paper about organisms and their traits.\n" + text

    rec = {"paper": p, "table": j, "nrows": g.nrows, "ncols": g.ncols, "known_rows": x.get("known_rows", 0)}
    try:
        state_at(0)
        ro = row_opts(g, seen["rows"], SIZES[seen["size"]][1])
        crit = dict(ro, none="none: no row shown does this")
        keys = list(crit)
        a1, p1 = ask(client, state_at, QRV, {k: crit[k] for k in keys})
        a2, p2 = ask(client, state_at, QRV, {k: crit[k] for k in reversed(keys)})
        st = ("found" if a1 in ro and a2 in ro else "split" if (a1 in ro) != (a2 in ro) else
              "none" if seen["how"] == "full" else "none_sampled")
        rec.update(shown=seen["how"], status=st, q=[[a1, p1], [a2, p2]])
    except RuntimeError as err:
        rec.update(status="error", error=str(err)[:200])
    out.append(rec)
    print(f"{i:4d} {p:22s} t{j:<3} {rec['status']:12s} {rec.get('q', [[None]])[0][0]} / "
          f"{rec.get('q', [[None], [None]])[1][0]}" + (f"  KNOWN {rec['known_rows']}" if rec['known_rows'] else ""),
          flush=True)
    if len(out) % 40 == 0:
        json.dump(out, open(OUTP + ".json", "w"), ensure_ascii=False)
json.dump(out, open(OUTP + ".json", "w"), ensure_ascii=False)

# ---------------------------------------------------------------- summary
st = Counter(r["status"] for r in out)
L = [f"Value-row question on the {len(neg)} tables stage 1 rejected (nimble, two orders), {time.time() - t0:.0f}s, "
     f"{client.calls} calls.", "", "status: " + ", ".join(f"{k} {v}" for k, v in st.most_common())]
D, P_, N = "defines codes", "partly (notes / one block)", "does not"
hv = lambda p, j: {D: "D", P_: "P", N: "N"}.get((verd.get(f"{p}|t{j}") or {}).get("v"), "-")
L.append("hand-judged tables among them (the 40 rejected-sample tables + controls): " + ", ".join(
    f"{r['paper']} t{r['table']} {hv(r['paper'], r['table'])}->{r['status']}" for r in out if hv(r["paper"], r["table"]) != "-"))
L.append("known tables among them: " + ", ".join(f"{r['paper']} t{r['table']} ({r['known_rows']}) {r['status']}"
                                                for r in out if r["known_rows"]))
L.append("")
# combined view over all 718 tables: stage 1 (yes / unsure / no) x value-row question
s2 = {(r["paper"], r["table"]): r["status"] for r in out}
for k, r in v2.items():
    s2[k] = "found" if r.get("value", {}).get("status") == "verified" else (
        "none" if r.get("value", {}).get("status") == "not_definition" else "split")
comb = Counter((r["final"], s2.get((r["paper"], r["table"]), "-")) for r in cb)
L.append("stage 1 x value-row question, all tables:")
for (a, b), n in sorted(comb.items()):
    L.append(f"  stage1 {a:7s} x row {b:12s} {n}")
L.append("")
# stage-1 thresholds on the mean yes-probability of the two orders (no model)
def pyes(r):
    return ((r["order1"][1] or {}).get("yes", 0) + (r["order2"][1] or {}).get("yes", 0)) / 2
L.append("stage-1 threshold (mean P(yes) of the two orders): tables passing, hand D/P/N among them, known tables passing")
for th in (0.5, 0.4, 0.3, 0.25, 0.2, 0.15):
    pas = [r for r in cb if r["final"] != "error" and pyes(r) >= th]
    hc = Counter(hv(r["paper"], r["table"]) for r in pas)
    kn = [f"{r['paper']} t{r['table']}" for r in pas if r.get("known_rows")]
    L.append(f"  >= {th:.2f}: {len(pas):4d} tables; D {hc['D']} P {hc['P']} N {hc['N']} unjudged {hc['-']}; known {kn}")
open(OUTP + ".txt", "w").write("\n".join(L) + "\n")
print("\n".join(L))

# ---------------------------------------------------------------- audit page: every 'found' and 'split', plus a sample of 'none'
random.seed(20261213)
found = [r for r in out if r["status"] in ("found", "split")]
nones = [r for r in out if r["status"] in ("none", "none_sampled")]
sample = random.sample(nones, min(30, len(nones)))


def tab(r):
    g = grids.setdefault(r["paper"], None) or h2t.grids_of(r["paper"])
    grids[r["paper"]] = g
    g = g[r["table"]]
    ev = {int(a[1:]) for a, _ in r.get("q", []) if a and a.startswith("r")}
    rows, _ = rows_to_show(g.nrows, SIZES[0][0])
    t = ["<table class=t><tr><th></th>" + "".join(f"<th>c{c}</th>" for c in range(g.ncols)) + "</tr>"]
    prev = None
    for rr in rows:
        if prev is not None and rr != prev + 1:
            t.append(f"<tr><td colspan={g.ncols + 1}>…</td></tr>")
        t.append(f"<tr class='{'ev' if rr in ev else ''}'><th>r{rr}</th>" +
                 "".join(f"<td>{html.escape(cell(g, rr, c)[:90])}</td>" for c in range(g.ncols)) + "</tr>")
        prev = rr
    return "".join(t) + "</table>"


def block(r, title):
    k = f"{r['paper']}|t{r['table']}"
    return (f"<section><h3>{title}: {k} — {r['nrows']}×{r['ncols']} — {r['status']}"
            f"{' — KNOWN ' + str(r['known_rows']) if r['known_rows'] else ''}</h3>"
            f"<p>order 1: {html.escape(str(r.get('q', [[None]])[0]))}<br>order 2: {html.escape(str(r.get('q', [None, [None]])[1]))}</p>"
            f"<p class=v data-k='{k}'>Verdict: " + "".join(
                f"<label><input type=radio name='{k}' value='{v}'> {v}</label> "
                for v in ("value codes", "other definitions", "does not")) +
            f"<input class=note placeholder='note' size=40></p>{tab(r)}</section>")


page = ["<!DOCTYPE html><html><head><meta charset=utf-8><title>Row scan of stage-1 negatives</title><style>"
        "body{font:13px system-ui;margin:20px;max-width:1400px} .t{border-collapse:collapse;font-size:11px}"
        ".t td,.t th{border:1px solid #ccc;padding:2px 4px;vertical-align:top;max-width:240px} .ev th,.ev td{background:#ffe08a}"
        "section{margin:18px 0;border-top:2px solid #888;padding-top:6px;overflow-x:auto}</style></head><body>",
        f"<h1>Value-row question on tables stage 1 rejected</h1><p>{html.escape(L[0])} Yellow = rows nimble picked.</p>",
        f"<h2>Found or split ({len(found)})</h2>"] + [block(r, "row found") for r in found] + \
       [f"<h2>Seeded sample of {len(sample)} tables with no row in both orders</h2>"] + [block(r, "none") for r in sample]
page.append("""<p><button id=exp>Export verdicts</button> <span id=cnt></span></p><script>
const K='rowscan_audit_2026-12-12';let V={};try{V=JSON.parse(localStorage.getItem(K)||'{}')}catch(e){}
function save(){try{localStorage.setItem(K,JSON.stringify(V))}catch(e){}
document.getElementById('cnt').textContent=Object.keys(V).filter(k=>V[k].v).length+' tables judged'}
document.querySelectorAll('p.v').forEach(p=>{const k=p.dataset.k,v=V[k]||{};
p.querySelectorAll('input[type=radio]').forEach(i=>{if(i.value===v.v)i.checked=true;
i.addEventListener('change',()=>{V[k]=Object.assign(V[k]||{},{v:i.value});save()})});
const n=p.querySelector('.note');n.value=v.note||'';n.addEventListener('input',()=>{V[k]=Object.assign(V[k]||{},{note:n.value});save()})});
document.getElementById('exp').onclick=()=>{const a=document.createElement('a');
a.href=URL.createObjectURL(new Blob([JSON.stringify(V,null,1)],{type:'application/json'}));a.download='ROWSCAN_VERDICTS.json';a.click()};
save();</script>""")
open(OUTP + "_AUDIT.html", "w").write("\n".join(page) + "</body></html>")
print("->", OUTP + "_AUDIT.html")
