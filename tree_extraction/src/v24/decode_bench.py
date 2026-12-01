"""
decode_bench.py — the decoding benchmark, steps 0 and 1 of tree_extraction/DECODING_REDESIGN_2026-11-28.md
(2026-11-29). NO MODEL CALLS; nothing is built into the pipeline or switched.

The gold: output/decoding_bench/gold_2026-11-29.json, Claude's labels by eye from the paper files (the user to
check). It holds the 77 GT-coded columns of the decoding key on the tuning papers, 247 codes. Each code has:
  - a status: defined / abbreviation / compound / convention / readable / not defined / set aside;
  - where the paper gives one, its meaning and minimal supporting quotes that pair the code with it.

  quotes     each gold quote mapped to the units it is printed in (legend_coverage.units, safe cut, whitespace and
             case ignored). A quote printed in no unit is a gold error, listed; the other steps need none.
  baseline   step 0: the frozen production run (output/full_run_v24) scored by meaning.
             - Production's value for each gold code: v18's Yes / No for its yes / no columns; else the decoder's
               term, under the table it continues for a joined continuation table; else the cell without an
               ending nimble called a mark; else the cell. These are the rules of full_run_v24's assembly, whose
               optional legend filter is off.
             - Classes:
                 right       the gold meaning or a GT term, wording free (one contains the other once normalised)
                 kept right  a readable value left as printed
                 coded       the code itself went out (for a code the paper never defines too, where the new rule
                             wants it flagged)
                 review      any other value: listed, judged by eye (right / wrong)
                 no record   the column was never decoded
             - Weighted by the column's body rows that hold the code; reported by row, by column and by paper.
  retrieval  step 1: each column's bundle of passages, built by code geometry as the proposal describes, at
             several budgets.
             - Candidates: every unit (safe cut) that prints one of the column's codes as a separate token,
               except body rows of the column's own table.
             - Ranking: codes printed next to a word; then codes printed; then nearness to the column's table.
             - Bundle: the best units, each adding a code not yet printed, until every code is printed or the
               budget is spent; then the next best while the budget lasts. A long unit is shown as a window
               around its codes.
             - Per code (evidence coverage): is a unit whose shown text holds one of the gold quotes in the
               bundle? A unit that merely prints the symbol does not count.
             - Per column (completeness): are all its codes with gold evidence covered?
             - Cost: passages and characters (approximate tokens = characters / 4), median and high tail, and
               the budget at which each column becomes complete.
             - Misses: every code whose evidence misses the bundle is listed, with why (its evidence never prints
               the code, it ranked out, or the quote fell outside the window).
             - Channels (CHANNELS): codes only, as the proposal designs it; header-only units added; header words
               used to rank (never to gate); and an abbreviation channel by letters (abbreviation evidence names
               the category without its code). The variants after the first were added after its run, to test
               the mechanism behind each group of misses (numeric codes crowded out; abbreviations unreachable).

    python decode_bench.py quotes|baseline|retrieval [papers]
-> TREE_OUTPUT/decoding_bench/{QUOTES,BASELINE,RETRIEVAL}_<date>.txt and .json
"""
from __future__ import annotations

import collections
import contextlib
import io
import json
import re
import statistics
import sys
import time

import _paths
import decoder as v1
import full_run_v24 as fr
import header_tree as ht
import header_tree_bench as hb
import legend_ablation as la
import legend_coverage as lc
import legend_identity as lid
import tag_strip_check as ts

OUT = _paths.OUTPUT / "decoding_bench"
GOLD = OUT / "gold_2026-12-01.json"                    # 2026-12-01: + the legend -> column relation (codes, meanings, quotes as gold_2026-11-30.json)
PROD = _paths.OUTPUT / "full_run_v24"
EVIDENCE = ("defined", "abbreviation", "set aside")      # statuses whose quotes are evidence to retrieve
BUDGETS = [(4, 3000), (8, 6000), (12, 9000), (20, 15000)]
WINDOW = 1200          # a unit longer than this is shown as a window around its codes
LIST = re.compile(r"\s*[;,]\s*")


def key(s):
    return re.sub(r"\s+", "", str(s or "")).casefold()


def flat(s):
    return " ".join(str(s or "").split())


def norm(s):
    return " ".join(re.sub(r"[^\w]+", " ", str(s or "").lower()).split())


def gold(papers=None):
    G = json.loads(GOLD.read_text(encoding="utf-8"))["columns"]
    return [c for c in G if not papers or c["paper"] in papers]


def tk(col):
    m = re.fullmatch(r"t(\d+)c(\d+)", col)
    return int(m.group(1)), int(m.group(2))


def code_res(code):
    """Regexes that find a code printed as a separate token, in any printed form ('1.0' as '1'; a number glued to
    the word before it when an enumeration mark follows: 'herbivorous2.')."""
    out = []
    for f in v1.forms(code):
        if re.fullmatch(r"\d{1,2}", f):
            out.append(re.compile(rf"(?<![\w.,]){f}(?!\d)|(?<=[A-Za-z]){f}(?=[.):]\s)"))
        else:
            out.append(re.compile(rf"(?<![A-Za-z0-9_]){re.escape(f)}(?![A-Za-z0-9_])"))
    return out


def next_to_word(code, text):
    """The code printed next to a word: code + delimiter + word, '(code) word' or 'word (code)'."""
    for f in v1.forms(code):
        e = re.escape(f)
        left = r"(?<![\w.,])" if re.fullmatch(r"\d{1,2}", f) else r"(?<![A-Za-z0-9_])"
        for p in (rf"{left}{e}{la.DELIM}{la.MEANING}", rf"\(\s*{e}\s*\)\s*{la.MEANING}", rf"{la.MEANING}\s*\(\s*{e}\s*\)"):
            if re.search(p, text):
                return True
    return False


class Paper:
    def __init__(self, p, head):
        self.p = p
        with ts.strip(True), contextlib.redirect_stdout(io.StringIO()):
            self.grids = {k: ht.grid_from_html(h) for k, h in enumerate(hb.html_tables(p))}
            self.first = {e["table"]: e.get("first") or 1 for e in head.get(p, [])}
            self.units = lc.units(p, self.grids, self.first)
        for u in self.units:
            u["flat"] = flat(u["text"])
            u["key"] = key(u["text"])
            u["uid"] = lid.uid(u)
        self.raw = (_paths.PAPERS / p / f"{p}_full.md").read_text(encoding="utf-8", errors="replace")
        self.spans = [(m.start(), m.end()) for m in re.finditer(r"<table.*?</table>", self.raw, flags=re.S | re.I)]

    def body(self, k, c):
        """The column's body cells (from the head reader's first record), flattened."""
        g = self.grids.get(k)
        if g is None or c >= g.ncols:
            return []
        out = []
        for r in range(min(self.first.get(k, 1), g.nrows), g.nrows):
            x = g.at(r, c)
            if x and x.c == c:
                t = flat(x.text)
                if t:
                    out.append(t)
        return out

    def header(self, k, c):
        g = self.grids.get(k)
        if g is None or c >= g.ncols:
            return ""
        head = []
        for r in range(min(self.first.get(k, 1), g.nrows)):
            x = g.at(r, c)
            if x and flat(x.text) and flat(x.text) not in head:
                head.append(flat(x.text))
        return " / ".join(head)

    def cells_with(self, k, c, code, whole=()):
        """Body cells that are the code, or hold it as one part of a list cell (a list cell that is itself one of
        the gold's codes, such as 'M, P', belongs to that code only)."""
        fs = {f.lower() for f in v1.forms(code)}

        def same(x):
            return bool(fs & {f.lower() for f in v1.forms(x.strip())})
        return [t for t in self.body(k, c) if same(t) or (t not in whole and LIST.search(t)
                                                          and any(same(x) for x in LIST.split(t)))]


# --- quotes ----------------------------------------------------------------------------------------------------------

def quote_units(P, col):
    """{code: {quote: [uid, ...]}} for one gold column."""
    out = {}
    for code, e in col["codes"].items():
        out[code] = {q: [u["uid"] for u in P.units if key(q) in u["key"]] for q in e.get("quotes") or []}
    return out


def cmd_quotes(papers):
    head = fr.head_runs()
    G = gold(papers)
    res, bad = [], []
    for p in sorted({c["paper"] for c in G}):
        P = Paper(p, head)
        for col in (c for c in G if c["paper"] == p):
            qu = quote_units(P, col)
            res.append({"paper": p, "column": col["column"], "quotes": qu})
            bad += [(p, col["column"], code, q) for code, qs in qu.items() for q, us in qs.items() if not us]
        print(f"  {p:22s} done", flush=True)
    n = sum(len(qs) for r in res for qs in r["quotes"].values())
    L = [f"gold quotes mapped to units (safe cut): {n} quotes, {len(bad)} printed in no unit", ""]
    L += [f"  NOT FOUND {p} {c} {code!r}: {q!r}" for p, c, code, q in bad]
    write("QUOTES", L, res)
    return 1 if bad else 0


# --- baseline (step 0) -----------------------------------------------------------------------------------------------

def _load(f):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def production_value(dec, yn, names, k, c, cell):
    """(value, how) as full_run_v24's assembly would write the cell."""
    name = names.get((k, c))
    if name is not None and (yn.get(f"{k}:{name}") or {}).get("yes"):
        return ("Yes" if flat(cell) == flat(yn[f"{k}:{name}"]["yes"]) else "No"), "v18 yes/no"
    if f"{k}:{c}" in dec:
        return fr.decoded(dec, k, c, cell), "decoded"
    return cell, "no record"


def names_of(p, head):
    """(table index, column index) -> the plan's column name, and joined continuation tables -> the table they join."""
    try:
        tables = fr.tables_of(p, head)
    except Exception:
        return {}, {}
    names = {}
    for item in tables:
        t = item[0] if isinstance(item, tuple) else item          # build_tables gives (table, ...) pairs
        for col in t.columns:
            names[(t.table_index, col.index)] = col.name
    return names, {}


def where_decoded(dec, k, c, cells):
    """The table key under which the column was decoded: its own, else the nearest earlier table at the same column
    whose record holds one of its cells (a joined continuation, v12)."""
    if f"{k}:{c}" in dec:
        return k
    for k2 in range(k - 1, -1, -1):
        r = dec.get(f"{k2}:{c}")
        if r and any(x in (r.get("cells") or {}) for x in cells):
            return k2
    return None


def judge(e, code, value, cell):
    v = norm(value)
    if not v:
        return "review"
    st = e["status"]
    if st == "readable":
        return "kept right" if norm(value) == norm(cell) or norm(cell) in v else "review"
    if any(norm(f) == v for f in v1.forms(code)) or v == norm(cell):
        return "coded"
    if st == "convention":
        pos = code.strip() in ("1", "1.0")
        if v in (("yes", "present", "presence") if pos else ("no", "absent", "absence")):
            return "right"
        return "review"
    if v in ("yes", "no") and any(norm(g) == v for g in e.get("gt") or []):
        return "right"                                   # v18's Yes / No where the GT writes the same answer
    for ref in [e.get("meaning")] + list(e.get("gt") or []):
        r = norm(ref)
        if r and len(r) >= 3 and (r in v or (len(v) >= 3 and v in r)):
            return "right"
    return "review"


def cmd_baseline(papers):
    head = fr.head_runs()
    G = gold(papers)
    recs = []
    for p in sorted({c["paper"] for c in G}):
        P = Paper(p, head)
        dec = _load(PROD / "decode" / f"{p}.json")
        yn = _load(PROD / "yes_no" / f"{p}.json")
        names, _ = names_of(p, head)
        for col in (c for c in G if c["paper"] == p):
            k, c = tk(col["column"])
            cells = P.body(k, c)
            kd = where_decoded(dec, k, c, set(cells))
            for code, e in col["codes"].items():
                fs = {f.lower() for f in v1.forms(code)}
                mine = P.cells_with(k, c, code, set(col["codes"]))
                rows = len(mine)
                cellv = collections.Counter(mine).most_common(1)[0][0] if mine else code
                if kd is None and not ((yn.get(f"{k}:{names.get((k, c))}") or {}).get("yes")):
                    value, how = cellv, "no record"
                else:
                    value, how = production_value(dec, yn, names, kd if kd is not None else k, c, cellv)
                if fr.SPLIT_MARK in value:                    # a list cell decoded part by part: this code's part
                    parts = LIST.split(cellv)
                    pieces = value.split(fr.SPLIT_MARK)
                    hit = next((i for i, x in enumerate(parts) if x.strip().lower() in fs), None)
                    value = pieces[hit] if hit is not None and hit < len(pieces) else value.replace(fr.SPLIT_MARK, "; ")
                cls = "no record" if how == "no record" and e["status"] != "readable" else judge(e, code, value, cellv)
                recs.append({"paper": p, "column": col["column"], "code": code, "status": e["status"],
                             "meaning": e.get("meaning"), "gt": e.get("gt"), "cell": cellv, "rows": rows,
                             "value": value, "how": how, "class": cls, "decoded_under": kd})
        print(f"  {p:22s} {sum(r['paper'] == p for r in recs)} codes", flush=True)
    L = report_baseline(recs)
    write("BASELINE", L, recs)


def report_baseline(recs):
    L = ["step 0: the frozen production run (full_run_v24) scored by meaning on the decoding benchmark (gold "
         "2026-11-29); no model", ""]
    groups = [("printed meaning (defined, abbreviation, compound)", ("defined", "abbreviation", "compound")),
              ("convention (two-valued / one-hot)", ("convention",)), ("readable as printed", ("readable",)),
              ("not defined in the paper", ("not defined",)), ("set aside (in-row key)", ("set aside",))]
    for name, sts in groups:
        rs = [r for r in recs if r["status"] in sts]
        if not rs:
            continue
        c = collections.Counter()
        for r in rs:
            c[r["class"]] += r["rows"]
        tot = sum(c.values()) or 1
        L.append(f"  {name}: {len(rs)} codes, {tot} rows: " + ", ".join(
            f"{k} {v} ({100 * v / tot:.0f}%)" for k, v in c.most_common()))
    L += ["", "by paper (rows: right + kept right / coded / review / no record):"]
    for p in sorted({r["paper"] for r in recs}):
        c = collections.Counter()
        for r in recs:
            if r["paper"] == p:
                c[r["class"]] += r["rows"]
        L.append(f"  {p:22s} {c['right'] + c['kept right']:5d} / {c['coded']:5d} / {c['review']:5d} / {c['no record']:5d}")
    L += ["", "by column (codes: class; production's value):"]
    bycol = collections.defaultdict(list)
    for r in recs:
        bycol[(r["paper"], r["column"])].append(r)
    for (p, col), rs in sorted(bycol.items()):
        L.append(f"  {p} {col}: " + "; ".join(f"{r['code']}->{r['value'][:30]!r} [{r['class']}, {r['rows']}]" for r in rs))
    L += ["", "to judge by eye (class 'review'):"]
    L += [f"  {r['paper']} {r['column']} {r['code']!r} ({r['status']}; gold {r['meaning']!r}; GT {r['gt']}): "
          f"production {r['value'][:80]!r} [{r['how']}, {r['rows']} rows]" for r in recs if r["class"] == "review"]
    return L


# --- retrieval (step 1) ----------------------------------------------------------------------------------------------

def column_codes(P, k, c, col):
    """The codes the bundle is built for: the gold's, and the column's other code-like values (as R3abc reads them,
    a stand-in for QK)."""
    codes = list(col["codes"])
    for t in P.body(k, c):
        for part in [t] + (LIST.split(t) if LIST.search(t) else []):
            kind = lc.code_kind(part)
            if kind and part not in codes and not any(v1.same_form(part, x) for x in codes):
                codes.append(part)
    return codes


def shown(u, res):
    """The text a unit is shown with: whole, or the window of WINDOW + 300 characters that prints the most of the
    column's codes (it starts 200 characters before one of them)."""
    t = u["flat"]
    if len(t) <= WINDOW:
        return t
    starts = sorted({max(0, m.start() - 200) for rs in res.values() for rx in rs for m in rx.finditer(t)}) or [0]

    def score(a):
        w = t[a:a + WINDOW + 300]
        return sum(any(rx.search(w) for rx in rs) for rs in res.values())
    a = max(starts, key=lambda s: (score(s), -s))
    return t[a:a + WINDOW + 300]


WORD = re.compile(r"[A-Za-z][A-Za-z'’-]+")
LISTED = re.compile(r"([A-Za-z]{6,})\s*(?:[,/;]|\bor\b|\band\b)\s*([A-Za-z]{6,})")
CHANNELS = {
    "codes": "units that print a code; ranked by codes next to a word, codes printed, nearness (the proposal)",
    "codes+header": "as 'codes', then units that only share an informative word with the header",
    "header-ranked": "units that print a code; ranked first by informative header words shared, then as 'codes'",
    "header-ranked+abbrev": "as 'header-ranked', plus units whose words the codes abbreviate (letters only: 'poly' "
                            "the start of 'polylectic'; two one-letter codes the initials of two listed words), "
                            "an abbreviation counting as a code next to a word",
}


def abbreviated(codes, text):
    """The codes a unit's words abbreviate (geometry of letters, nothing judged): a code whose letter parts are each
    3+ letters, every part the start of a longer word ('poly'; 'endo.sma'); one-letter codes, two or more of them the
    initials of words listed together ('(oligolectic, polylectic)' for O, P)."""
    words = {w.lower() for w in WORD.findall(text)}
    out = []
    for code in codes:
        parts = re.sub(r"[^A-Za-z]+", " ", code).split()
        if parts and all(len(p) >= 3 for p in parts) and not re.fullmatch(r"[A-Z]{3,}", code):
            if all(any(w.startswith(p.lower()) and len(w) > len(p) + 1 for w in words) for p in parts):
                out.append(code)
    singles = {code.upper() for code in codes if re.fullmatch(r"[A-Za-z]", code)}
    if len(singles) >= 2:
        for m in LISTED.finditer(text):
            ini = {m.group(1)[0].upper(), m.group(2)[0].upper()}
            if len(ini & singles) == 2:
                out += [code for code in codes if code.upper() in ini and code not in out]
    return out


def candidates(P, k, c, codes, header, channel):
    res = {code: code_res(code) for code in codes}
    name = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", " ", header.split(" / ")[-1]) if header else ""
    words = lc.informative(name)        # the column's name without bracketed remarks ('(see supplementary material
    out = []                            # S1 for details)', units, a legend), whose words name no variable
    for u in P.units:
        if u["table"] == k and u["structure"] == "table row":
            continue                                     # a body row of the column's own table is data
        printed = [code for code, rs in res.items() if any(rx.search(u["flat"]) for rx in rs)]
        abbrev = abbreviated(codes, u["flat"]) if channel == "header-ranked+abbrev" else []
        overlap = len(lc.informative(u["flat"]) & words) if words else 0
        if not printed and not abbrev:
            if channel != "codes+header" or not overlap:
                continue
        explicit = [code for code in printed if next_to_word(code, u["flat"])]
        nr = lid.near(u, P.raw, P.spans)
        near = 2 if u["table"] == k else 1 if lid.own(nr, k) else 0
        out.append({"u": u, "printed": sorted(set(printed) | set(abbrev)), "explicit": sorted(set(explicit) | set(abbrev)),
                    "near": near, "tier": 1 if printed or abbrev else 0, "overlap": overlap, "text": shown(u, res)})
    if channel.startswith("header-ranked"):
        out.sort(key=lambda x: (-x["tier"], -x["overlap"], -len(x["explicit"]), -len(x["printed"]), -x["near"],
                                x["u"]["id"]))
    else:
        out.sort(key=lambda x: (-x["tier"], -len(x["explicit"]), -len(x["printed"]), -x["near"], x["u"]["id"]))
    return out


def bundle(cands, codes, units, chars):
    """Greedy by rank: a unit that prints a code not yet printed, until every code is printed or the budget is spent;
    then the next best units while the budget lasts."""
    take, left, used = [], set(codes), 0
    for x in cands:
        if len(take) >= units:
            break
        if (set(x["printed"]) & left or not x["printed"] and left) and used + len(x["text"]) <= chars:
            take.append(x)
            used += len(x["text"])
            left -= set(x["printed"])
    for x in cands:
        if len(take) >= units:
            break
        if x not in take and used + len(x["text"]) <= chars:
            take.append(x)
            used += len(x["text"])
    return take, used


def covered(take, quotes):
    keys = [key(q) for q in quotes]
    return any(any(q in key(x["text"]) for q in keys) for x in take)


def cmd_retrieval(papers):
    head = fr.head_runs()
    G = gold(papers)
    recs = []
    for p in sorted({c["paper"] for c in G}):
        P = Paper(p, head)
        for col in (c for c in G if c["paper"] == p):
            k, c = tk(col["column"])
            header = P.header(k, c)
            codes = column_codes(P, k, c, col)
            ev = {code: e["quotes"] for code, e in col["codes"].items() if e["status"] in EVIDENCE and e.get("quotes")}
            rows = {code: len(P.cells_with(k, c, code, set(col["codes"]))) for code in ev}
            for channel in CHANNELS:
                cands = candidates(P, k, c, codes, header, channel)
                r = {"paper": p, "column": col["column"], "channel": channel, "codes": len(codes),
                     "evidence_codes": len(ev), "candidates": len(cands), "budgets": {}, "codes_detail": {}}
                for units, chars in BUDGETS:
                    take, used = bundle(cands, codes, units, chars)
                    cov = {code: covered(take, qs) for code, qs in ev.items()}
                    r["budgets"][f"{units}/{chars}"] = {"units": len(take), "chars": used, "covered": cov,
                                                        "complete": all(cov.values()) if cov else None}
                take, used = bundle(cands, codes, 10 ** 6, 10 ** 9)   # no budget: when does the column complete?
                need = None
                if ev:
                    got, n_ch = set(), 0
                    for i, x in enumerate(take, 1):
                        n_ch += len(x["text"])
                        got |= {code for code, qs in ev.items() if covered([x], qs)}
                        if got == set(ev):
                            need = (i, n_ch)
                            break
                r["complete_at"] = need
                cand_uids = {x["u"]["uid"] for x in cands}
                for code, qs in ev.items():
                    ranks = [i for i, x in enumerate(cands, 1) if covered([x], qs)]
                    holders = [u["uid"] for u in P.units if any(key(q) in u["key"] for q in qs)]
                    r["codes_detail"][code] = {"rows": rows[code], "rank": ranks[0] if ranks else None,
                                               "holders": holders[:6],
                                               "holder_is_candidate": any(h in cand_uids for h in holders),
                                               "quote_shown": bool(ranks),
                                               "status": col["codes"][code]["status"]}
                recs.append(r)
        print(f"  {p:22s} done", flush=True)
    L = report_retrieval(recs)
    write("RETRIEVAL", L, recs)


def pct(a, b):
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "0/0"


def report_retrieval(recs):
    L = ["step 1: evidence coverage of the column bundles (code geometry only; no model)",
         "evidence = a unit whose shown text holds one of the code's gold quotes; set-aside codes (Chichorro's in-row "
         "keys) are counted apart", ""]
    for channel in CHANNELS:
        rs = [r for r in recs if r["channel"] == channel]
        L.append(f"channel '{channel}': {CHANNELS[channel]}")
        for b in [f"{u}/{c}" for u, c in BUDGETS]:
            codes = rows_c = rows_t = n_c = 0
            cols_c = cols_t = 0
            sizes = []
            for r in rs:
                bb = r["budgets"][b]
                sizes.append(bb["chars"])
                det = r["codes_detail"]
                live = {code: v for code, v in bb["covered"].items() if det[code]["status"] != "set aside"}
                for code, v in live.items():
                    codes += 1
                    n_c += v
                    rows_t += det[code]["rows"]
                    rows_c += det[code]["rows"] if v else 0
                if live:
                    cols_t += 1
                    cols_c += all(live.values())
            L.append(f"  budget {b:>9s} (passages/characters): codes {pct(n_c, codes)}, rows {pct(rows_c, rows_t)}, "
                     f"complete columns {pct(cols_c, cols_t)}; bundle characters median {statistics.median(sizes):.0f}, "
                     f"90th pct {sorted(sizes)[int(0.9 * (len(sizes) - 1))]:.0f}, max {max(sizes)} "
                     f"(approx. tokens / 4)")
        need = [r["complete_at"] for r in rs if r["complete_at"]]
        never = [r for r in rs if r["evidence_codes"] and not r["complete_at"]]
        if need:
            L.append(f"  columns complete with no budget: {len(need)} of {sum(1 for r in rs if r['evidence_codes'])}; "
                     f"passages needed median {statistics.median(n for n, _c in need):.0f}, max {max(n for n, _c in need)}; "
                     f"characters median {statistics.median(c for _n, c in need):.0f}, "
                     f"90th pct {sorted(c for _n, c in need)[int(0.9 * (len(need) - 1))]}, max {max(c for _n, c in need)}")
        L.append(f"  never complete: " + ", ".join(f"{r['paper']} {r['column']}" for r in never))
        L.append("")
    L.append("every code whose evidence misses the largest budget, channel 'codes' (why; rank of its first evidence "
             "unit among the candidates; units that hold its quotes):")
    big = f"{BUDGETS[-1][0]}/{BUDGETS[-1][1]}"
    for r in (x for x in recs if x["channel"] == "codes"):
        for code, v in r["budgets"][big]["covered"].items():
            if v:
                continue
            d = r["codes_detail"][code]
            why = ("its evidence does not print the code as a token (or is a body row of the column's own table)"
                   if not d["holder_is_candidate"] else
                   "the quote falls outside the unit's shown window" if not d["quote_shown"] else
                   f"ranked out (rank {d['rank']} of {r['candidates']})")
            L.append(f"  {r['paper']} {r['column']} {code!r} [{d['status']}, {d['rows']} rows]: {why}; holders {d['holders']}")
    for channel in [x for x in CHANNELS if x != "codes"]:
        for b in ("8/6000", big):
            gain, loss = [], []
            for r in (x for x in recs if x["channel"] == channel):
                rc = next(x for x in recs if x["channel"] == "codes" and (x["paper"], x["column"]) == (r["paper"], r["column"]))
                for code, v in r["budgets"][b]["covered"].items():
                    w = rc["budgets"][b]["covered"][code]
                    if v != w:
                        (gain if v else loss).append(f"{r['paper']} {r['column']} {code!r} ({r['codes_detail'][code]['rows']} rows)")
            L += ["", f"channel '{channel}' against 'codes' at {b}: recovers {len(gain)}, loses {len(loss)}"]
            L += [f"  + {g}" for g in gain] + [f"  - {x}" for x in loss]
    L += ["", "by column (channel 'codes', largest budget: codes covered / with evidence; candidates; complete at):"]
    for r in (x for x in recs if x["channel"] == "codes"):
        cov = r["budgets"][big]["covered"]
        L.append(f"  {r['paper']:20s} {r['column']:7s} {sum(cov.values())}/{len(cov)}  cand {r['candidates']:4d}  "
                 f"complete at {r['complete_at']}")
    return L


def write(name, L, data):
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y-%m-%d")
    (OUT / f"{name}_{stamp}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    (OUT / f"{name.lower()}_{stamp}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str),
                                                      encoding="utf-8")
    print("\n".join(L[:60]))


if __name__ == "__main__":
    cmd, rest = (sys.argv[1], set(sys.argv[2:])) if len(sys.argv) > 1 else ("quotes", set())
    sys.exit({"quotes": cmd_quotes, "baseline": cmd_baseline, "retrieval": cmd_retrieval}[cmd](rest) or 0)
