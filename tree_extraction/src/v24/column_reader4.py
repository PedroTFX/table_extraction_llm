"""
column_reader4.py — check v4 (2026-12-01, after output/decoding_bench/C1_AUDIT_2026-12-01.md). The plan, the rules
and the acceptance criteria were fixed in output/decoding_bench/CHECK_V4_PLAN_2026-12-01.md before any rule was run.
No model; column_reader.py, column_reader2.py and column_reader3.py stay frozen. Nothing is built into the pipeline;
held_b is untouched.

check v4 = check v3, plus corrections of an answer's form where v3 refuses. The pairing test is always v3's own, run
again on the corrected answer, so the evidence for the specific code-meaning pairing is still required. A corrected
meaning is printed words: cut from the model's own meaning, or the quote's words matched to it word for word. A
corrected passage is one where the quote is printed. A rule never adds a meaning the model did not give. Each accept
records the rule, the corrected meaning / passage / quote, and the original answer is kept.
  R1 provenance     v3: 'quote not printed in the passage'. The quote is printed verbatim in another bundle passage,
                    or in a passage's text with its structural-context markers removed ('[continues: … feeding on]
                    Hemiptera' -> '… feeding on Hemiptera'): cite that passage.
  R2 category       the model's meaning holds a printed occurrence of the code itself ('typical generalists (TG) which
                    are …', '… nesting (including …; rank 1)', '… colonies are referred as M, P'): the meaning is cut
                    before the code, at the outermost bracket still open there, and trailing naming words are dropped.
                    The cut must hold no other code of the column.
  R3 wording        v3: 'meaning not in the quote'. The quote prints the meaning's words in order, the same number of
                    words, only whitespace between them, each word equal or differing by an ending of at most 3
                    letters with at least 3 letters shared ('hundred'/'hundreds', 'narrow'/'narrowly'): take the
                    quote's words.
  R4 glossed        v3: 'abbreviation refused: the meaning is a list or a description'. A bracketed gloss holding no
     category       list separator is dropped ('Oligolectic (pollen specialist)' -> 'Oligolectic'); v3 again. In a table
                    row (a passage with '|'), the row's cells and its '[same block: …]' rows are the category's
                    siblings: the category must be one whole cell (glosses dropped), the code's letters must abbreviate
                    it, the code must not be printed in the quote, and no other cell may fit the code's letters.
  R5 cut-off code   v3: 'code and meaning not linked in the quote'. The code is printed once, at the very end of the
                    quote with nothing after it (its own definition cut off): set that printing aside and let v3's
                    abbreviation route judge the rest of the quote. Designed from one case (Taillefer2018 t15c3 'G');
                    reported apart.

    python column_reader4.py checktest            no model -> READER_CHECK_V4_<date>.txt: v3 and v4 on the hand-built
                                                  formats of checks v2/v3 and v4's adversarial cases, the generated
                                                  tails, and the gold-derived pairing self-test
    python column_reader4.py rescore <run.json>   no model: a frozen step-3A structured run's answers with check v4
                                                  -> reader2_<stamp>_v4.json (scored with the run's own labels) and
                                                  CHECK_V4_CHANGES_<stamp>.txt (every changed verdict)
"""
from __future__ import annotations

import collections
import contextlib
import io
import json
import re
import sys
import time
from pathlib import Path

import column_reader as cr
import column_reader2 as cr2
import column_reader3 as cr3
import decode_bench as db
import full_run_v24 as fr

OUT = db.OUT
V3 = cr3.check_v3
CTX = re.compile(r"\[(?:heading|introduced by|continues|row of|same list|same block|continued by): ")
NAMING = {"are", "is", "was", "were", "be", "been", "as", "to", "by", "here", "hereafter", "referred", "called", "named",
          "termed", "denoted", "designated", "coded", "abbreviated", "the", "a", "an"}
GLOSS = re.compile(r"^(.+?)\s*\(([^()]*)\)\s*$")
WORD = re.compile(r"[^\W_]+(?:['-][^\W_]+)*")


def unmarked(t):
    """The passage as shown, with its structural-context markers removed (their text kept, the ellipses dropped)."""
    out, i, depth = [], 0, 0
    while i < len(t):
        m = CTX.match(t, i)
        if m:
            depth, i = depth + 1, m.end()
            continue
        ch = t[i]
        if ch == "]" and depth:
            depth -= 1
            out.append(" ")
        elif ch != "…":
            out.append(ch)
        i += 1
    return "".join(out)


def _cited(a, take):
    m = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
    return int(m.group(1)) if m and 1 <= int(m.group(1)) <= len(take) else None


def _r1(a, take, others):
    quote, cited = db.flat(a.get("quote")), _cited(a, take)
    for i in ([cited] if cited else []) + [j for j in range(1, len(take) + 1) if j != cited]:
        x = take[i - 1]
        for view, text in (("as shown", x["text"]), ("context markers removed", unmarked(x["text"]))):
            if (view == "as shown" and i == cited) or (view != "as shown" and text == x["text"]):
                continue
            if db.key(quote) not in db.key(text):
                continue
            t2 = list(take)
            t2[i - 1] = dict(x, text=text)
            ok, why = V3(dict(a, passage=f"P{i}"), t2, others)
            if ok:
                return why, {"rule": "R1 provenance", "passage": f"P{i}", "view": view}
    return None


def _r2(a, take, others):
    code, meaning = a.get("code", ""), db.flat(a.get("meaning"))
    pcs = cr._pos_code(code, meaning, others)
    if not pcs:
        return None
    pre, stack = meaning[:pcs[0][0]], []
    for i, ch in enumerate(pre):
        if ch in "([":
            stack.append(i)
        elif ch in ")]" and stack:
            stack.pop()
    cand = (pre[:stack[0]] if stack else pre).rstrip(" ,;:–—-=([")
    words = cand.split()
    for _ in range(4):
        if words and words[-1].lower() in NAMING:
            words.pop()
    cand = " ".join(words).rstrip(" ,;:–—-=([")
    if not re.search(r"[A-Za-z]", cand) or db.norm(cand) == db.norm(meaning) \
            or any(cr._pos_code(o, cand, others) for o in others if o != code):
        return None
    ok, why = V3(dict(a, meaning=cand), take, others)
    return (why, {"rule": "R2 category", "meaning": cand}) if ok else None


def _close(w1, w2):
    if w1 == w2:
        return True
    s, l = sorted((w1, w2), key=len)
    return len(s) >= 3 and l.startswith(s) and len(l) - len(s) <= 3


def _r3(a, take, others):
    meaning, quote = db.flat(a.get("meaning")), db.flat(a.get("quote"))
    mw = [w.lower() for w in WORD.findall(meaning)]
    qw = [(m.start(), m.end(), m.group().lower()) for m in WORD.finditer(quote)]
    n = len(mw)
    if not n:
        return None
    for i in range(len(qw) - n + 1):
        win = qw[i:i + n]
        if all(_close(w, q[2]) for w, q in zip(mw, win)) and any(w != q[2] for w, q in zip(mw, win)) \
                and all(not quote[win[j][1]:win[j + 1][0]].strip() for j in range(n - 1)):
            cand = quote[win[0][0]:win[-1][1]]
            ok, why = V3(dict(a, meaning=cand), take, others)
            if ok:
                return why, {"rule": "R3 wording", "meaning": cand}
    return None


def _cells(t):
    parts = re.split(r"\s*\|\s*|\[(?:heading|introduced by|continues|row of|same list|same block|continued by):\s*|\]", t)
    return [db.norm(GLOSS.sub(r"\1", p.strip())) for p in parts if p and p.strip()]


def _r4(a, take, others, why):
    if not why.startswith("abbreviation refused: the meaning is a list or a description"):
        return None
    code, meaning, quote = a.get("code", ""), db.flat(a.get("meaning")), db.flat(a.get("quote"))
    m = GLOSS.match(meaning)
    if not m or re.search(r"[,;/]|\b(?:and|or)\b", m.group(2), re.I):
        return None
    cat = m.group(1).strip()
    a2 = dict(a, meaning=cat)
    ok, w = V3(a2, take, others)
    if ok:
        return w, {"rule": "R4 glossed category", "meaning": cat}
    if w != "abbreviation refused: not printed as one category of a list":
        return None
    nm = db.norm(cat)
    if cr._pos_code(code, quote, others) or not cr.abbreviates(code, cat):
        return None
    for t, s, e in cr3._printed(a2, take, quote):
        if "|" not in t:
            continue
        cells = _cells(t)
        if nm in cells and not any(c != nm and cr.abbreviates(code, c) for c in cells):
            return "abbreviation: one cell of a table row", {"rule": "R4 glossed category", "meaning": cat}
    return None


def _r5(a, take, others, why):
    if why != "code and meaning not linked in the quote":
        return None
    code, quote = a.get("code", ""), db.flat(a.get("quote"))
    pcs = cr._pos_code(code, quote, others)
    if len(pcs) != 1 or quote[pcs[0][1]:].strip(" .,;:"):
        return None
    q2 = quote[:pcs[0][0]].rstrip(" ,;:–—-=(")
    if not q2:
        return None
    ok, w = V3(dict(a, quote=q2), take, others)
    return (w, {"rule": "R5 cut-off code", "quote": q2}) if ok and w.startswith("abbreviation") else None


def check_v4_full(a, take, others=(), item_start=("rank",)):
    """-> (ok, why, correction). Everything v3 accepts; else the first rule whose corrected answer v3 accepts."""
    ok, why = V3(a, take, others, item_start)
    if ok or a.get("status") != "stated" or not db.flat(a.get("meaning")) or not db.flat(a.get("quote")):
        return ok, why, {}
    for rule in (lambda: _r1(a, take, others) if why == "quote not printed in the passage" else None,
                 lambda: _r2(a, take, others),
                 lambda: _r3(a, take, others) if why == "meaning not in the quote" else None,
                 lambda: _r4(a, take, others, why),
                 lambda: _r5(a, take, others, why)):
        res = rule()
        if res:
            w, ext = res
            return True, f"v4 {ext['rule']}: {w}", ext
    return False, why, {}


def check_v4(a, take, others=(), item_start=("rank",)):
    ok, why, _ = check_v4_full(a, take, others, item_start)
    return ok, why


# --- checktest (no model) --------------------------------------------------------------------------------------------

# adversarial cases for the new rules: printed text, wrong pairings (and two right ones for R5)
FORMATS4 = [
    # R2: the meaning holds this code, but the cut is another code's item
    ("Lizee2016", "t6c4", "TG", "typical specialists (TS) which are uni- or bivoltine species that feed on host-plants "
     "belonging to 1 plant family only; (ii) typical generalists (TG)",
     "(i) typical specialists (TS) which are uni- or bivoltine species that feed on host-plants belonging to 1 plant "
     "family only; (ii) typical generalists (TG)", False),
    ("Uemori2022", "t3c5", "2", "below-ground nesting (including parasitoids of soil insects; rank 1) and above-ground "
     "nesting (e.g. stems and wood; rank 2)",
     "below-ground nesting (including parasitoids of soil insects; rank 1) and above-ground nesting (e.g. stems and "
     "wood; rank 2)", False),
    ("Uemori2022", "t3c5", "1", "above-ground nesting (e.g. stems and wood; rank 2)",
     "below-ground nesting (including parasitoids of soil insects; rank 1) and above-ground nesting (e.g. stems and "
     "wood; rank 2)", False),
    # R3: a near wording of another code's meaning
    ("Korosi2022", "t5c2", "O", "narrow oligophagous",
     "M: monophagous, NO: narrowly oligophagous, O: oligophagous", False),
    ("Arnan2012", "t5c3", "2", "hundred of workers", "1, hundreds of workers; 2, thousands of workers", False),
    ("Taillefer2018", "t8c9", "P", "adult", "P: pupae, A: adults", False),
    # R4: a glossed category the code does not abbreviate, a variable name with its gloss
    ("Forrest2015", "t4c10", "poly", "Oligolectic (pollen specialist)", "Oligolectic (pollen specialist)", False),
    ("Forrest2015", "t4c10", "oligo", "Lecty (dietary specialization)",
     "Lecty (dietary specialization) | Categorical | Oligolectic (pollen specialist)", False),
    # R5: a cut-off code, with the category it does and does not abbreviate
    ("Taillefer2018", "t15c3", "S", "Generalist", "Spe/Gen: Specialist/ Generalist – S", False),
    ("Taillefer2018", "t15c3", "S", "Specialist", "Spe/Gen: Specialist/ Generalist – S", True),
]


def _selftest(f):
    """column_reader's gold-derived pairing self-test with check f; its report file restored afterwards."""
    sf = OUT / f"READER_SELFTEST_{time.strftime('%Y-%m-%d')}.txt"
    before = sf.read_bytes() if sf.exists() else None
    orig = cr.check
    cr.check = f
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            cr.cmd_selftest(set())
        return sf.read_text(encoding="utf-8").splitlines()
    finally:
        cr.check = orig
        if before is None:
            sf.unlink(missing_ok=True)
        else:
            sf.write_bytes(before)


def cmd_checktest():
    head = fr.head_runs()
    G = {(c["paper"], c["column"]): c for c in db.gold()}
    checks = [("v3", V3), ("v4", check_v4)]
    cache, L = {}, []
    for name, cases in (("check v2's hand-built formats", cr2.FORMATS), ("check v3's hand-built cases", cr3.FORMATS3),
                        ("v4's adversarial cases", FORMATS4)):
        L.append(f"{name} (the expected verdict is checked against v4):")
        b = cr3._cases(cases, cache, head, G, L, checks)
        L += [f"  {len(cases) - b} of {len(cases)} as expected", ""]
    # the generated tails of the gold's right pairings (as in column_reader3's checktest), v3 and v4
    L.append("tails of the gold's right pairings (generated): whole meanings accepted / tails refused")
    tally, changed = collections.Counter(), []
    Gs = [c for c in db.gold() if (c["paper"], c["column"]) not in cr.SKIP]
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
                                res = {n: f(a, take, list(col["codes"]))[0] for n, f in checks}
                                for n, o in res.items():
                                    tally[(n, good, o)] += 1
                                if res["v3"] != res["v4"]:
                                    changed.append(f"    {p} {col['column']} {code!r} = {mean[:50]!r} ({'whole' if good else 'tail'}): "
                                                   f"v3 {res['v3']}, v4 {res['v4']} ({check_v4(a, take, list(col['codes']))[1]})")
    for good in (True, False):
        L.append(f"  {'whole meanings accepted' if good else 'tails refused':24s} " + ", ".join(
            f"{n} {tally[(n, good, good)]}/{tally[(n, good, True)] + tally[(n, good, False)]}" for n, _ in checks))
    L += ["  verdicts that differ between v3 and v4:"] + (changed or ["    none"]) + [""]
    # the gold-derived pairing self-test, v3 and v4
    for name, f in checks:
        rep = _selftest(f)
        L += [f"pairing self-test with check {name}: {rep[0]}"] + [f"  {x}" for x in rep[2:] if x.strip()][:40] + [""]
    out = OUT / f"READER_CHECK_V4_{time.strftime('%Y-%m-%d')}.txt"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


# --- rescore a frozen structured run (no model) ----------------------------------------------------------------------

def cmd_rescore(run_file):
    import source_structure as ss
    head = fr.head_runs()
    R = json.loads(Path(run_file).read_text(encoding="utf-8"))
    G = {(c["paper"], c["column"]): c for c in db.gold()}
    runs, L, cache, mism = [], [], {}, []
    for r in R["runs"]:
        p = r["paper"]
        if p not in cache:
            P = db.Paper(p, head)
            cache[p] = (P, ss.Structure(P, head.get(p, [])))
        P, S = cache[p]
        col = G[(p, r["column"])]
        k, c = db.tk(r["column"])
        codes = db.column_codes(P, k, c, col)
        header = S.header(k, c)
        take, used = db.bundle(ss.candidates_structured(P, S, k, c, codes, header, cr3.CHANNEL), codes, *cr.BUDGET)
        if [x["u"]["uid"] for x in take] != r["bundle"]:
            sys.exit(f"bundle differs from the recorded run: {p} {r['column']}")
        per = {}
        for code, d in r["codes"].items():
            a0 = d["answer"]
            a = dict(a0, code=code)
            v3 = V3(a, take, list(col["codes"])) if a0.get("status") else (False, "no answer")
            if v3 != (d["check"], d["why"]):
                mism.append(f"  {p} {r['column']} {code!r}: recorded {d['check']} {d['why']!r}, now {v3}")
            ok, why, ext = check_v4_full(a, take, list(col["codes"])) if a0.get("status") else (False, "no answer", {})
            ans = dict(a0, **{f: ext[f] for f in ("meaning", "passage", "quote") if ext.get(f)})
            per[code] = dict(d, answer=ans, check=ok, pairing_ok=ok, why=why, v3={"check": d["check"], "why": d["why"]},
                             answer_v3=a0, v4=ext)
            if ok != d["check"]:
                e = col["codes"][code]
                L.append(f"  {p} {r['column']} {code!r} ({e['status']}; gold {e.get('meaning')!r}; {d['rows']} rows): "
                         f"v3 {'accept' if d['check'] else 'refuse'} ({d['why']}) -> v4 {'accept' if ok else 'refuse'} ({why})\n"
                         f"      answer: meaning {a0.get('meaning')!r} | passage {a0.get('passage')} | quote {a0.get('quote')!r}\n"
                         f"      v4:     meaning {ans.get('meaning')!r} | passage {ans.get('passage')} | quote {ans.get('quote')!r}"
                         f" | view {ext.get('view', '-')}")
        runs.append(dict(r, codes=per))
    stamp = f"{R['stamp']}_v4"
    f = OUT / f"reader2_{stamp}.json"
    f.write_text(json.dumps(dict(R, stamp=stamp, check="v4", runs=runs), indent=1, ensure_ascii=False), encoding="utf-8")
    head_lines = [f"check v4 on {R['stamp']} (answers unchanged): {len(L)} verdicts changed; v3 reproduced on the rebuilt "
                  f"bundles: {'yes' if not mism else 'NO, ' + str(len(mism)) + ' mismatches'}"] + mism
    (OUT / f"CHECK_V4_CHANGES_{R['stamp']}.txt").write_text("\n".join(head_lines + L) + "\n", encoding="utf-8")
    print("\n".join(head_lines))
    cr2.cmd_score(f, OUT / f"reader2_labels_{R['stamp']}.json")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "checktest"
    if cmd == "checktest":
        cmd_checktest()
    elif cmd == "rescore":
        cmd_rescore(sys.argv[2])
    else:
        sys.exit(f"unknown command {cmd}")
