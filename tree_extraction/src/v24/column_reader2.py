"""
column_reader2.py — the reader revision after the review of the gemma column-reading test (2026-11-30). The bundles
(decode_bench channel 'header-ranked+abbrev', 8 passages / 6,000 characters), the gold, the model (v1.GEMMA),
temperature 0, sequential calls and the criteria C1–C4 of column_reader.py are all unchanged. column_reader.py stays
frozen as the base reader. Nothing is built into the pipeline; held_b is untouched.

One change at a time:
  check v2   (no model) the pairing check of column_reader.py plus three source structures the base run's right
             answers used and it refused, each with its own strict shape:
               'CODE (meaning)'        the meaning fills the parenthesis right after the code ('Nest type 3 (Nest
                                       composed of …)')
               'meaning (… CODE)'      the parenthesis right after the meaning closes with the code ('pollinator
                                       bees (rank 1)', 'below-ground nesting (including …; rank 1)')
               naming clause           the meaning, one to four lowercase words, the code closing the clause
                                       ('… colonies are referred as M, P')
             It is tested on the gold's 442 wrong pairings, which must all stay refused, on the gold's right ones,
             and on FORMATS: hand-built right and wrong pairings from the base run's refused answers. The base run
             is rescored with check v2 alone, which isolates the check's effect.
  A          the output contract only. The meaning is the exact source phrase without the code, the quote a
             separate field holding the code and the meaning, and the passage the source. Otherwise the base prompt.
  B          A, plus an explicit target-identity decision per code: does the passage used define THIS column's
             variable ('this column'), another variable, or can't it be told? It comes with identity evidence:
             words copied from a passage, the column's header or the caption. A meaning is decoded only when
             identity is 'this column', the evidence is printed, and check v2 accepts the pairing. The one-letter
             abbreviation rule is unchanged (it is the next step, after B).
Scored with the criteria of column_reader.py (C1–C4, unchanged). Raw readings (the model's meaning, right or wrong,
before any check) and accepted outputs are reported apart. C1's denominator is stated with the codes it leaves out
(evidence not in the bundle).

    python column_reader2.py checktest [papers]              no model -> READER_CHECK_V2_<date>.txt
    python column_reader2.py run A|B [papers]                gemma -> reader2_<variant>_<stamp>.json
    python column_reader2.py score <run.json> [labels.json]  -> READER2_REPORT_<variant>_<stamp>.txt
    python column_reader2.py rescore-base <base run.json>    check v2 on the base run's answers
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
import decode_bench as db
import decoder as v1
import full_run_v24 as fr

OUT = db.OUT
CHANNEL = "header-ranked+abbrev"
EXAMPLES = cr.EXAMPLES + ["Diet: H, herbivore"]

COMMON = """Below is one column of a table from a scientific paper, and passages from the same paper that print some of the column's codes.

Column: {header}
{caption}Values in the column (with how many rows hold each): {values}
Example rows: {examples}

Passages:
{passages}

Codes to explain: {codes}
"""

FIELDS_A = """For each code, say what it means IN THIS COLUMN, using only the passages:
- status: "stated" if a passage says what this code means for this column's variable, else "not stated"
- meaning: the words of the passage that give the meaning, copied exactly, WITHOUT the code itself: for "rocky scree (RS)" the meaning of RS is "rocky scree"; for "K = karst slope" the meaning of K is "karst slope" ("" if not stated)
- quote: the piece of the passage that holds both the code and its meaning, copied character for character, e.g. "rocky scree (RS)", "K = karst slope" or "3. three broods per season" ("" if not stated)
- passage: the passage's id, e.g. "P2" ("" if not stated)
"""

FIELDS_B = """For each code, first decide which variable the passage you would use is about:
- identity: "this column" if the passage's definitions are about what this column records; "another variable" if the passage defines the same code for a different variable or another table's column (for example a passage "Diet: H, herbivore" does not define a column "Habitat" that also uses H); "cannot tell" if nothing shows which variable it is
- identity_evidence: words copied exactly from a passage, the column's header or the caption that show which variable the passage defines ("" if none)
Then:
- status: "stated" only if identity is "this column" and the passage says what this code means, else "not stated"
- meaning: the words of the passage that give the meaning, copied exactly, WITHOUT the code itself: for "rocky scree (RS)" the meaning of RS is "rocky scree"; for "K = karst slope" the meaning of K is "karst slope" ("" if not stated)
- quote: the piece of the passage that holds both the code and its meaning, copied character for character, e.g. "rocky scree (RS)", "K = karst slope" or "3. three broods per season" ("" if not stated)
- passage: the passage's id, e.g. "P2" ("" if not stated)
"""

TAIL = """
A code may abbreviate a category the passage names without printing the code: for a code "subm" and a passage "growth form: emergent, submerged or floating", the meaning is "submerged" and the quote is "emergent, submerged or floating".
Answer "not stated" when the passages only mention the code, give no meaning, or give a meaning for another variable or another table's column that happens to use the same code. Never guess a meaning from general knowledge.

Reply with JSON only."""

PROMPTS = {"A": COMMON + "\n" + FIELDS_A + TAIL, "B": COMMON + "\n" + FIELDS_B + TAIL}
_ITEM = {"code": {"type": "string"}, "status": {"type": "string", "enum": ["stated", "not stated"]},
         "meaning": {"type": "string"}, "quote": {"type": "string"}, "passage": {"type": "string"}}
SCHEMAS = {
    "A": {"type": "object", "required": ["codes"], "properties": {"codes": {"type": "array", "items": {
        "type": "object", "required": ["code", "status", "meaning", "quote", "passage"], "properties": _ITEM}}}},
    "B": {"type": "object", "required": ["codes"], "properties": {"codes": {"type": "array", "items": {
        "type": "object", "required": ["code", "identity", "identity_evidence", "status", "meaning", "quote", "passage"],
        "properties": dict(_ITEM, identity={"type": "string", "enum": ["this column", "another variable", "cannot tell"]},
                           identity_evidence={"type": "string"})}}}}}


# --- check v2 --------------------------------------------------------------------------------------------------------

_check_v1 = cr.check


def check_v2(a, take, others=()):
    """column_reader.check, plus 'CODE (meaning)', 'meaning (… CODE)' and the naming clause."""
    ok, why = _check_v1(a, take, others)
    if ok or why != "code and meaning not linked in the quote":
        return ok, why
    code, meaning, quote = a.get("code", ""), db.flat(a.get("meaning")), db.flat(a.get("quote"))
    pm = cr._pos_text(meaning, quote)                     # the whole meaning: these shapes close around it
    pc = cr._pos_code(code, quote, others)
    for cs, ce in pc:
        for ms, me in pm:
            if ms >= ce and re.fullmatch(r"\s*\(\s*", quote[ce:ms]) and re.match(r"\s*\)", quote[me:]):
                return True, "code (meaning)"
            m = re.match(r"\s*\(([^()]*)\)", quote[me:])
            if m and me + m.start(1) <= cs and ce <= me + m.end(1) and not quote[ce:me + m.end(1)].strip():
                return True, "meaning (... code)"
            if cs >= me and re.fullmatch(r"\s+(?:[a-z]+\s+){1,4}", quote[me:cs]) \
                    and re.match(r"\s*(?:$|[;,]|\.(?:\s*$|\s+[A-Z]))", quote[ce:]):
                return True, "naming clause"            # the code closes the clause: never '3)', '3.' + a lowercase
                                                        # word, '=' or ':', which open the next item ('2) little
                                                        # depth and 3) great depth')
    return False, why


# hand-built cases from the base run's refused answers: (paper, column, code, meaning, quote, right pairing?)
FORMATS = [
    ("Lizee2016", "t6c4", "TG", "typical generalists", "typical generalists (TG) which are multivoltine species", True),
    ("Keller1998", "t1c4", "M, P", "Species that commonly have both monogyne and polygyne colonies",
     "Species that commonly have both monogyne and polygyne colonies are referred as M, P", True),
    ("Keller1998", "t1c6", "I, D", "species that found new colonies independently and dependently",
     "species that found new colonies independently and dependently are referred as I, D", True),
    ("Uemori2022", "t3c1", "1", "pollinator bees", "pollinator bees (rank 1)", True),
    ("Uemori2022", "t3c1", "3", "hyper predators feeding Araneae, Diptera, and predator Hymenoptera",
     "hyper predators feeding Araneae, Diptera, and predator Hymenoptera (rank 3)", True),
    ("Uemori2022", "t3c5", "1", "below-ground nesting", "below-ground nesting (including parasitoids of soil insects; rank 1)", True),
    ("Uemori2022", "t3c5", "2", "above-ground nesting", "above-ground nesting (e.g. stems and wood; rank 2)", True),
    ("Tonelli2021", "t7c13", "2", "Telecoprid medium-little sized", "Nesting patterns 2 (Telecoprid medium-little sized)", True),
    ("Tonelli2021", "t7c14", "3", "Nest composed of a single brood mass located underground in a simple nest",
     "Nest type 3 (Nest composed of a single brood mass located underground in a simple nest)", True),
    ("Tonelli2021", "t7c18", "8", "Summer and autumn", "Phenology 8 (Summer and autumn)", True),
    ("Wallon2024", "t35c14", "1", "Presence", "Presence ( 1 ) or absence (0) of Iridescence", True),
    ("Wallon2024", "t35c14", "0", "absence", "Presence ( 1 ) or absence (0) of Iridescence", True),
    ("Arnan2012", "t5c3", "2", "thousands of workers", "2, thousands of workers", True),
    ("Taillefer2018", "t8c9", "A", "adults", "A: adults", True),
    ("Korosi2022", "t5c2", "NO", "narrowly oligophagous", "NO: narrowly oligophagous", True),
    ("Uemori2022", "t3c6", "2", "detritivorous cycle", "2. detritivorous cycle", True),
    # wrong pairings in the same structures
    ("Keller1998", "t1c4", "P", "Species that commonly have both monogyne and polygyne colonies",
     "Species that commonly have both monogyne and polygyne colonies are referred as M, P", False),
    ("Keller1998", "t1c4", "P", "species that are primarily monogynous",
     "M: species that are primarily monogynous. P: species that are primarily polygynous", False),
    ("Keller1998", "t1c4", "M, P", "species that parasitize colonies of other ant species",
     "species that parasitize colonies of other ant species. Species that commonly have both monogyne and polygyne colonies are referred as M, P", False),
    ("Uemori2022", "t3c1", "3", "pollinator Hymenoptera",
     "pollinator Hymenoptera (rank 2); hyper predators feeding Araneae, Diptera, and predator Hymenoptera (rank 3)", False),
    ("Uemori2022", "t3c1", "2", "hyper predators feeding Araneae, Diptera, and predator Hymenoptera",
     "pollinator Hymenoptera (rank 2); hyper predators feeding Araneae, Diptera, and predator Hymenoptera (rank 3)", False),
    ("Uemori2022", "t3c5", "2", "below-ground nesting",
     "below-ground nesting (including parasitoids of soil insects; rank 1) and above-ground nesting (e.g. stems and wood; rank 2)", False),
    ("Uemori2022", "t3c5", "1", "above-ground nesting",
     "below-ground nesting (including parasitoids of soil insects; rank 1) and above-ground nesting (e.g. stems and wood; rank 2)", False),
    ("Wallon2024", "t35c14", "1", "absence", "Presence ( 1 ) or absence (0) of Iridescence", False),
    ("Wallon2024", "t35c14", "0", "Presence", "Presence ( 1 ) or absence (0) of Iridescence", False),
]


def cmd_checktest(papers):
    head = fr.head_runs()
    G = {(c["paper"], c["column"]): c for c in db.gold()}
    L, bad = ["check v2 on hand-built formats from the base run (no model):"], 0
    cache = {}
    for p, col, code, meaning, quote, good in FORMATS:
        if papers and p not in papers:
            continue
        if p not in cache:
            cache[p] = db.Paper(p, head)
        P = cache[p]
        u = next((x for x in P.units if db.key(quote) in x["key"]), None)
        if u is None:
            L.append(f"  QUOTE NOT PRINTED {p} {col} {code!r}: {quote[:80]!r}")
            bad += 1
            continue
        a = {"code": code, "status": "stated", "meaning": meaning, "quote": quote, "passage": "P1"}
        take = [{"text": u["flat"], "u": u}]
        o1, w1 = _check_v1(a, take, list(G[(p, col)]["codes"]))
        o2, w2 = check_v2(a, take, list(G[(p, col)]["codes"]))
        bad += o2 != good
        L.append(f"  {'ok ' if o2 == good else 'BAD'} {'right' if good else 'wrong'} {p} {col} {code!r} = {meaning[:40]!r}: "
                 f"v1 {'accept' if o1 else 'refuse'}, v2 {'accept (' + w2 + ')' if o2 else 'refuse (' + w2 + ')'}")
    L.append(f"  {len(FORMATS) - bad} of {len(FORMATS)} as expected" if not papers else "")
    # the gold-derived challenge set, with v2
    orig = cr.check
    sf = OUT / f"READER_SELFTEST_{time.strftime('%Y-%m-%d')}.txt"   # check v1's report name: put back what was there
    before = sf.read_bytes() if sf.exists() else None
    cr.check = check_v2
    try:
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cr.cmd_selftest(papers)
        L += ["", "the gold-derived challenge set with check v2:", "  " + buf.getvalue().splitlines()[-1] if buf.getvalue() else ""]
        rep = sf.read_text(encoding="utf-8").splitlines()
        L += ["  " + x for x in rep[:1]] + rep[2:]
    finally:
        cr.check = orig
        if before is None:
            sf.unlink(missing_ok=True)
        else:
            sf.write_bytes(before)
    (OUT / f"READER_CHECK_V2_{time.strftime('%Y-%m-%d')}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


# --- run -------------------------------------------------------------------------------------------------------------

def prompt_for(variant, P, k, c, col, take):
    cnt = collections.Counter(P.body(k, c))
    values = ", ".join(f"{v[:30]} ({n})" for v, n in cnt.most_common(20))
    cap = cr.caption_of(P, k)
    passages = "\n".join(f"P{i} ({cr.where(x['u'])}): {x['text']}" for i, x in enumerate(take, 1))
    return PROMPTS[variant].format(header=P.header(k, c) or "(no header printed)",
                                   caption=f"Table caption: {cap}\n" if cap else "", values=values,
                                   examples=cr.examples(P, k, c), passages=passages or "(none)",
                                   codes=", ".join(f'"{code}"' for code in col["codes"])), cap


def chat(prompt, schema, timeout=900):
    import urllib.request
    body = {"model": v1.GEMMA, "stream": False, "format": schema, "think": False,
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
        except Exception:
            if attempt == 2:
                raise
            time.sleep(10 * (attempt + 1))


def identity_ok(a, take, header, cap):
    """B: identity 'this column', with evidence printed in a passage, the header or the caption."""
    if a.get("identity") != "this column":
        return False, f"identity: {a.get('identity') or 'none'}"
    ev = db.flat(a.get("identity_evidence"))
    if not ev:
        return False, "identity: no evidence"
    if not any(db.key(ev) in db.key(t) for t in [x["text"] for x in take] + [header, cap]):
        return False, "identity: evidence not printed"
    return True, "identity: this column"


def cmd_run(variant, papers):
    hits = []
    for f in sorted(_paths.PAPERS.glob("*/*_full.md")):
        t = f.read_text(encoding="utf-8", errors="replace")
        hits += [(f.parent.name, e) for e in EXAMPLES if e in t]
    if hits:
        sys.exit(f"prompt examples printed in papers: {hits[:5]}")
    head = fr.head_runs()
    G = [c for c in db.gold(papers) if (c["paper"], c["column"]) not in cr.SKIP]
    stamp = time.strftime("%Y-%m-%d_%H%M")
    res = []
    for p in sorted({c["paper"] for c in G}):
        P = db.Paper(p, head)
        for col in (c for c in G if c["paper"] == p):
            k, c = db.tk(col["column"])
            header = P.header(k, c)
            codes = db.column_codes(P, k, c, col)
            take, used = db.bundle(db.candidates(P, k, c, codes, header, CHANNEL), codes, *cr.BUDGET)
            prompt, cap = prompt_for(variant, P, k, c, col, take)
            t0 = time.time()
            ans, usage = chat(prompt, SCHEMAS[variant])
            entries = [a for a in (ans or {}).get("codes", []) if isinstance(a, dict)]
            per = {}
            for code, e in col["codes"].items():
                a = next((x for x in entries if str(x.get("code", "")).strip() == code), None) or \
                    next((x for x in entries if v1.same_form(str(x.get("code", "")), code)), None) or {}
                ok, why = check_v2(a, take, list(col["codes"])) if a else (False, "no answer")
                idn, iwhy = identity_ok(a, take, header, cap) if variant == "B" else (True, "")
                evidence = db.covered(take, e["quotes"]) if e.get("quotes") and e["status"] in cr.DEFINED else None
                per[code] = {"answer": {k2: db.flat(a.get(k2)) for k2 in ("status", "meaning", "passage", "quote",
                                                                          "identity", "identity_evidence")},
                             "check": ok and idn, "pairing_ok": ok, "identity_ok": idn, "why": why if not ok else iwhy or why,
                             "evidence_in_bundle": evidence, "rows": len(P.cells_with(k, c, code, set(col["codes"])))}
            res.append({"paper": p, "column": col["column"], "condition": variant, "units": len(take), "chars": used,
                        "prompt_chars": len(prompt), "usage": usage, "seconds": round(time.time() - t0, 1),
                        "reused": False, "codes": per, "bundle": [x["u"]["uid"] for x in take]})
            print(f"  {p:20s} {col['column']:7s} {variant} {len(take)} passages {time.time() - t0:5.1f}s  decoded "
                  f"{sum(v['check'] for v in per.values())}/{len(per)}", flush=True)
    f = OUT / f"reader2_{variant}_{stamp}.json"
    f.write_text(json.dumps({"model": v1.GEMMA, "stamp": f"{variant}_{stamp}", "prompt": PROMPTS[variant],
                             "budget": cr.BUDGET, "conditions": {variant: CHANNEL}, "runs": res}, indent=1,
                            ensure_ascii=False), encoding="utf-8")
    print(f"-> {f}")
    cmd_score(f)


# --- score -----------------------------------------------------------------------------------------------------------

def raw_reading(e, a, label):
    """The model's own reading, before any check: right / wrong / not stated."""
    if a.get("status") != "stated" or not a.get("meaning"):
        return "not stated"
    if label in ("right", "wrong"):
        return label
    return "right" if cr.right_meaning(a["meaning"], e) else "review"


def cmd_score(run_file, labels_file=None):
    run_file = Path(run_file)
    R = json.loads(run_file.read_text(encoding="utf-8"))
    G = {(c["paper"], c["column"]): c for c in db.gold()}
    lf = Path(labels_file) if labels_file else OUT / f"reader2_labels_{R['stamp']}.json"
    labels = {tuple(k.split("|")): v for k, v in json.loads(lf.read_text(encoding="utf-8")).items()} if lf.exists() else {}
    rows = []
    for r in R["runs"]:
        col = G[(r["paper"], r["column"])]
        for code, d in r["codes"].items():
            e = col["codes"][code]
            key = (r["condition"], r["paper"], r["column"], code)
            lab = labels.get(key)
            out = cr.outcome(e, d, {key: lab} if lab else {}, key)
            if r["condition"] == "B" and not d.get("identity_ok", True) and d.get("pairing_ok"):
                raw = raw_reading(e, d["answer"], lab)
                if e["status"] in cr.DEFINED:
                    out = "identity: refused a right reading" if raw == "right" else \
                        "identity: blocked a wrong reading" if raw == "wrong" else "review"
                elif e["status"] in cr.NO_MEANING:
                    out = "identity: blocked a meaning"
            rows.append(dict(condition=r["condition"], paper=r["paper"], column=r["column"], code=code,
                             status=e["status"], gold=e.get("meaning"), rows=d["rows"], outcome=out,
                             raw=raw_reading(e, d["answer"], lab), why=d["why"], evidence=d["evidence_in_bundle"],
                             **{f"a_{k}": v for k, v in d["answer"].items()}))
    L = [f"reader revision {R['stamp']}, {R['model']}, combined bundles {R['budget']}; criteria C1–C4 of column_reader.py "
         f"(unchanged)", ""]
    for cond in sorted({x["condition"] for x in rows}):
        rs = [x for x in rows if x["condition"] == cond]
        d = [x for x in rs if x["status"] in cr.DEFINED]
        L.append(f"condition '{cond}':")
        for grp, sts in (("defined / abbreviation", cr.DEFINED), ("no printed meaning", cr.NO_MEANING)):
            g = [x for x in rs if x["status"] in sts]
            c, w = collections.Counter(x["outcome"] for x in g), collections.Counter()
            for x in g:
                w[x["outcome"]] += x["rows"]
            L.append(f"  accepted outputs, {grp}: {len(g)} codes, {sum(w.values())} rows")
            L += [f"      {o:42s} {n:4d} codes  {w[o]:6d} rows" for o, n in c.most_common()]
            cr_, wr = collections.Counter(x["raw"] for x in g), collections.Counter()
            for x in g:
                wr[x["raw"]] += x["rows"]
            L.append(f"  raw readings, {grp}: " + ", ".join(f"{o} {n} codes / {wr[o]} rows" for o, n in cr_.most_common()))
        ev = [x for x in d if x["evidence"]]
        excl = [f"{x['paper']} {x['column']} {x['code']!r}" for x in d if not x["evidence"]]
        right_ev = sum(x["outcome"] == "right" for x in ev)
        wrong = sum(x["outcome"] == "wrong legend" for x in d)
        rows_d = sum(x["rows"] for x in d) or 1
        rows_right = sum(x["rows"] for x in d if x["outcome"] == "right")
        rows_wrong = sum(x["rows"] for x in d if x["outcome"] == "wrong legend")
        hall = sum(x["outcome"] == "hallucination" for x in rs if x["status"] in cr.NO_MEANING)
        review = sum(x["outcome"] == "review" or x["raw"] == "review" for x in rs)
        L.append(f"  C1's denominator: {len(ev)} of the {len(d)} defined / abbreviation codes have their gold evidence in "
                 f"the bundle; left out: {', '.join(excl) or 'none'}")
        for name, okc, det in [
                ("C1 reading: right >= 90% of codes with evidence in the bundle", right_ev >= 0.9 * len(ev), f"{right_ev}/{len(ev)}"),
                ("C2 disambiguation: wrong <= 3% of codes and <= 1.5% of rows", wrong <= 0.03 * len(d) and rows_wrong <= 0.015 * rows_d,
                 f"{wrong}/{len(d)} codes, {rows_wrong}/{rows_d} rows"),
                ("C3 hallucination: <= 2 codes with no printed meaning decoded", hall <= 2, f"{hall}"),
                ("C4 rows right >= 83% (production 6,192 / 7,444)", rows_right >= 0.83 * rows_d, f"{rows_right}/{rows_d}")]:
            L.append(f"  {'PASS' if okc else 'FAIL'}  {name}: {det}" + (" (cases still to judge by eye)" if review else ""))
        us = [r for r in R["runs"] if r["condition"] == cond and r.get("usage")]
        if us:
            sec = sorted(r["seconds"] for r in us)
            tok = sorted((r["usage"].get("prompt_eval_count") or 0) for r in us)
            L.append(f"  calls {len(us)}: seconds median {sec[len(sec) // 2]}, max {sec[-1]}, total {sum(sec):.0f}; "
                     f"prompt tokens median {tok[len(tok) // 2]}, max {tok[-1]}")
        L.append("")
    L.append("every code not right (or not correctly unresolved), with the raw reading:")
    for x in rows:
        if x["outcome"] in ("right", "correctly unresolved"):
            continue
        L.append(f"  [{x['condition']}] {x['paper']} {x['column']} {x['code']!r} ({x['status']}; gold {x['gold']!r}; evidence "
                 f"{'in' if x['evidence'] else 'not in' if x['evidence'] is False else 'n/a'}) -> {x['outcome']}; raw {x['raw']}: "
                 f"{x['a_meaning'][:60]!r} quote {x['a_quote'][:60]!r} id {x.get('a_identity')!r} [{x['why']}]")
    (OUT / f"READER2_REPORT_{R['stamp']}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    (OUT / f"reader2_scored_{R['stamp']}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(L[:60]))


def cmd_rescore_base(base_file):
    """check v2 applied to the base run's combined answers (the answers unchanged): the check's effect alone."""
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
        uids = r["bundle"]
        take = [{"text": db.shown(u, {code: db.code_res(code) for code in db.column_codes(P, k, c, col)}), "u": u}
                for uid in uids for u in P.units if u["uid"] == uid]
        per = {}
        for code, d in r["codes"].items():
            a = dict(d["answer"], code=code)
            ok, why = check_v2(a, take, list(col["codes"])) if a.get("status") else (False, "no answer")
            per[code] = dict(d, check=ok, pairing_ok=ok, why=why)
        runs.append(dict(r, condition="base+v2", codes=per))
    f = OUT / f"reader2_base+v2_{B['stamp']}.json"
    f.write_text(json.dumps(dict(B, stamp=f"base+v2_{B['stamp']}", runs=runs), indent=1, ensure_ascii=False), encoding="utf-8")
    cmd_score(f)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "checktest"
    if cmd == "checktest":
        cmd_checktest(set(sys.argv[2:]))
    elif cmd == "run":
        cmd_run(sys.argv[2], set(sys.argv[3:]))
    elif cmd == "score":
        cmd_score(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    elif cmd == "rescore-base":
        cmd_rescore_base(sys.argv[2])
    else:
        sys.exit(f"unknown command {cmd}")
