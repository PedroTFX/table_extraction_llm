"""What production's decoder does not pick up from the tuning papers (2026-12-02).

For every code whose meaning the paper prints (decode bench gold 2026-11-30: statuses defined, abbreviation, compound,
set aside), what the frozen production run (full_run_v24) wrote, where the paper prints the meaning, and the paper's own
text around it (found in the paper's .md files). Production's values and classes are the step-0 records
(baseline_2026-11-30.json) with the by-eye labels of the unclear values (baseline_review_labels_2026-11-30.csv). The
gemma reader's raw reading of the same code (step 3A, structured bundles, before any check) is shown beside it.

No model and no pipeline code: it reads JSON and markdown files only. Run on the remote, from
tree_extraction/output/decoding_bench:   python3 decoder_misses_2026-12-02.py
-> DECODER_MISSES_2026-12-02.html
"""
import collections
import csv
import html
import json
import re
from pathlib import Path

PAPERS = Path("../../../data/un_processed_papers")
OUT = Path("DECODER_MISSES_2026-12-02.html")
PRINTED = ("defined", "abbreviation", "compound", "set aside")
WINDOW = 450

B = json.load(open("baseline_2026-11-30.json", encoding="utf-8"))
LAB = {(r["paper"], r["column"], r["code"]): r
       for r in csv.DictReader(open("baseline_review_labels_2026-11-30.csv", encoding="utf-8"))}
G = {(c["paper"], c["column"]): c for c in json.load(open("gold_2026-11-30.json", encoding="utf-8"))["columns"]}
RS = {(x["paper"], x["column"], x["code"]): x
      for x in json.load(open("reader2_scored_base-gemma4-struct_2026-12-01_1256.json", encoding="utf-8"))}
RR = {(r["paper"], r["column"]): r
      for r in json.load(open("reader2_base-gemma4-struct_2026-12-01_1256.json", encoding="utf-8"))["runs"]}

E = html.escape
MECH = {
    "never decoded": "The column never reached the decoder (no decode record), so every code went out as printed.",
    "left as the code": "The decoder had the column, but this code went out as printed.",
    "wrong meaning": "The decoder wrote a meaning the paper does not give this code.",
}
ORDER = ["never decoded", "left as the code", "wrong meaning"]


def outcome(r):
    k = (r["paper"], r["column"], r["code"])
    if r["class"] in ("right", "kept right"):
        return "right"
    if r["class"] == "no record":
        return "never decoded"
    if r["class"] == "coded":
        return "left as the code"
    lab = (LAB.get(k) or {}).get("label", "").strip()
    return "right" if lab == "right" else "wrong meaning" if lab == "wrong" else "unlabelled"


# --- the paper's own text around a quote ---------------------------------------------------------------------------

_texts = {}


def texts(paper):
    """[(file name, text)] of the paper's markdown: the pipeline's _full.md first, then the per-file extractions."""
    if paper not in _texts:
        d = PAPERS / paper
        fs = sorted(d.glob("*.md"), key=lambda f: (not f.name.endswith("_full.md"), f.name)) if d.exists() else []
        _texts[paper] = [(f.name, f.read_text(encoding="utf-8", errors="replace")) for f in fs]
    return _texts[paper]


def normed(t):
    """(normalised text, map normalised index -> original index): lower case, every non-alphanumeric run one space."""
    out, idx, sp = [], [], True
    for i, ch in enumerate(t):
        if ch.isalnum():
            out.append(ch.lower())
            idx.append(i)
            sp = False
        elif not sp:
            out.append(" ")
            idx.append(i)
            sp = True
    return "".join(out), idx


_norm = {}
TAG = re.compile(r"</?[A-Za-z][^<>]{0,300}>")        # real tags only: a '<' (less than) in the text is no tag


def qnorm(s):
    return " ".join("".join(ch.lower() if ch.isalnum() else " " for ch in s).split())


def _find1(paper, q):
    if len(q) < 3:
        return None
    for name, t in texts(paper):
        if (paper, name) not in _norm:            # HTML tags blanked (same length), so indices stay the original's
            _norm[(paper, name)] = normed(TAG.sub(lambda m: " " * len(m.group()), t))
        n, idx = _norm[(paper, name)]
        i = n.find(q)
        if i >= 0:
            return name, idx[i], idx[min(i + len(q) - 1, len(idx) - 1)] + 1
    return None


def find(paper, quote):
    """(file name, start, end) of the quote in the paper's markdown, or None. A quote written as table cells
    ('Trophic level | 1. herbivorous') is tried whole, then cell by cell, the longest cell first."""
    hit = _find1(paper, qnorm(quote))
    if hit or " | " not in quote:
        return hit
    for part in sorted(quote.split(" | "), key=lambda x: -len(qnorm(x))):
        if len(qnorm(part)) >= 4:
            hit = _find1(paper, qnorm(part))
            if hit:
                return hit
    return None


def clean(s):
    """A slice of the markdown made readable: table cells joined by ' | ', rows on their own lines, other tags gone
    (a tag cut at the slice's edge too)."""
    s = re.sub(r"</t[dh]>\s*<t[dh][^>]*>", " | ", s)
    s = re.sub(r"<tr[^>]*>|</tr>|<br\s*/?>|</p>\s*<p>", "\n", s)
    s = TAG.sub("", s)
    s = re.sub(r"^[^<]*>", "", s) if "<" not in s.split(">")[0] and ">" in s[:40] else s
    s = re.sub(r"<[^>]*$", "", s)
    return re.sub(r"\n\s*\n+", "\n", s)


def context(paper, name, a, b):
    t = dict(texts(paper))[name]
    s, e = max(0, a - 2 * WINDOW), min(len(t), b + 2 * WINDOW)
    return (("…" if s else "") + E(clean(t[s:a])) + "<mark>" + E(clean(t[a:b])) + "</mark>" + E(clean(t[b:e]))
            + ("…" if e < len(t) else ""))


# --- records ---------------------------------------------------------------------------------------------------------

recs = []
for r in B:
    if r["status"] not in PRINTED:
        continue
    k = (r["paper"], r["column"], r["code"])
    g = G.get((r["paper"], r["column"]), {})
    e = (g.get("codes") or {}).get(r["code"], {})
    rs = RS.get(k) or {}
    reader = rs.get("raw") or "not read"
    if rs.get("status") == "conflicting":         # gold 2026-12-01: the paper prints two keys (Uemori2022 t3c6)
        reader = f"{reader} (the paper prints two keys; scored against the table's)"
    recs.append({**r, "out": outcome(r), "quotes": e.get("quotes") or [], "note": g.get("note", ""),
                 "traits": g.get("traits_gt") or [], "header": (RR.get(k[:2]) or {}).get("header_shown", ""),
                 "reader": reader, "reader_meaning": rs.get("a_meaning") or ""})

tot = collections.Counter()
rows = collections.Counter()
for r in recs:
    tot[r["out"]] += 1
    rows[r["out"]] += r["rows"]
all_rows = sum(rows.values())
missed = [r for r in recs if r["out"] in ORDER]
other = [r for r in B if r["status"] not in PRINTED]

# --- page ------------------------------------------------------------------------------------------------------------

css = """body{font:14px/1.45 system-ui,Segoe UI,sans-serif;margin:24px auto;max-width:1250px;padding:0 16px;color:#1d1d1f}
h1{font-size:22px}h2{font-size:18px;margin-top:34px;border-bottom:1px solid #ddd;padding-bottom:4px}
table{border-collapse:collapse;width:100%;margin:8px 0 14px}th,td{border:1px solid #ddd;padding:4px 7px;text-align:left;vertical-align:top}
th{background:#f4f4f6}td.n{text-align:right;white-space:nowrap}.card{border:1px solid #ccc;border-radius:6px;padding:10px 14px;margin:14px 0}
.card h3{margin:0 0 4px;font-size:15px}.meta{color:#555;font-size:13px}.ctx{white-space:pre-wrap;font:12.5px/1.4 Consolas,monospace;
background:#fafafa;border:1px solid #e5e5e5;padding:8px;max-height:340px;overflow:auto}mark{background:#ffe27a}
.never{color:#a40000}.left{color:#8a5a00}.wrong{color:#5b2a86}.ok{color:#1f6f2b}code{background:#f2f2f2;padding:0 3px}"""
cls = {"never decoded": "never", "left as the code": "left", "wrong meaning": "wrong", "right": "ok"}

L = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Decoder misses on tuning, 2026-12-02</title>"
     f"<style>{css}</style></head><body>",
     "<h1>What production's decoder does not pick up from the papers (tuning, 2026-12-02)</h1>",
     "<p class='meta'>Production = the frozen <code>full_run_v24</code>. Codes = the decode bench gold of 2026-11-30: the "
     "77 GT-coded columns of the tuning papers, by-eye labels. Only codes whose meaning the paper prints are counted "
     "here (statuses defined, abbreviation, compound, set aside). Rows = the column's body rows that hold the code. "
     "Unclear production values were judged by eye (baseline_review_labels_2026-11-30.csv). "
     "Coded columns the GT does not cover are not in this benchmark. No model was run for this page.</p>",
     "<h2>1. Totals</h2><table><tr><th>Production's result</th><th>Codes</th><th>Rows</th><th>Share of rows</th></tr>"]
for o in ["right"] + ORDER + (["unlabelled"] if tot["unlabelled"] else []):
    L.append(f"<tr><td class='{cls.get(o, '')}'>{E(o)}</td><td class='n'>{tot[o]}</td><td class='n'>{rows[o]:,}</td>"
             f"<td class='n'>{rows[o] / all_rows:.1%}</td></tr>")
L.append(f"<tr><th>printed codes</th><th class='n'>{len(recs)}</th><th class='n'>{all_rows:,}</th><th></th></tr></table>")
L.append("<ul>" + "".join(f"<li><b class='{cls[o]}'>{E(o)}</b>: {E(MECH[o])}</li>" for o in ORDER) + "</ul>")
oc = collections.Counter(r["status"] for r in other)
L.append(f"<p class='meta'>Not counted (the paper prints no key for them): "
         + ", ".join(f"{E(s)} {n} codes / {sum(r['rows'] for r in other if r['status'] == s):,} rows"
                     for s, n in sorted(oc.items())) + ".</p>")

rr = collections.Counter(r["reader"] for r in missed)
rrows = collections.Counter()
for r in missed:
    rrows[r["reader"]] += r["rows"]
L.append("<p><b>Would the gemma reader pick them up?</b> Its raw reading (before any check) of the "
         f"{len(missed)} missed codes: " + ", ".join(f"{E(k)} {v} codes / {rrows[k]:,} rows" for k, v in rr.most_common())
         + ".</p>")

L.append("<h2>2. By paper (rows missed)</h2><table><tr><th>Paper</th><th>never decoded</th><th>left as the code</th>"
         "<th>wrong meaning</th><th>right</th><th>missed share</th></tr>")
by = collections.defaultdict(collections.Counter)
for r in recs:
    by[r["paper"]][r["out"]] += r["rows"]
for p in sorted(by, key=lambda p: -sum(by[p][o] for o in ORDER)):
    m = sum(by[p][o] for o in ORDER)
    if not m:
        continue
    t = sum(by[p].values())
    L.append(f"<tr><td><a href='#{E(p)}'>{E(p)}</a></td>" + "".join(f"<td class='n'>{by[p][o]:,}</td>" for o in ORDER)
             + f"<td class='n'>{by[p]['right']:,}</td><td class='n'>{m / t:.0%}</td></tr>")
ok_papers = sorted(p for p in by if not sum(by[p][o] for o in ORDER))
L.append(f"</table><p class='meta'>Nothing missed in {len(ok_papers)} papers: {E(', '.join(ok_papers))}.</p>")

L.append("<h2>3. Every column with a miss, worst first</h2><p class='meta'>Each card: the column, where the paper prints "
         "its key (the gold's note), every printed code with production's value, and the paper's own text around the "
         "definition (highlighted; searched in the paper's .md files, the pipeline's <code>_full.md</code> first).</p>")
cols = collections.defaultdict(list)
for r in recs:
    cols[(r["paper"], r["column"])].append(r)
mcols = [k for k, v in cols.items() if any(r["out"] in ORDER for r in v)]
mcols.sort(key=lambda k: -sum(r["rows"] for r in cols[k] if r["out"] in ORDER))
seen_paper = set()
for k in mcols:
    v = sorted(cols[k], key=lambda r: (r["out"] == "right", -r["rows"]))
    p, c = k
    anchor = "" if p in seen_paper else f" id='{E(p)}'"
    seen_paper.add(p)
    m = sum(r["rows"] for r in v if r["out"] in ORDER)
    mo = collections.Counter(r["out"] for r in v if r["out"] in ORDER)
    L.append(f"<div class='card'{anchor}><h3>{E(p)} {E(c)} — {m:,} rows missed ("
             + ", ".join(f"<span class='{cls[o]}'>{n} {E(o)}</span>" for o, n in mo.items()) + ")</h3>")
    L.append(f"<div class='meta'>Header: <b>{E(v[0]['header'] or '?')}</b> · GT trait: {E(', '.join(v[0]['traits']))}"
             f"<br>Where the paper prints the key: {E(v[0]['note'])}</div>")
    L.append("<table><tr><th>Code</th><th>Rows</th><th>Production wrote</th><th>The paper's meaning</th>"
             "<th>Quote (gold)</th><th>gemma reader, raw</th></tr>")
    for r in v:
        L.append(f"<tr><td><code>{E(r['code'])}</code></td><td class='n'>{r['rows']:,}</td>"
                 f"<td class='{cls.get(r['out'], '')}'>{E(r['value'])}<br><small>{E(r['out'])}</small></td>"
                 f"<td>{E(r.get('meaning') or '')}</td><td>{E(' | '.join(r['quotes']))}</td>"
                 f"<td>{E(r['reader'])}<br><small>{E(r['reader_meaning'])}</small></td></tr>")
    L.append("</table>")
    shown, notfound = [], []
    for r in v:
        hit, q = None, None
        for q in r["quotes"]:
            hit = find(p, q)
            if hit:
                break
        if not hit:
            if r["quotes"]:
                notfound.append(r["code"])
            continue
        name, a, b = hit
        if any(n == name and abs(a - a2) < 2 * WINDOW for n, a2 in shown):
            continue
        shown.append((name, a))
        if len(shown) <= 3:
            L.append(f"<details><summary>The paper's text: <code>{E(name)}</code> (around “{E(q)}”)</summary>"
                     f"<div class='ctx'>{context(p, name, a, b)}</div></details>")
    if notfound:
        L.append(f"<p class='meta'>No gold quote of these codes was found in the .md files: "
                 f"{E(', '.join(notfound))}</p>")
    L.append("</div>")

L.append("</body></html>")
OUT.write_text("\n".join(L), encoding="utf-8")
print(f"printed codes {len(recs)} ({all_rows} rows); " + ", ".join(f"{o} {tot[o]} / {rows[o]}" for o in tot)
      + f"; columns with a miss {len(mcols)}; reader on missed: {dict(rr)} -> {OUT}")
