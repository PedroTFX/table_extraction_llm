"""
column_reader3.py — step C of the reader revision (2026-11-29, after READER2_RESULTS_2026-11-29.md): the abbreviation
interpretation change, measured on the base reader with the check tightened first. The bundles (decode_bench channel
'header-ranked+abbrev', 8 passages / 6,000 characters), the gold, the model (v1.GEMMA), temperature 0, sequential
calls and the criteria C1–C4 of column_reader.py are unchanged. column_reader.py and column_reader2.py stay frozen.
Nothing is built into the pipeline; held_b is untouched.

check v3 (no model) is check v2 with two tightenings. Neither accepts anything check v2 refused, except the codes of
parts below, which check v2 could not read at all.
  item start    A meaning linked to its code by check v2's 'meaning (… CODE)' shape ('pollinator bees (rank 1)')
                must start where its item starts. The unit's text before the meaning must end with the unit's
                start, a delimiter (; : . ( [ | = / • &), a closing bracket (optionally followed by ',' or ';'),
                a dash, or 'and' / 'or'. A bare comma does not count, because the commas inside one item ('primary
                predators feeding on Hemiptera, Lepidoptera, … (rank 2)') are not item starts. A tail cut from an
                item ('nesting (including …; rank 1)' from 'below-ground nesting (…)') is refused.
                The same rule everywhere (check v1's backward adjacency and the naming clause too: 'v3+item' in the
                test) was tried first, with no model. It refused 45 more of the gold's generated tails, but also 7
                right pairings: a first item is introduced by ordinary words ('consist of insectivores (I)', 'while
                shredders (Shr)', 'Similarly, species that … are referred as I, D'), and structure alone can't tell
                an introducer from the cut-off start of an item. So it is kept for the shape check v2 added (where it
                costs no right pairing), and the tails of the older shapes stay a known gap. The check can't see
                across units either: a paragraph split upstream (a page break) shows its second half as a unit
                start.
  abbreviation  The base rule (one letter: the meaning's initial; else the code's letters start the meaning's words)
                is kept as a condition and disciplined, following the review. The meaning must be one category, not
                a variable's name or a whole description:
                  - the meaning holds no list separator or bracket;
                  - it is printed as one whole item of a list in the quote's clause: a list of at least two siblings
                    (split at ',' '/' 'and' 'or', within one bracket level and between ':' ';' and spaced dashes), or
                    the only item of a bracket;
                  - no sibling of that list fits the code's letters as well.
                'pollen specialization (oligolectic, polylectic)' and 'pollen specialization' are refused as the
                meaning of P; 'polylectic' is accepted.
                A code of parts ('endo.sma'): each part must start exactly one distinct word of the clause, that
                word printed in such a list. The meaning's words must be exactly the parts' words, in any order:
                'small endocoprids' from 'large, medium, and small paracoprids, telecoprids, endocoprids, and
                kleptocoprids'. A part that is a word of its own and not printed ('big' for 'large') can't be
                established.
C       The base prompt with its abbreviation paragraph replaced by a disciplined one. The meaning of an abbreviation
        is the one category the code's letters abbreviate, copied from the passage; never the variable's name nor
        the whole list; a code of parts takes one category from each list. The new example is made up and checked
        against every paper. It shares its shape with Noriega2023's codes, so C's effect there is an in-benchmark
        result.
Reported apart:
  - base+v3: the base run's answers with check v3, which isolates the check's effect;
  - C: the new prompt's answers with check v3. C's raw readings against base's isolate the prompt's effect.

    python column_reader3.py checktest [papers]           no model -> READER_CHECK_V3_<date>.txt
    python column_reader3.py rescore-base <base run.json> check v3 on the base run's combined answers
    python column_reader3.py run [papers]                 gemma, variant C -> reader2_C_<stamp>.json
    python column_reader3.py score <run.json>             (column_reader2's scoring, criteria unchanged)
    python column_reader3.py reader <base|C|Q> <model> [papers]  a prompt with check v3 on any model (2026-11-30);
                                                      Q = the base prompt with a stricter quote contract
    python column_reader3.py regold <run.json> <tag>      an earlier run scored on the current gold (db.GOLD)
    python column_reader3.py reader-struct <base> <model>   step 3A (2026-12-01): the same reader on the structured
                                                          bundles of source_structure (frozen). Fixed before the run:
                                                          criteria C1–C4 of column_reader.py on gold 2026-12-01 (201
                                                          codes, 7,836 rows; Uemori2022 t3c6 'conflicting', apart);
                                                          compared with the flat runs of 2026-11-30 rescored on the
                                                          same gold; raw readings and accepted outputs reported apart;
                                                          Tonelli, Vidal, Wallon and Uemori examined case by case.
"""
from __future__ import annotations

import collections
import json
import re
import sys
import time
from pathlib import Path

import _paths
import column_reader as cr
import column_reader2 as cr2
import decode_bench as db
import decoder as v1
import full_run_v24 as fr

OUT = db.OUT
CHANNEL = cr2.CHANNEL
EXAMPLES = cr.EXAMPLES + ["small or large, emergent or submerged plants"]

ABBREV_BASE = ('A code may abbreviate a category the passage names without printing the code: for a code "subm" and a '
               'passage "growth form: emergent, submerged or floating", the meaning is "submerged" and the quote is '
               '"emergent, submerged or floating".')
ABBREV_C = ('A code may abbreviate a category the passage names without printing the code. Its meaning is then the one '
            'category whose words the code\'s letters abbreviate, copied from the passage: for a code "subm" and a '
            'passage "growth form: emergent, submerged or floating", the meaning is "submerged" and the quote is '
            '"emergent, submerged or floating". The meaning is never the name of the variable ("growth form"), nor the '
            'whole list or description. A code made of parts abbreviates one category from each list the passage '
            'prints: for a code "subm.lar" and a passage "small or large, emergent or submerged plants", the meaning is '
            '"large submerged" and the quote is "small or large, emergent or submerged plants".')
assert ABBREV_BASE in cr.PROMPT
PROMPT_C = cr.PROMPT.replace(ABBREV_BASE, ABBREV_C)


# --- check v3 --------------------------------------------------------------------------------------------------------

ITEM_START = re.compile(r"(?:^|[;:.(\[|=•/&]|\)\s*[,;]?|\s[-–—]|[–—]|\b(?:and|or))\s*$", re.I)
SEP = re.compile(r"[,/]|\b(?:and|or)\b", re.I)
FWD, BWD = re.compile(rf"^{cr.FORWARD}$"), re.compile(rf"^{cr.BACKWARD}$")


def _locate(quote, text):
    """Spans of the quote in text, whitespace and case forgiven (as db.key compares them)."""
    chars = [re.escape(ch) for ch in quote if not ch.isspace()]
    if not chars:
        return []
    return [m.span() for m in re.finditer(r"\s*".join(chars), text, re.I)]


def _at(quote, qpos, text, start):
    """The index in text of quote[qpos], the quote being printed from text[start]."""
    n = sum(1 for ch in quote[:qpos] if not ch.isspace())
    i = start
    while n and i < len(text):
        n -= not text[i].isspace()
        i += 1
    while i < len(text) and text[i].isspace():
        i += 1
    return i


def _printed(a, take, quote):
    """(unit text, start, end) of each printing of the quote in the cited passage's unit (else every passage's):
    the whole unit, since a bundle passage can be a window of it."""
    m = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
    xs = [take[int(m.group(1)) - 1]] if m and 1 <= int(m.group(1)) <= len(take) else list(take)
    out = []
    for x in xs:                                         # the whole unit, then the passage as shown (with its
        texts = [x["u"]["flat"]] if x.get("u") else []   # structural context, when it has one)
        if x.get("text") and not any(x["text"] in t for t in texts):   # only a passage with context adds text:
            texts.append(x["text"])                                      # a window of the unit stays as before
        for t in texts:
            out += [(t, s, e) for s, e in _locate(quote, t)]
    return out


def _pm_v1(meaning, quote):
    pm = cr._pos_text(meaning, quote)
    words = re.findall(r"\S+", meaning)
    for n in (3, 2):
        if not pm and len(words) > n:
            pm = cr._pos_text(" ".join(words[:n]), quote)
    return pm


def _links(code, meaning, quote, others):
    """-> (a forward link exists, [(start, kind) of meanings linked before their code]), for the shapes of checks v1
    and v2. kind: 'adjacent' (check v1), 'rank' ('meaning (… CODE)'), 'naming' (the naming clause)."""
    fwd, back = False, []
    for cs, ce in cr._pos_code(code, quote, others):
        forward_only = bool(re.match(r"\s*(?:[=:–—]|\.\s)", quote[ce:]))
        for ms, me in _pm_v1(meaning, quote):                          # check v1's adjacency
            gap = quote[ce:ms]
            if ms >= ce and FWD.match(gap) and not re.search(r"\)\s*[,;]", gap):
                fwd = True
            if not forward_only and cs >= me and BWD.match(quote[me:cs]):
                back.append((ms, "adjacent"))
        for ms, me in cr._pos_text(meaning, quote):                    # check v2's shapes
            if ms >= ce and re.fullmatch(r"\s*\(\s*", quote[ce:ms]) and re.match(r"\s*\)", quote[me:]):
                fwd = True                                             # 'CODE (meaning)'
            m = re.match(r"\s*\(([^()]*)\)", quote[me:])
            if m and me + m.start(1) <= cs and ce <= me + m.end(1) and not quote[ce:me + m.end(1)].strip():
                back.append((ms, "rank"))                              # 'meaning (… CODE)'
            if cs >= me and re.fullmatch(r"\s+(?:[a-z]+\s+){1,4}", quote[me:cs]) \
                    and re.match(r"\s*(?:$|[;,]|\.(?:\s*$|\s+[A-Z]))", quote[ce:]):
                back.append((ms, "naming"))                            # the naming clause
    return fwd, back


def _item_start(a, take, quote, ms):
    return any(ITEM_START.search(t[:_at(quote, ms, t, s)]) for t, s, e in _printed(a, take, quote))


def _clause(t, s, e):
    """The clause around t[s:e]: from the last ';' or sentence end before it to the first one after it."""
    a = 0
    for m in re.finditer(r";|\.(?=\s)", t[:s]):
        a = m.end()
    m = re.search(r";|\.(?=\s|$)", t[e:])
    return t[a:e + m.start() if m else len(t)]


def _lists(clause):
    """The clause's lists: (items, bracketed), split at brackets, ':' and ';', items at ',' '/' 'and' 'or'."""
    out, depth, buf = [], 0, []
    for ch in re.sub(r"\s[–—-]\s", ";", clause):
        if ch in "([)]:;":
            out.append(("".join(buf), depth > 0))
            buf = []
            depth = depth + 1 if ch in "([" else max(0, depth - 1) if ch in ")]" else depth
        else:
            buf.append(ch)
    out.append(("".join(buf), depth > 0))
    res = []
    for g, br in out:
        items = [x for x in (db.norm(y) for y in SEP.split(g)) if x]
        if items:
            res.append((items, br))
    return res


def abbreviation_ok(code, meaning, a, take, quote):
    """One code, one category: a whole item of a printed list (two or more siblings, or the only item of a bracket),
    no sibling fitting the code's letters as well."""
    if re.search(r"[,;()\[\]/]", meaning) or re.search(r"\b(?:and|or)\b", meaning, re.I):
        return False, "the meaning is a list or a description, not one category"
    nm = db.norm(meaning)
    for t, s, e in _printed(a, take, quote):
        for items, br in _lists(_clause(t, s, e)):
            if nm in items and (len(items) >= 2 or br):
                if any(x != nm and cr.abbreviates(code, x) for x in items):
                    return False, "the code's letters fit another category of the list"
                return True, "one category of a printed list"
    return False, "not printed as one category of a list"


def composite_ok(code, meaning, a, take, quote):
    """A code of parts: each part starts exactly one distinct word of the clause, printed in a list; the meaning's
    words are exactly the parts' words."""
    parts = re.sub(r"[^A-Za-z]+", " ", code).lower().split()
    mw = set(db.norm(meaning).split())
    if len(parts) < 2 or not mw:
        return False, "not a code of parts"
    for t, s, e in _printed(a, take, quote):
        cl = _clause(t, s, e)
        words = set(db.norm(cl).split())
        listed = {w for items, br in _lists(cl) if len(items) >= 2 or br for x in items for w in x.split()}
        got = []
        for p in parts:
            c = {w for w in words if w.startswith(p)}
            if len(c) != 1:
                break
            w = c.pop()
            if w not in mw or w not in listed or w in got:
                break
            got.append(w)
        else:
            if set(got) == mw:
                return True, "one category per part"
    return False, "the parts do not each abbreviate one printed category"


def check_v3(a, take, others=(), item_start=("rank",)):
    """check v2, with the item start (for the link kinds named) and the disciplined abbreviation rule."""
    ok, why = cr2.check_v2(a, take, others)
    code, meaning, quote = a.get("code", ""), db.flat(a.get("meaning")), db.flat(a.get("quote"))
    if ok and why == "abbreviation":
        o, w = abbreviation_ok(code, meaning, a, take, quote)
        return (True, f"abbreviation: {w}") if o else (False, f"abbreviation refused: {w}")
    if not ok and why in ("meaning not in the quote", "code and meaning not linked in the quote") \
            and not cr._pos_code(code, quote, others):
        o, w = composite_ok(code, meaning, a, take, quote)
        return (True, f"abbreviation: {w}") if o else (False, why)
    if ok and why in ("adjacent", "meaning (... code)", "naming clause"):
        fwd, back = _links(code, meaning, quote, others)
        if fwd or not back or any(k not in item_start or _item_start(a, take, quote, ms) for ms, k in back):
            return ok, why
        return False, "the meaning does not start its item"
    return ok, why


def check_v3_item(a, take, others=()):
    """check v3 with the item start for every link before the code (tried first, not used: see the docstring)."""
    return check_v3(a, take, others, item_start=("adjacent", "rank", "naming"))


# --- checktest (no model) --------------------------------------------------------------------------------------------

NORIEGA_Q = "large, medium, and small paracoprids, telecoprids, endocoprids, and kleptocoprids"
# hand-built cases: (paper, column, code, meaning, quote, right pairing?)
FORMATS3 = [
    # item start: tails cut from an item, inside one unit ('meaning (… CODE)')
    ("Uemori2022", "t3c5", "1", "nesting", "below-ground nesting (including parasitoids of soil insects; rank 1)", False),
    ("Uemori2022", "t3c1", "3", "predators feeding Araneae, Diptera, and predator Hymenoptera",
     "hyper predators feeding Araneae, Diptera, and predator Hymenoptera (rank 3)", False),
    ("Uemori2022", "t3c1", "3", "Diptera, and predator Hymenoptera",
     "hyper predators feeding Araneae, Diptera, and predator Hymenoptera (rank 3)", False),
    # tails linked by check v1's backward adjacency or the naming clause: refused only by the item start everywhere
    # ('v3+item'), which costs right pairings (see the docstring): the known gap
    ("Lizee2016", "t6c4", "TG", "generalists", "typical generalists (TG) which are multivoltine species", False),
    ("Keller1998", "t1c4", "M, P", "colonies",
     "Species that commonly have both monogyne and polygyne colonies are referred as M, P", False),
    # the base run's truncated answer: its unit starts at 'Hemiptera' (the paragraph is split by a page break
    # upstream), so the item start can't be seen; listed to show the limit
    ("Uemori2022", "t3c1", "2", "Hemiptera, Lepidoptera, Orthoptera, and pollinator Hymenoptera",
     "Hemiptera, Lepidoptera, Orthoptera, and pollinator Hymenoptera (rank 2)", False),
    # abbreviations: one category, not the variable's name or its description
    ("Normandin2017", "t8c4", "P", "pollen specialization (oligolectic, polylectic)",
     "pollen specialization (oligolectic, polylectic)", False),
    ("Normandin2017", "t8c4", "P", "pollen specialization", "pollen specialization (oligolectic, polylectic)", False),
    ("Normandin2017", "t8c4", "P", "polylectic", "pollen specialization (oligolectic, polylectic)", True),
    ("Normandin2017", "t8c4", "O", "oligolectic", "pollen specialization (oligolectic, polylectic)", True),
    ("Normandin2017", "t8c4", "O", "polylectic", "pollen specialization (oligolectic, polylectic)", False),
    ("Forrest2015", "t4c10", "poly", "polylectic", "Lecty (oligolectic or polylectic)", True),
    ("Forrest2015", "t4c10", "poly", "Lecty", "Lecty (oligolectic or polylectic)", False),
    ("Taillefer2018", "t15c3", "G", "Generalist", "Spe/Gen: Specialist/ Generalist", True),
    ("Vidal2023", "t11c7", "SD", "strictly diurnal", "diurnality (strictly diurnal)", True),
    # codes of parts
    ("Noriega2023", "t7c11", "endo.sma", "small endocoprids", NORIEGA_Q, True),
    ("Noriega2023", "t7c11", "para.med", "medium paracoprids", NORIEGA_Q, True),
    ("Noriega2023", "t7c11", "klep.sma", "small kleptocoprids", NORIEGA_Q, True),
    ("Noriega2023", "t7c11", "para.sma", "small paracoprids", NORIEGA_Q, True),
    ("Noriega2023", "t7c11", "endo.sma", "endocoprids", NORIEGA_Q, False),
    ("Noriega2023", "t7c11", "endo.sma", "small paracoprids", NORIEGA_Q, False),
    ("Noriega2023", "t7c11", "endo.sma", "medium endocoprids", NORIEGA_Q, False),
    ("Noriega2023", "t7c11", "endo.sma", "small endocoprids kleptocoprids", NORIEGA_Q, False),
    # a part that is a word of its own, not printed: right in meaning, can't be established (a limit)
    ("Noriega2023", "t7c11", "para.big", "large paracoprids", NORIEGA_Q, True),
]


def _cases(cases, cache, head, G, L, checks):
    bad = 0
    for p, col, code, meaning, quote, good in cases:
        if p not in cache:
            cache[p] = db.Paper(p, head)
        u = next((x for x in cache[p].units if db.key(quote) in x["key"]), None)
        if u is None:
            L.append(f"  QUOTE NOT PRINTED {p} {col} {code!r}: {quote[:80]!r}")
            bad += 1
            continue
        a = {"code": code, "status": "stated", "meaning": meaning, "quote": quote, "passage": "P1"}
        take = [{"text": u["flat"], "u": u}]
        res = [(n, *f(a, take, list(G[(p, col)]["codes"]))) for n, f in checks]
        o3 = res[-1][1]
        bad += o3 != good
        L.append(f"  {'ok ' if o3 == good else 'BAD'} {'right' if good else 'wrong'} {p} {col} {code!r} = {meaning[:44]!r}: "
                 + ", ".join(f"{n} {'accept' if o else 'refuse'}" for n, o, w in res[:-1])
                 + f", v3 {'accept' if o3 else 'refuse'} ({res[-1][2]})")
    return bad


def cmd_checktest(papers):
    head = fr.head_runs()
    G = {(c["paper"], c["column"]): c for c in db.gold()}
    checks = [("v1", cr2._check_v1), ("v2", cr2.check_v2), ("v3+item", check_v3_item), ("v3", check_v3)]
    cache, L = {}, []
    # 1. check v2's hand-built formats, unchanged
    L.append("check v2's hand-built formats, with check v3 (no model):")
    fm = [x for x in cr2.FORMATS if not papers or x[0] in papers]
    b = _cases(fm, cache, head, G, L, checks)
    L.append(f"  {len(fm) - b} of {len(fm)} as expected")
    # 2. the new cases
    L += ["", "new hand-built cases (item start, abbreviations, codes of parts):"]
    f3 = [x for x in FORMATS3 if not papers or x[0] in papers]
    b = _cases(f3, cache, head, G, L, checks)
    L.append(f"  {len(f3) - b} of {len(f3)} as expected")
    # 3. tails of the gold's right pairings, generated: every printed gold meaning of two or more words, cut after
    #    each of its words, with the same quote, must be refused; the whole meaning must stay accepted
    L += ["", "tails of the gold's right pairings (generated, no model):"]
    tally, fails = collections.Counter(), []
    Gs = [c for c in db.gold(papers) if (c["paper"], c["column"]) not in cr.SKIP]
    for p in sorted({c["paper"] for c in Gs}):
        if p not in cache:
            cache[p] = db.Paper(p, head)
        P = cache[p]
        for col in (c for c in Gs if c["paper"] == p):
            for code, e in col["codes"].items():
                if e["status"] != "defined" or not e.get("meaning"):
                    continue
                seen = set()
                for q in e["quotes"]:
                    for u in P.units:
                        for s, t in cr._pos_text(q, u["flat"]):
                            span = u["flat"][s:t]
                            full = cr.printed_meaning(e, span)
                            if not full or (u["uid"], span) in seen:
                                continue
                            seen.add((u["uid"], span))
                            take = [{"text": u["flat"], "u": u}]
                            words = full.split()
                            for mean, good in [(full, True)] + [(" ".join(words[i:]), False) for i in range(1, len(words))]:
                                if not db.norm(mean) or db.norm(mean) == db.norm(code):
                                    continue
                                a = {"code": code, "status": "stated", "meaning": mean, "quote": span, "passage": "P1"}
                                for n, f in checks:
                                    o, w = f(a, take, list(col["codes"]))
                                    tally[(n, good, o)] += 1
                                    if n == "v3" and o != good:
                                        fails.append(f"    {p} {col['column']} {code!r} = {mean[:50]!r} ({'whole' if good else 'tail'}) "
                                                     f"-> {'accepted' if o else 'refused: ' + w}; quote {span[:90]!r}")
    for good in (True, False):
        L.append(f"  {'whole meanings accepted' if good else 'tails refused':24s} " + ", ".join(
            f"{n} {tally[(n, good, good)]}/{tally[(n, good, True)] + tally[(n, good, False)]}" for n, _ in checks))
    L += fails
    # 4. the gold-derived two-code challenge set (column_reader's self-test), with v3
    sf = OUT / f"READER_SELFTEST_{time.strftime('%Y-%m-%d')}.txt"
    before = sf.read_bytes() if sf.exists() else None
    orig = cr.check
    cr.check = check_v3
    try:
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            cr.cmd_selftest(papers)
        rep = sf.read_text(encoding="utf-8").splitlines()
        L += ["", "the gold-derived challenge set (two codes of one column in one span) with check v3:"] + \
             ["  " + x for x in rep[:1]] + rep[2:]
    finally:
        cr.check = orig
        if before is None:
            sf.unlink(missing_ok=True)
        else:
            sf.write_bytes(before)
    # 5. the prompt's new example is printed in no paper
    hits = examples_printed()
    L += ["", f"prompt examples printed in papers: {hits if hits else 'none'}"]
    (OUT / f"READER_CHECK_V3_{time.strftime('%Y-%m-%d')}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def examples_printed():
    hits = []
    for f in sorted(_paths.PAPERS.glob("*/*_full.md")):
        t = f.read_text(encoding="utf-8", errors="replace")
        hits += [(f.parent.name, e) for e in EXAMPLES if e in t]
    return hits


# --- rescore the base run with check v3 -----------------------------------------------------------------------------

def cmd_rescore_base(base_file):
    head = fr.head_runs()
    B = json.loads(Path(base_file).read_text(encoding="utf-8"))
    G = {(c["paper"], c["column"]): c for c in db.gold()}
    runs, cache = [], {}
    for r in B["runs"]:
        if r["condition"] != "combined":
            continue
        p = r["paper"]
        if p not in cache:
            cache[p] = db.Paper(p, head)
        P = cache[p]
        col = G[(p, r["column"])]
        k, c = db.tk(r["column"])
        take = [{"text": db.shown(u, {code: db.code_res(code) for code in db.column_codes(P, k, c, col)}), "u": u}
                for uid in r["bundle"] for u in P.units if u["uid"] == uid]
        per = {}
        for code, d in r["codes"].items():
            a = dict(d["answer"], code=code)
            ok, why = check_v3(a, take, list(col["codes"])) if a.get("status") else (False, "no answer")
            per[code] = dict(d, check=ok, pairing_ok=ok, why=why)
        runs.append(dict(r, condition="base+v3", codes=per))
    f = OUT / f"reader2_base+v3_{B['stamp']}.json"
    f.write_text(json.dumps(dict(B, stamp=f"base+v3_{B['stamp']}", runs=runs), indent=1, ensure_ascii=False),
                 encoding="utf-8")
    cr2.cmd_score(f)


# --- run C -----------------------------------------------------------------------------------------------------------

QUOTE_BASE = ('- quote: the shortest piece of that passage that shows the code with its meaning, copied character for '
              'character, e.g. "K = karst slope", "rocky scree (RS)" or "3. three broods per season" ("" if not stated)')
QUOTE_Q = ('- quote: the shortest piece of that passage that shows the code with its meaning, copied character for '
           'character as one unbroken stretch of the passage: begin and end where the passage prints those characters, '
           'add nothing (no variable name, label or punctuation the passage does not print at that place) and leave '
           'nothing out in between. For the passage "Habitat: K = karst slope, M = meadow", the quote for M is '
           '"M = meadow", not "Habitat: M = meadow". Other examples: "rocky scree (RS)", "3. three broods per season" '
           '("" if not stated)')
assert QUOTE_BASE in cr.PROMPT
PROMPT_Q = cr.PROMPT.replace(QUOTE_BASE, QUOTE_Q)        # 2026-11-30: the base prompt, the quote contract only
EXAMPLES += ["Habitat: K = karst slope, M = meadow", "Habitat: M = meadow"]
PROMPTS = {"C": PROMPT_C, "base": cr.PROMPT, "Q": PROMPT_Q}


def prompt_for(P, k, c, col, take, variant="C", header=None, caption=None):
    cnt = collections.Counter(P.body(k, c))
    values = ", ".join(f"{v[:30]} ({n})" for v, n in cnt.most_common(20))
    cap = cr.caption_of(P, k) if caption is None else caption
    passages = "\n".join(f"P{i} ({cr.where(x['u'])}): {x['text']}" for i, x in enumerate(take, 1))
    return PROMPTS[variant].format(header=(P.header(k, c) if header is None else header) or "(no header printed)",
                                   caption=f"Table caption: {cap}\n" if cap else "", values=values,
                                   examples=cr.examples(P, k, c), passages=passages or "(none)",
                                   codes=", ".join(f'"{code}"' for code in col["codes"]))


def chat(prompt, model, timeout=900):
    """One request to the model, as column_reader.chat (its schema, temperature 0, 16k context), any model."""
    import urllib.error
    import urllib.request
    body = {"model": model, "stream": False, "format": cr.SCHEMA, "think": False,
            "messages": [{"role": "user", "content": prompt}], "options": {"temperature": 0, "num_ctx": 16384}}
    for attempt in range(3):
        try:
            req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                res = json.loads(r.read())
            usage = {k: res.get(k) for k in ("prompt_eval_count", "eval_count", "total_duration")}
            try:
                return json.loads(res.get("message", {}).get("content", "")), usage
            except json.JSONDecodeError:
                return None, usage
        except urllib.error.HTTPError as ex:
            msg = ex.read().decode(errors="replace")
            if "think" in msg and "think" in body:       # a model with no thinking switch
                body.pop("think")
                continue
            if attempt == 2:
                raise RuntimeError(msg)
            time.sleep(10 * (attempt + 1))
        except Exception:
            if attempt == 2:
                raise
            time.sleep(10 * (attempt + 1))


def cmd_run(papers, variant="C", model=None, structured=False):
    """variant 'C' (the disciplined abbreviation prompt) or 'base' (column_reader's prompt), with check v3, on any
    model. The condition is named 'C' for the original run (gemma), else '<variant>-<model name>'.
    structured (step 3A, 2026-12-01): the bundles of source_structure (frozen): every passage carries its structural
    context, ranked on the passage with its context; a column of a continuation table shows the header of the table it
    continues, with that provenance. Prompt, check v3, budget and model settings unchanged. Condition
    '<variant>-<model name>-struct'."""
    import source_structure as ss
    model = model or v1.GEMMA
    cond = "C" if variant == "C" and model == v1.GEMMA else f"{variant}-{model.split(':')[0]}"
    cond += "-struct" if structured else ""
    hits = examples_printed()
    if hits:
        sys.exit(f"prompt examples printed in papers: {hits[:5]}")
    head = fr.head_runs()
    G = [c for c in db.gold(papers) if (c["paper"], c["column"]) not in cr.SKIP]
    stamp = time.strftime("%Y-%m-%d_%H%M")
    res = []
    for p in sorted({c["paper"] for c in G}):
        P = db.Paper(p, head)
        S = ss.Structure(P, head.get(p, [])) if structured else None
        for col in (c for c in G if c["paper"] == p):
            k, c = db.tk(col["column"])
            codes = db.column_codes(P, k, c, col)
            if structured:
                header = S.header(k, c)
                src = S.header_from.get(k)
                shown_header = f"{header} (the head of table {src}, which this table continues)" if src is not None else header
                cap = cr.caption_of(P, k) or (cr.caption_of(P, src) if src is not None else "")
                take, used = db.bundle(ss.candidates_structured(P, S, k, c, codes, header, CHANNEL), codes, *cr.BUDGET)
                prompt = prompt_for(P, k, c, col, take, variant, header=shown_header, caption=cap)
            else:
                header = P.header(k, c)
                take, used = db.bundle(db.candidates(P, k, c, codes, header, CHANNEL), codes, *cr.BUDGET)
                prompt = prompt_for(P, k, c, col, take, variant)
            t0 = time.time()
            ans, usage = chat(prompt, model)
            entries = [a for a in (ans or {}).get("codes", []) if isinstance(a, dict)]
            per = {}
            for code, e in col["codes"].items():
                a = next((x for x in entries if str(x.get("code", "")).strip() == code), None) or \
                    next((x for x in entries if v1.same_form(str(x.get("code", "")), code)), None) or {}
                ok, why = check_v3(a, take, list(col["codes"])) if a else (False, "no answer")
                evidence = db.covered(take, e["quotes"]) if e.get("quotes") and e["status"] in cr.DEFINED else None
                per[code] = {"answer": {k2: db.flat(a.get(k2)) for k2 in ("status", "meaning", "passage", "quote")},
                             "check": ok, "pairing_ok": ok, "why": why, "evidence_in_bundle": evidence,
                             "rows": len(P.cells_with(k, c, code, set(col["codes"])))}
            res.append({"paper": p, "column": col["column"], "condition": cond, "units": len(take), "chars": used,
                        "prompt_chars": len(prompt), "usage": usage, "seconds": round(time.time() - t0, 1),
                        "reused": False, "codes": per, "bundle": [x["u"]["uid"] for x in take],
                        **({"related": [x.get("related", []) for x in take], "header_shown": shown_header}
                           if structured else {})})
            print(f"  {p:20s} {col['column']:7s} {cond} {len(take)} passages {time.time() - t0:5.1f}s  decoded "
                  f"{sum(v['check'] for v in per.values())}/{len(per)}", flush=True)
    v1.unload(model)                                     # one model at a time
    f = OUT / f"reader2_{cond}_{stamp}.json"
    f.write_text(json.dumps({"model": model, "stamp": f"{cond}_{stamp}", "prompt": PROMPTS[variant], "budget": cr.BUDGET,
                             "gold": db.GOLD.name, "conditions": {cond: CHANNEL}, "runs": res}, indent=1,
                            ensure_ascii=False), encoding="utf-8")
    print(f"-> {f}")
    cr2.cmd_score(f)


# --- regold: an earlier run scored on the current gold ---------------------------------------------------------------

def cmd_regold(run_file, tag):
    """The run's answers and check results unchanged; whether each code's gold evidence was in its bundle is
    recomputed with the current gold (db.GOLD) on the run's own bundle units. -> reader2_<stamp>_<tag>.json, scored."""
    head = fr.head_runs()
    R = json.loads(Path(run_file).read_text(encoding="utf-8"))
    G = {(c["paper"], c["column"]): c for c in db.gold()}
    cache = {}
    for r in R["runs"]:
        p = r["paper"]
        if p not in cache:
            cache[p] = db.Paper(p, head)
        P = cache[p]
        col = G[(p, r["column"])]
        k, c = db.tk(r["column"])
        res = {code: db.code_res(code) for code in db.column_codes(P, k, c, col)}
        take = [{"text": db.shown(u, res), "u": u} for uid in r["bundle"] for u in P.units if u["uid"] == uid]
        for code, d in r["codes"].items():
            e = col["codes"][code]
            d["evidence_in_bundle"] = db.covered(take, e["quotes"]) if e.get("quotes") and e["status"] in cr.DEFINED else None
    f = OUT / f"reader2_{R['stamp']}_{tag}.json"
    f.write_text(json.dumps(dict(R, stamp=f"{R['stamp']}_{tag}", gold=db.GOLD.name), indent=1, ensure_ascii=False),
                 encoding="utf-8")
    cr2.cmd_score(f)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "checktest"
    if cmd == "checktest":
        cmd_checktest(set(sys.argv[2:]))
    elif cmd == "rescore-base":
        cmd_rescore_base(sys.argv[2])
    elif cmd == "run":
        cmd_run(set(sys.argv[2:]))
    elif cmd == "reader":                                # reader <base|C> <model> [papers]
        cmd_run(set(sys.argv[4:]), sys.argv[2], sys.argv[3])
    elif cmd == "reader-struct":                         # reader-struct <base|C|Q> <model> [papers]: step 3A
        cmd_run(set(sys.argv[4:]), sys.argv[2], sys.argv[3], structured=True)
    elif cmd == "regold":                                # regold <run.json> <tag>
        cmd_regold(sys.argv[2], sys.argv[3])
    elif cmd == "score":
        cr2.cmd_score(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        sys.exit(f"unknown command {cmd}")
