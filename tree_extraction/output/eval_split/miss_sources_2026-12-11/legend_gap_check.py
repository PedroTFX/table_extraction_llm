"""legend_gap_check.py — 2026-12-12 scratch, NO MODEL: where the legend entries behind the 'legend list' misses (owner
split P6a: the code reached no right entry) are lost. For each such missed GT row (a code in the cell, the GT's meaning):
  1 printed   is the code printed next to the meaning in the paper (table cell / list item / sentence), or the meaning
              printed without the code, or not printed as the GT words it
  2 unit      is that printed pair inside a passage the legend inventory cut ('units' of decode_key/inventory)
  3 offered   was that passage offered to the column (the decode record's units.offered)
  4 read      did the reader (gemma) write the entry from it (inventory 'categories': code + label from that unit)
The first step that fails is the row's cause. Rows, distinct entries (paper, column, code) and loss (misses only; each
also has a spurious twin of about the same loss) are counted.
usage (remote, cwd tree_extraction/src/v24): python legend_gap_check.py <trace.json> <run root> <score.json> <out.txt> [leave]
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import evaluate as ev

M = os.path.expanduser("~/model_tests/miss_trace")
src = open(f"{M}/miss_report.py").read()
ns = {"re": re}
exec(src[src.index("PROSE = "):src.index("papers = [p for p")], ns)
stage_of, PROSE = ns["stage_of"], ns["PROSE"]

trace = json.load(open(sys.argv[1]))["papers"]
ROOT = Path(sys.argv[2])
score = {r["paper"]: r for r in json.load(open(sys.argv[3]))}
OUT = sys.argv[4]
leave = set(sys.argv[5].split(",")) if len(sys.argv) > 5 else set()
N = lambda v: ev.normalize_value(v, False)
squash = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower())
papers = [p for p in trace if p not in leave and "rows" in trace[p] and p in score and p not in PROSE]
n = len(papers)


def load(f):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def is_p6a(r, dec):
    """The owner split's P6a: a J/K/N decoding miss whose right entry the decoder never had (no record, no entry,
    or only other entries); ranges and Yes/No apart."""
    lab = r["label"]
    s = stage_of(lab)[:1]
    if s not in "JKN" or "Yes / No" in lab or lab.startswith("copies"):
        return None
    pred = r.get("pred") or ["", "", None]
    pv = pred[2] if len(pred) > 2 else None
    rv, gv = N(pred[1]), N(r["value"])
    m_ = re.fullmatch(r"(.*\d.*?)\s*[-–]\s*(.*\d.*)", gv or "")
    if rv and m_ and rv in (N(m_.group(1)), N(m_.group(2))):
        return None
    if not pv or pv[0] is None:
        return (None, None, pred[1]) if s in "JK" else None
    k, c, _rr, cell, _out = pv
    d = dec.get(f"{k}:{c}")
    cr = ((d or {}).get("cells") or {}).get(cell)
    labels = [lab_ for o in ((cr or {}).get("options") or {}).values() for lab_ in (o.get("labels") or [])]
    right = any(squash(gv) and (squash(gv) in squash(x) or squash(x) in squash(gv)) for x in labels)
    if s == "N" and not labels:
        return None
    if d is None or cr is None or not labels or not right:
        return (k, c, cell)
    return None


def code_forms(code):
    """The cell's code and its plain forms: '0.0' -> '0', 'cavity[2]' -> 'cavity', '13.0^h' -> '13.0'."""
    c = str(code or "").strip()
    out = [c]
    c2 = re.sub(r"\[\d+\]|\^\S*|[*†‡§¶]+$", "", c).strip()
    if c2 and c2 not in out:
        out.append(c2)
    if re.fullmatch(r"-?\d+\.0+", c2):
        out.append(c2.split(".")[0])
    return [x for x in out if x]


def mtokens(m):
    return [w.lower() for w in re.findall(r"[A-Za-z]{3,}|\d+", str(m or ""))][:8]


def covers(win, toks):
    """At least 70% of the meaning's words appear in the window (MinerU garbles symbols and spaces)."""
    if not toks:
        return False
    w = win.lower()
    return sum(1 for t in toks if t in w) >= max(1, round(0.7 * len(toks)))


TAG = re.compile(r"<[^>]+>")


def pairs_in(text, code, meaning):
    """Positions where a form of the code is printed in a definition shape with the meaning's words: the meaning right
    after the code ('pl= polylectic', '0. No-nester', 'E: eggs', '(0) Monodomy', the next table cell), or right before
    it in brackets ('Day (ActDay)'). Visible text only (tags removed), so a table row counts as cell next to cell."""
    toks = mtokens(meaning)
    hits = []
    for c in code_forms(code):
        for mm in re.finditer(r"(?<![A-Za-z0-9.])" + re.escape(c) + r"(?![A-Za-z0-9])", text, flags=re.I):
            after = TAG.sub(" ", text[mm.end():mm.end() + 400])
            after = re.sub(r"\s+", " ", after)[:max(70, 12 * len(toks))]
            before = ""
            if text[max(0, mm.start() - 1):mm.start()] == "(":
                before = re.sub(r"\s+", " ", TAG.sub(" ", text[max(0, mm.start() - 400):mm.start()]))[-90:]
            if covers(after, toks) or (before and covers(before, toks)):
                a, b = max(0, mm.start() - 60), min(len(text), mm.end() + 140)
                hits.append((mm.start(), text[a:b]))
                if len(hits) >= 3:
                    return hits
    return hits


def find_printed(text, tables, code, meaning):
    """Where the paper prints the code with its meaning: 'table cell' / 'list item' / 'sentence'; else whether the
    meaning's words are printed at all."""
    toks = mtokens(meaning)
    if not toks:
        return "meaning empty", None
    hits = pairs_in(text, code, meaning)
    if hits:
        pos, win = hits[0]
        in_table = any(s <= pos < e for s, e in tables)
        line_start = text.rfind("\n", 0, pos) + 1
        line = text[line_start:pos + 12]
        if in_table:
            kind = "table cell"
        elif re.match(r"\s*(\(?\w{1,6}\)?[.):=]|[-*•]\s)", line):
            kind = "list item"
        else:
            kind = "sentence"
        return kind, re.sub(r"<[^>]+>", " ", win)
    found = covers(text, toks) and any(re.search(r"(?<![a-z])" + re.escape(t), text, re.I) for t in toks)
    return ("meaning printed, no code next to it" if found else "meaning not printed as the GT words it"), None


res, ent_seen = Counter(), defaultdict(set)
ENT = defaultdict(lambda: [0, 0.0])
loss, exs, per_paper = Counter(), defaultdict(list), defaultdict(Counter)
printed_kind = Counter()
for p in papers:
    s_ = score[p]
    den = 2 * s_["tp"] + s_["fn"] + s_["fp"]
    w = 1 / den / n
    dec = load(ROOT / "full_run_v24" / "decode" / f"{p}.json")
    inv = load(ROOT / "decode_key" / "inventory" / f"{p}.json")
    units = {u["id"]: u for u in (inv.get("units") or [])}
    cats = inv.get("categories") or []
    md = (_paths.PAPERS / p / f"{p}_full.md")
    text = md.read_text(encoding="utf-8", errors="replace") if md.exists() else ""
    tables = [(m.start(), m.end()) for m in re.finditer(r"<table.*?</table>", text, flags=re.S | re.I)]
    cache = {}
    for r in trace[p]["rows"]:
        hit = is_p6a(r, dec)
        if hit is None:
            continue
        k, c, cell = hit
        code, meaning = str(cell or "").strip(), r["value"]
        key = (code.lower(), squash(meaning), k, c)
        if key not in cache:
            if not re.search(r"[A-Za-z]{2,}", meaning or ""):
                cache[key] = ("0 the GT value is a number or empty: a value mismatch, not a legend entry", "", None)
            else:
                kind, win = find_printed(text, tables, code, meaning) if code else ("no source cell", None)
        if key not in cache:
            if win is None:
                why = "1 not printed as a code-meaning pair: " + kind
            else:
                printed_kind[kind] += 1
                mN, cN = squash(meaning), code.lower()
                in_units = [uid for uid, u in units.items() if pairs_in(u.get("text") or "", code, meaning)]
                forms = {f.lower() for f in code_forms(code)}
                offered = set(((dec.get(f"{k}:{c}") or {}).get("units") or {}).get("offered") or [])
                if not in_units:
                    why = f"2 printed ({kind}), never cut into an inventory passage"
                elif not offered & set(in_units):
                    why = f"3 in a passage ({', '.join(in_units[:2])}), not offered to the column"
                else:
                    u_ok = offered & set(in_units)
                    read = [e for e in cats if e.get("unit") in u_ok and str(e.get("code", "")).lower() in forms]
                    right = [e for e in read if covers(f"{e.get('label')} {e.get('term')}", mtokens(meaning))]
                    if not read:
                        why = "4 passage offered, the reader wrote no entry for this code"
                    elif not right:
                        why = "4 passage offered, the reader wrote this code with another meaning"
                    else:
                        why = "5 entry written and offered, not matched to the cell (code form / filter)"
            cache[key] = (why, kind, win)
        why, kind, win = cache[key]
        fam = why.split(" ")[0] + " " + why.split(":")[0][2:] if why.startswith("1") else why
        res[why] += 1
        loss[why] += w
        ENT[(p, code, meaning, why, kind)][0] += 1
        ENT[(p, code, meaning, why, kind)][1] += w
        ent_seen[why].add((p, key))
        per_paper[why][p] += 1
        if len(exs[why]) < 60 and not any(e[0] == p and e[1] == code for e in exs[why]):
            exs[why].append((p, code, meaning, r["trait"], (win or "")[:150]))

L = ["Legend-list misses (owner split P6a) traced to the step that loses the entry — gemma end-to-end run (2026-12-11),",
     f"tables only, {n} papers (prose papers and {', '.join(sorted(leave)) or '-'} left out). Loss = misses only; each "
     "missed value also has a spurious twin of about the same loss (owner split: P6a 0.0202 misses + 0.0143 twins).", "",
     f"{'step that loses it':86s} {'rows':>6} {'entries':>8} {'loss':>7}"]
for why in sorted(res, key=lambda w_: w_):
    L.append(f"{why:86s} {res[why]:>6,} {len(ent_seen[why]):>8,} {loss[why]:>7.4f}")
L.append(f"{'total':86s} {sum(res.values()):>6,} {sum(len(v) for v in ent_seen.values()):>8,} {sum(loss.values()):>7.4f}")
L += ["", "Where the printed pairs sit: " + ", ".join(f"{k} {v}" for k, v in printed_kind.most_common()), "",
      "PAPERS AND EXAMPLES (paper: code = GT meaning (trait) | the printed text around it)"]
for why in sorted(res):
    L.append(f"== {why}")
    L.append("   " + ", ".join(f"{p} {k}" for p, k in per_paper[why].most_common(8)))
    for e in exs[why][:6]:
        L.append(f"   e.g. {e[0]}: {e[1][:14]!r} = {e[2][:40]!r} ({e[3][:28]})" + (f" | {e[4]!r}" if e[4] else ""))
open(OUT, "w").write("\n".join(L) + "\n")
json.dump({"entries": [[p, c, m, why, kind, v[0], v[1]] for (p, c, m, why, kind), v in ENT.items()]},
          open(OUT.replace(".txt", ".json"), "w"), ensure_ascii=False)
print("\n".join(L))
