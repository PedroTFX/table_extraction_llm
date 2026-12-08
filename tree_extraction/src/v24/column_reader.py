"""
column_reader.py — the gemma column-reading test of tree_extraction/DECODING_REDESIGN_2026-11-28.md, with retrieval
as an explicit experimental variable (2026-11-29, after the review of steps 0 and 1). Nothing is built into the
pipeline or switched; held_b is untouched.

One gemma call per column (v1.GEMMA, temperature 0, sequential).
  - Shown: the column (header path, the table's caption when one is printed just before it, its distinct values
    with counts, a few example rows), the numbered passages of its bundle with where each is printed, and the codes
    to explain (the benchmark gold's codes of the column).
  - Answer, per code: status "stated" or "not stated"; the meaning copied from a passage; the passage; the shortest
    quote that shows the code with its meaning.

Two conditions, everything else fixed (prompt, gold, settings, budget 8 passages / 6,000 characters):
  codes     the codes-only bundle, as the proposal designed it (decode_bench channel 'codes')
  combined  code evidence, header words used to rank, the abbreviation channel (channel 'header-ranked+abbrev')
When both conditions give a column the same bundle, the one answer is used for both (temperature 0).

The pairing check (code, deciding nothing about meaning) is what grounding means here: a meaning counts as decoded
only when the claimed relation is shown by the quote's own structure.
  - The quote must be printed in the cited passage, and the meaning in the quote. Whitespace and case are ignored.
  - Adjacency: the code, then its meaning (a long meaning by its first words), separated only by delimiters and
    spaces ('K = karst slope', '(G) ground', '3. three broods'). Or the meaning, then its code, separated only by
    spaces, a bracket or a bar ('rocky scree (RS)', 'Predators | Prd'), never across ',' or ';', which would pair a
    code with the previous item's meaning.
  - Parallel lists: codes and meanings listed in the same order ('0/1 (no/yes)').
  - Abbreviations: the meaning is printed in the quote and the code's letters start its words ('subm' for
    'submerged'; a one-letter code the meaning's initial).
  - An answer that fails the check is unresolved. Unresolved says nothing about the paper.

Outcome per code, from the gold, whether the gold quote is in the bundle, and the answer:
  codes the paper defines (defined / abbreviation)
    right                 decoded, the right meaning
    wrong legend          decoded, another meaning: semantic disambiguation failure
    retrieval failure     unresolved, the gold evidence is not in the bundle
    reading failure       unresolved, the evidence is in the bundle and the model said 'not stated'
    grounding failure     unresolved, a meaning the check refused; split by whether that raw meaning was right
                          (the check refused a right answer) or wrong (the check caught it)
  codes with no printed meaning (not defined; conventions with no printed legend; readable values)
    correctly unresolved
    hallucination         decoded: a meaning for a code the paper does not define (identity failure)
    caught                a meaning the check refused
  compound codes (Teder2020's LP, EL) are reported apart.
Right meanings are matched against the gold meaning and the GT terms (one contains the other once normalised); the
rest are listed and judged by eye (labels file), as in step 0.

Criteria, fixed before the run, for the combined condition (the codes condition is the diagnostic comparison):
  C1  reading: right >= 90% of defined / abbreviation codes whose gold evidence is in the bundle
  C2  disambiguation: wrong-legend decodes <= 3% of defined / abbreviation codes, and <= 1.5% of their rows
      (production's step 0 rate)
  C3  hallucination: at most 2 codes with no printed meaning decoded
  C4  against production: rows decoded right >= 83% of defined / abbreviation rows (production 6,192 / 7,444)
Reported for both conditions: every category by code and by row, by paper and by column; runtime and tokens per
call.

The check is tested first, with no model (selftest). In every unit holding the gold quotes of two codes of the same
column, the span covering both quotes is taken. Each code with its own meaning must pass, and each code with the
other code's meaning must fail.

    python column_reader.py selftest [papers]     no model -> READER_SELFTEST_<date>.txt
    python column_reader.py run [papers]          gemma -> TREE_OUTPUT/decoding_bench/reader_run_<stamp>.json
    python column_reader.py run --model M --prompt d [papers]   -> reader_run_<stamp>_<model>_prompt-d.json (2026-12-04)
    python column_reader.py score <run.json>      -> READER_REPORT_<stamp>.txt
    python column_reader.py run --model M --prompt e --context [papers]   (2026-12-08) -> ..._prompt-e_ctx.json
--context (the user's test 2 after the wrong-variable diagnosis): the prompt also says which table the column is in,
that table's caption and its column headers in order with this column marked, and each passage printed in a table
names that table's caption. The passages themselves are the same as without it.
"""
from __future__ import annotations

import collections
import json
import re
import sys
import time
import urllib.request

import _paths
import decode_bench as db
import decoder as v1
import full_run_v24 as fr
import legend_identity as lid

OUT = db.OUT
BUDGET = (8, 6000)
CONDITIONS = {"codes": "codes", "combined": "header-ranked+abbrev"}
SKIP = {("Chichorro2022", "t9c41"), ("Chichorro2022", "t9c59")}          # in-row keys, set aside by the user
# 2026-12-04, with --model / --prompt (the model comparison): also left out, as in chunk_length_test.py
SKIP_MORE = {("Viza2023", "t5c4")}                     # the GT keyed a model-predictor column by chance
SKIP_PAPERS = {"Normandin2017", "Harmon2013"}           # the user: not to be used
MODEL = v1.GEMMA                                        # set by --model
CONTEXT = False                                         # set by --context (2026-12-08)
CONTEXT_COLS = 40                                       # a wider table shows the 40 columns around this one
EXAMPLES = ["K = karst slope", "rocky scree (RS)", "three broods per season", "emergent, submerged or floating"]
DEFINED = ("defined", "abbreviation")
NO_MEANING = ("not defined", "convention", "readable")
FORWARD = r"[\s=:–—\-,.)\]|/]*"        # code, then its meaning: 'K = karst slope', '(G) ground', '3. three broods'
BACKWARD = r"[\s(\[|]*"                # meaning, then its code: 'rocky scree (RS)', 'Predators | Prd' (never across
                                        # ',' or ';', which would pair a code with the previous item's meaning)

PROMPT = """Below is one column of a table from a scientific paper, and passages from the same paper that print some of the column's codes.

Column: {header}
{caption}Values in the column (with how many rows hold each): {values}
Example rows: {examples}

Passages:
{passages}

Codes to explain: {codes}

For each code, say what it means IN THIS COLUMN, using only the passages:
- status: "stated" if a passage says what this code means for this column's variable, else "not stated"
- meaning: the meaning copied exactly from the passage, the paper's own words ("" if not stated)
- passage: the passage's id, e.g. "P2" ("" if not stated)
- quote: the shortest piece of that passage that shows the code with its meaning, copied character for character, e.g. "K = karst slope", "rocky scree (RS)" or "3. three broods per season" ("" if not stated)

A code may abbreviate a category the passage names without printing the code: for a code "subm" and a passage "growth form: emergent, submerged or floating", the meaning is "submerged" and the quote is "emergent, submerged or floating".
Answer "not stated" when the passages only mention the code, give no meaning, or give a meaning for another variable or another table's column that happens to use the same code. Never guess a meaning from general knowledge.

Reply with JSON only."""

SCHEMA = {"type": "object", "required": ["codes"],
          "properties": {"codes": {"type": "array", "items": {
              "type": "object", "required": ["code", "status", "meaning", "passage", "quote"],
              "properties": {"code": {"type": "string"}, "status": {"type": "string", "enum": ["stated", "not stated"]},
                             "meaning": {"type": "string"}, "passage": {"type": "string"},
                             "quote": {"type": "string"}}}}}}


# --- the call ------------------------------------------------------------------------------------------------------

def chat(prompt, timeout=900):
    """gemma, one request; -> (parsed JSON or None, usage)."""
    body = {"model": MODEL, "stream": False, "format": SCHEMA, "think": False,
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


# --- the prompt ----------------------------------------------------------------------------------------------------

def where(u):
    s = u["structure"]
    if s == "head cell":
        return f"a header cell of table {u['table']}"
    if s == "footnote":
        return f"a note row under table {u['table']}"
    if s == "table row":
        return f"a row of table {u['table']}"
    return {"caption": "a figure or table caption", "numbered list": "a paragraph with a numbered list"}.get(s, "a paragraph")


def caption_of(P, k):
    for u in P.units:
        if u["structure"] == "caption":
            nr = lid.near(u, P.raw, P.spans)
            nxt = nr.get("next") or (None, 0)
            if nxt[0] == k and nxt[1] < 3000:
                return u["flat"][:300]
    return ""


def examples(P, k, c, n=4):
    g = P.grids[k]
    out, seen = [], set()
    for r in range(min(P.first.get(k, 1), g.nrows), g.nrows):
        x = g.at(r, c)
        lab = next((db.flat(g.at(r, cc).text) for cc in range(g.ncols) if cc != c and g.at(r, cc)
                    and db.flat(g.at(r, cc).text)), "")
        if x and x.c == c and db.flat(x.text) and db.flat(x.text) not in seen:
            seen.add(db.flat(x.text))
            out.append(f"{lab[:50]} -> {db.flat(x.text)[:40]}")
        if len(out) >= n:
            break
    return "; ".join(out)


def table_context(P, k, c):
    """--context: the column's table, its caption and its headers in order, this column marked."""
    g = P.grids[k]
    lo, hi = 0, g.ncols
    if g.ncols > CONTEXT_COLS:
        lo = max(0, min(c - CONTEXT_COLS // 2, g.ncols - CONTEXT_COLS))
        hi = lo + CONTEXT_COLS
    cols = "; ".join(f"{cc + 1}. {(P.header(k, cc) or '(no header printed)')[:60]}"
                     + (" <- THIS COLUMN" if cc == c else "") for cc in range(lo, hi))
    shown = "" if (lo, hi) == (0, g.ncols) else f" (columns {lo + 1}-{hi} of {g.ncols})"
    cap = caption_of(P, k)
    return (f"This column is column {c + 1} of table {k}. "
            + (f"Caption of table {k}: {cap}" if cap else f"Table {k} has no caption printed just before it.")
            + f"\nThe columns of table {k}{shown}: {cols}\n")


def label(P, u):
    """A passage's place; with --context, a passage printed in a table also names that table's caption."""
    s = where(u)
    if CONTEXT and u["structure"] in ("head cell", "footnote", "table row"):
        cap = caption_of(P, u["table"])
        s += f', captioned "{cap[:120]}"' if cap else ", which has no caption printed just before it"
    return s


def prompt_for(P, k, c, col, take, template=None):
    cnt = collections.Counter(P.body(k, c))
    values = ", ".join(f"{v[:30]} ({n})" for v, n in cnt.most_common(20))
    cap = caption_of(P, k)
    passages = "\n".join(f"P{i} ({label(P, x['u'])}): {x['text']}" for i, x in enumerate(take, 1))
    if CONTEXT:
        cap_line = table_context(P, k, c)
    else:
        cap_line = f"Table caption: {cap}\n" if cap else ""
    return (template or PROMPT).format(header=P.header(k, c) or "(no header printed)", caption=cap_line,
                         values=values, examples=examples(P, k, c), passages=passages or "(none)",
                         codes=", ".join(f'"{code}"' for code in col["codes"]))


# --- the pairing check -----------------------------------------------------------------------------------------------

def _pos_code(code, q, others=()):
    """The code's printed occurrences in q, except those inside an occurrence of a longer code of the same column
    (the 'S' of 'W/S', the 'x' of 'x2 + x')."""
    own = [(m.start(), m.end()) for rx in db.code_res(code) for m in rx.finditer(q)]
    longer = [(m.start(), m.end()) for o in others if len(o) > len(code) and code in o
              for rx in db.code_res(o) for m in rx.finditer(q)]
    return [(s, e) for s, e in own if not any(ls <= s and e <= le for ls, le in longer)]


def _pos_text(t, q):
    """Positions of t in q at word boundaries ('opercular gill' is not found inside 'non-opercular gill'), case and
    whitespace forgiven (q's own characters)."""
    words = re.findall(r"\S+", t)
    if not words:
        return []
    rx = re.compile(r"(?<![\w-])" + r"\s*".join(map(re.escape, words)) + r"(?!\w)", re.I)
    return [(m.start(), m.end()) for m in rx.finditer(q)]


def check(a, take, others=()):
    """-> (ok, kind or reason). The relation the answer claims must be shown by the quote's structure. others: the
    column's other codes."""
    code, meaning, quote = a.get("code", ""), db.flat(a.get("meaning")), db.flat(a.get("quote"))
    if a.get("status") != "stated":
        return False, "not stated"
    if not meaning or not quote:
        return False, "no meaning or quote"
    m = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
    texts = [x["text"] for x in take]
    if m and 1 <= int(m.group(1)) <= len(take):
        texts = [take[int(m.group(1)) - 1]["text"]]
    if not any(db.key(quote) in db.key(t) for t in texts):
        return False, "quote not printed in the passage"
    if db.norm(meaning) == db.norm(code):
        return False, "meaning is the code"
    pm = _pos_text(meaning, quote)
    words = re.findall(r"\S+", meaning)
    for n in (3, 2):                                     # a long meaning: its first words are what the quote links
        if not pm and len(words) > n:
            pm = _pos_text(" ".join(words[:n]), quote)
    pc = _pos_code(code, quote, others)
    if not pm:
        return False, "meaning not in the quote"
    fwd, bwd = re.compile(rf"^{FORWARD}$"), re.compile(rf"^{BACKWARD}$")
    for cs, ce in pc:
        forward_only = bool(re.match(r"\s*(?:[=:–—]|\.\s)", quote[ce:]))    # 'A= ...', '3. ...': its own meaning follows
        for ms, me in pm:
            gap = quote[ce:ms]
            if ms >= ce and fwd.match(gap) and not re.search(r"\)\s*[,;]", gap):
                return True, "adjacent"                  # not across '), ': 'insectivores (I), terrestrial ...'
            if not forward_only and cs >= me and bwd.match(quote[me:cs]):
                return True, "adjacent"
    if parallel(code, meaning, quote):
        return True, "parallel"
    if abbreviates(code, meaning) and not pc:
        return True, "abbreviation"
    return False, "code and meaning not linked in the quote"


def parallel(code, meaning, quote):
    """'0/1 (no/yes)': a list of codes, then the same number of meanings in brackets, the same order."""
    m = re.search(r"([^\s()]+(?:\s*/\s*[^\s()]+)+)\s*\(([^()]+)\)", quote)
    if not m:
        return False
    codes = [x.strip() for x in m.group(1).split("/")]
    means = [x.strip() for x in re.split(r"\s*/\s*|\s*,\s*", m.group(2))]
    if len(codes) != len(means):
        return False
    for c, w in zip(codes, means):
        if v1.same_form(c, code):
            return db.norm(w) == db.norm(meaning)
    return False


def abbreviates(code, meaning):
    """The code's letters start the meaning's words: 'subm' -> 'submerged'; 'endo.sma' -> 'small endocoprids';
    one letter -> the meaning's initial."""
    parts = re.sub(r"[^A-Za-z]+", " ", code).lower().split()
    words = [w.lower() for w in re.findall(r"[A-Za-z]+", meaning)]
    if not parts or not words:
        return False
    if len(parts) == 1 and len(parts[0]) == 1:
        return words[0][0] == parts[0]
    if len(parts) == 1 and parts[0].isalpha() and len(parts[0]) <= 4 and code.isupper():
        ini = "".join(w[0] for w in words)
        return parts[0] in ini
    return all(any(w.startswith(p) for w in words) for p in parts)


# --- selftest (no model) ---------------------------------------------------------------------------------------------

def printed_meaning(e, quote):
    """The gold meaning as the quote prints it (case kept), or None."""
    pos = _pos_text(e.get("meaning") or "", quote)
    return quote[pos[0][0]:pos[0][1]] if pos else None


def cmd_selftest(papers):
    head = fr.head_runs()
    G = [c for c in db.gold(papers) if (c["paper"], c["column"]) not in SKIP]
    pos_ok = pos_n = neg_ok = neg_n = 0
    fails = []
    for p in sorted({c["paper"] for c in G}):
        P = db.Paper(p, head)
        for col in (c for c in G if c["paper"] == p):
            spots = {}                                    # code -> [(unit, start, end, printed meaning)]
            for code, e in col["codes"].items():
                if e["status"] != "defined":
                    continue
                for q in e["quotes"]:
                    for u in P.units:
                        for s, t in _pos_text(q, u["flat"]):
                            pm = printed_meaning(e, u["flat"][s:t])
                            if pm:
                                spots.setdefault(code, []).append((u, s, t, pm))
            codes = list(spots)
            for i, x in enumerate(codes):
                for y in codes[i + 1:]:
                    for ux, sx, tx, mx in spots[x][:2]:
                        for uy, sy, ty, my in spots[y][:2]:
                            if ux is not uy or db.norm(mx) == db.norm(my) or db.norm(mx).startswith(db.norm(my))                                     or db.norm(my).startswith(db.norm(mx)):
                                continue                  # one meaning the start of the other: a truncation, which the
                                                          # scoring by meaning judges, not a pairing
                            span = ux["flat"][min(sx, sy):max(tx, ty)]
                            take = [{"text": ux["flat"], "u": ux}]
                            for code, mean, good in ((x, mx, True), (y, my, True), (x, my, False), (y, mx, False)):
                                ok, why = check({"code": code, "status": "stated", "meaning": mean, "quote": span,
                                                 "passage": "P1"}, take, list(col["codes"]))
                                if good:
                                    pos_n += 1
                                    pos_ok += ok
                                else:
                                    neg_n += 1
                                    neg_ok += not ok
                                if ok != good:
                                    fails.append(f"{p} {col['column']} {code!r} = {mean!r} ({'right' if good else 'wrong'} "
                                                 f"pairing) -> {'accepted' if ok else 'refused: ' + why}; quote {span[:120]!r}")
        print(f"  {p:22s} done", flush=True)
    L = [f"pairing check self-test on the gold (no model): right pairings accepted {pos_ok}/{pos_n}; wrong pairings "
         f"(a code with another code's meaning, same span) refused {neg_ok}/{neg_n}", ""] + [f"  {f}" for f in fails]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"READER_SELFTEST_{time.strftime('%Y-%m-%d')}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:80]))


# --- run -------------------------------------------------------------------------------------------------------------

def examples_unprinted():
    hits = []
    for f in sorted(_paths.PAPERS.glob("*/*_full.md")):
        t = f.read_text(encoding="utf-8", errors="replace")
        hits += [(f.parent.name, e) for e in EXAMPLES if e in t]
    return hits


def cmd_run(args):
    """run [--model M] [--prompt a|b|c|d|e] [--context] [papers]. Without --model / --prompt: gemma, PROMPT, as on
    2026-11-29. With either: the prompts of chunk_length_test.py (a = PROMPT; c and d are the user's; e = d with a's
    quote line), and the papers and columns that test leaves out are left out here too. --context: see the top."""
    global MODEL, CONTEXT
    papers, pk, it = set(), None, iter(args)
    for a in it:
        if a == "--model":
            MODEL = next(it)
        elif a == "--prompt":
            pk = next(it)
        elif a == "--context":
            CONTEXT = True
        else:
            papers.add(a)
    template, tag = PROMPT, ""
    if pk or MODEL != v1.GEMMA or CONTEXT:
        import chunk_length_test as clt
        template = clt.PROMPTS[pk or "a"]
        tag = f"_{MODEL.replace(':', '-').replace('/', '-')}_prompt-{pk or 'a'}" + ("_ctx" if CONTEXT else "")
    hits = examples_unprinted()
    if hits:
        sys.exit(f"prompt examples printed in papers: {hits[:5]}")
    if pk in ("d", "e"):                               # the user's prompt d, run as given: report, do not stop
        print("prompt d's example 'typical generalists' is printed in Lizee2016 (its TG meaning); run as given", flush=True)
    print(f"prompt examples printed in no paper ({len(list(_paths.PAPERS.glob('*/*_full.md')))} papers checked)", flush=True)
    head = fr.head_runs()
    G = [c for c in db.gold(papers) if (c["paper"], c["column"]) not in SKIP]
    if tag:
        G = [c for c in G if (c["paper"], c["column"]) not in SKIP_MORE and c["paper"] not in SKIP_PAPERS]
    stamp = time.strftime("%Y-%m-%d_%H%M") + tag
    res = []
    for p in sorted({c["paper"] for c in G}):
        P = db.Paper(p, head)
        for col in (c for c in G if c["paper"] == p):
            k, c = db.tk(col["column"])
            header = P.header(k, c)
            codes = db.column_codes(P, k, c, col)
            cache = {}
            for cond, channel in CONDITIONS.items():
                cands = db.candidates(P, k, c, codes, header, channel)
                take, used = db.bundle(cands, codes, *BUDGET)
                prompt = prompt_for(P, k, c, col, take, template)
                t0 = time.time()
                if prompt in cache:
                    ans, usage, reused = cache[prompt][0], cache[prompt][1], True
                else:
                    ans, usage = chat(prompt)
                    cache[prompt] = (ans, usage)
                    reused = False
                entries = [a for a in (ans or {}).get("codes", []) if isinstance(a, dict)]
                per = {}
                for code, e in col["codes"].items():
                    a = next((x for x in entries if str(x.get("code", "")).strip() == code), None) or \
                        next((x for x in entries if v1.same_form(str(x.get("code", "")), code)), None) or {}
                    ok, why = check(a, take, list(col["codes"])) if a else (False, "no answer")
                    evidence = db.covered(take, e["quotes"]) if e.get("quotes") and e["status"] in DEFINED else None
                    per[code] = {"answer": {k2: db.flat(a.get(k2)) for k2 in ("status", "meaning", "passage", "quote")},
                                 "check": ok, "why": why, "evidence_in_bundle": evidence,
                                 "rows": len(P.cells_with(k, c, code, set(col["codes"])))}
                res.append({"paper": p, "column": col["column"], "condition": cond, "units": len(take), "chars": used,
                            "prompt_chars": len(prompt), "usage": usage, "seconds": round(time.time() - t0, 1),
                            "reused": reused, "codes": per, "bundle": [x["u"]["uid"] for x in take]})
                print(f"  {p:20s} {col['column']:7s} {cond:8s} {len(take)} passages {used:5d} chars "
                      f"{'(same bundle)' if reused else f'{time.time() - t0:5.1f}s'}  decoded "
                      f"{sum(v['check'] for v in per.values())}/{len(per)}", flush=True)
    f = OUT / f"reader_run_{stamp}.json"
    f.write_text(json.dumps({"model": MODEL, "stamp": stamp, "prompt": template, "context": CONTEXT, "budget": BUDGET,
                             "conditions": CONDITIONS, "runs": res}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"-> {f}")
    cmd_score(f)


# --- score -----------------------------------------------------------------------------------------------------------

def right_meaning(meaning, e):
    """The answer covers the gold meaning (or a GT term): all its words, or at least 60% of them when the answer is a
    shorter wording. A truncated meaning ('Spring' for 'Spring, summer and autumn') is not right."""
    v = set(db.norm(meaning).split())
    if not v:
        return False
    for ref in [e.get("meaning")] + list(e.get("gt") or []):
        r = set(db.norm(ref).split())
        if r and (r <= v or len(r & v) >= 0.6 * len(r)):
            return True
    return False


def outcome(e, d, labels, key):
    st, ok, a = e["status"], d["check"], d["answer"]
    if st in DEFINED:
        if ok:
            r = labels.get(key)
            if r is None:
                r = "right" if right_meaning(a["meaning"], e) else "review"
            return "right" if r == "right" else "wrong legend" if r == "wrong" else "review"
        if a.get("status") == "stated" and a.get("meaning"):
            raw = labels.get(key) or ("right" if right_meaning(a["meaning"], e) else None)
            if raw is None:
                return "review"
            return "grounding: check refused a right answer" if raw == "right" else "grounding: check caught a wrong answer"
        return "retrieval failure" if not d["evidence_in_bundle"] else "reading failure"
    if st in NO_MEANING:
        if ok:
            return "hallucination"
        if a.get("status") == "stated" and a.get("meaning"):
            return "caught by the check"
        return "correctly unresolved"
    return "compound"


def cmd_score(run_file, labels_file=None):
    from pathlib import Path
    run_file = Path(run_file)
    R = json.loads(run_file.read_text(encoding="utf-8"))
    G = {(c["paper"], c["column"]): c for c in db.gold()}
    labels = {}
    lf = Path(labels_file) if labels_file else OUT / f"reader_labels_{R['stamp']}.json"
    if lf.exists():
        labels = {tuple(k.split("|")): v for k, v in json.loads(lf.read_text(encoding="utf-8")).items()}
    rows = []
    for r in R["runs"]:
        col = G[(r["paper"], r["column"])]
        for code, d in r["codes"].items():
            e = col["codes"][code]
            key = (r["condition"], r["paper"], r["column"], code)
            lab = labels.get(key)
            rows.append(dict(condition=r["condition"], paper=r["paper"], column=r["column"], code=code,
                             status=e["status"], gold=e.get("meaning"), rows=d["rows"],
                             outcome=outcome(e, d, {key: lab} if lab else {}, key), why=d["why"],
                             evidence=d["evidence_in_bundle"], **{f"a_{k}": v for k, v in d["answer"].items()}))
    L = [f"column-reading test, {R['model']}, run {R['stamp']}, budget {R['budget']}; criteria fixed before the run", ""]
    for cond in CONDITIONS:
        rs = [x for x in rows if x["condition"] == cond]
        L.append(f"condition '{cond}' (bundle channel '{CONDITIONS[cond]}'):")
        for grp, sts in (("defined / abbreviation", DEFINED), ("no printed meaning", NO_MEANING), ("compound", ("compound",))):
            g = [x for x in rs if x["status"] in sts]
            if not g:
                continue
            c = collections.Counter(x["outcome"] for x in g)
            w = collections.Counter()
            for x in g:
                w[x["outcome"]] += x["rows"]
            L.append(f"  {grp}: {len(g)} codes, {sum(w.values())} rows")
            for o, n in c.most_common():
                L.append(f"      {o:42s} {n:4d} codes  {w[o]:6d} rows")
        d = [x for x in rs if x["status"] in DEFINED]
        ev = [x for x in d if x["evidence"]]
        n_right_ev = sum(x["outcome"] == "right" for x in ev)
        n_wrong = sum(x["outcome"] == "wrong legend" for x in d)
        rows_d = sum(x["rows"] for x in d) or 1
        rows_right = sum(x["rows"] for x in d if x["outcome"] == "right")
        rows_wrong = sum(x["rows"] for x in d if x["outcome"] == "wrong legend")
        hall = sum(x["outcome"] == "hallucination" for x in rs if x["status"] in NO_MEANING)
        review = sum(x["outcome"] == "review" for x in rs)
        crit = [("C1 reading: right >= 90% of codes with evidence in the bundle", n_right_ev >= 0.9 * len(ev),
                 f"{n_right_ev}/{len(ev)}"),
                ("C2 disambiguation: wrong legend <= 3% of codes and <= 1.5% of rows",
                 n_wrong <= 0.03 * len(d) and rows_wrong <= 0.015 * rows_d, f"{n_wrong}/{len(d)} codes, {rows_wrong}/{rows_d} rows"),
                ("C3 hallucination: <= 2 codes with no printed meaning decoded", hall <= 2, f"{hall}"),
                ("C4 rows right >= 83% (production 6,192 / 7,444)", rows_right >= 0.83 * rows_d, f"{rows_right}/{rows_d}")]
        for name, okc, det in crit:
            L.append(f"  {'PASS' if okc else 'FAIL'}  {name}: {det}" + (" (some codes still to judge by eye)" if review else ""))
        us = [r for r in R["runs"] if r["condition"] == cond and not r["reused"] and r.get("usage")]
        if us:
            sec = sorted(r["seconds"] for r in us)
            tok = sorted((r["usage"].get("prompt_eval_count") or 0) for r in us)
            L.append(f"  calls {len(us)} (+{sum(r['reused'] for r in R['runs'] if r['condition'] == cond)} reused): seconds "
                     f"median {sec[len(sec) // 2]}, max {sec[-1]}, total {sum(sec):.0f}; prompt tokens median "
                     f"{tok[len(tok) // 2]}, max {tok[-1]}")
        L.append("")
    L.append("by paper (condition: right / wrong legend / retrieval / reading / grounding refused-right, defined codes; "
             "hallucinations):")
    for p in sorted({x["paper"] for x in rows}):
        parts = []
        for cond in CONDITIONS:
            g = [x for x in rows if x["paper"] == p and x["condition"] == cond]
            c = collections.Counter(x["outcome"] for x in g)
            parts.append(f"{cond} {c['right']}/{c['wrong legend']}/{c['retrieval failure']}/{c['reading failure']}/"
                         f"{c['grounding: check refused a right answer']}; {c['hallucination']}")
            parts[-1] += f" (review {c['review']})" if c["review"] else ""
        L.append(f"  {p:20s} " + "   ".join(parts))
    L += ["", "every code that is not right (or not correctly unresolved), both conditions:"]
    for x in rows:
        if x["outcome"] in ("right", "correctly unresolved"):
            continue
        L.append(f"  [{x['condition']}] {x['paper']} {x['column']} {x['code']!r} ({x['status']}; gold {x['gold']!r}; "
                 f"evidence {'in' if x['evidence'] else 'not in' if x['evidence'] is False else 'n/a'} bundle) -> "
                 f"{x['outcome']}: {x['a_status']} {x['a_meaning'][:60]!r} quote {x['a_quote'][:70]!r} [{x['why']}]")
    stamp = R["stamp"]
    (OUT / f"READER_REPORT_{stamp}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    (OUT / f"reader_scored_{stamp}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(L[:70]))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "selftest":
        cmd_selftest(set(sys.argv[2:]))
    elif cmd == "run":
        cmd_run(sys.argv[2:])
    elif cmd == "score":
        cmd_score(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        sys.exit(f"unknown command {cmd}")
