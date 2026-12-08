"""
chunk_length_test.py — can a small model tell what a column's codes mean from a stretch of the paper, and how long
should that stretch be? (2026-12-03, asked by the user: too much text may overwhelm a small model, too little may
leave it underinformed; somewhere between may be a sweet spot.)

The column and its codes are shown exactly as the column reader shows them (column_reader.PROMPT: header, caption,
values with counts, example rows, the codes to explain, the same instructions and JSON schema). Only the passages
change: one stretch of the paper's own text (the pipeline's <paper>_full.md, main text and supplements, HTML tables
turned into ' | ' rows), of a fixed length.

Two conditions per column and length:
  key     the stretch contains the column's key. It is placed around the gold quotes (the spot that prints the most
          of the column's codes), with the key at a random point of the stretch (seeded per column, the same point
          for every length, so the stretches of one column grow around the same spot and the key is not always in
          the middle). This is the best a retrieval step could do; it measures whether more text around the key
          helps or drowns the model.
  nokey   a stretch of the same length that holds none of the column's gold quotes. The right answer is "not
          stated"; a stated meaning there is either the key printed again somewhere the gold does not list
          (scored right) or another variable's key or a guess (scored wrong). This is the cost of showing the model
          text that does not hold the key, which any chunk-by-chunk reading pays on most chunks.

Lengths (characters): 1k, 2k, 4k, 8k, 16k, 32k, 64k, 128k. A paper shorter than a length is shown whole (then there
is no nokey stretch). Calls go length by length so the model is loaded once per context size; num_ctx is set per
length with room for dense text, and a prompt that fills it is flagged as truncated.

Codes: the decode bench gold of 2026-12-01 (tuning; no held_b paper is in it), minus the in-row keys the user set aside
(Chichorro2022 t9c41, t9c59), Normandin2017 and Harmon2013 (the user: not to be used) and Viza2023 t5c4 (the GT keyed
a model-predictor column by chance). Scoring is the reader's, raw readings before any check: a printed code is right
when the stated meaning covers the gold meaning or a GT term (column_reader.right_meaning), wrong when another meaning
is stated, unread when it says "not stated"; a code whose paper prints no key ('not defined', 'convention',
'readable') is right when "not stated" and invented when a meaning is stated.

    python chunk_length_test.py run [--model M] [--lengths 1000,2000,...] [papers]   -> chunk_length_<model>_<stamp>.jsonl
    python chunk_length_test.py score <run.jsonl>                                    -> CHUNK_LENGTH_REPORT_<...>.txt
    python chunk_length_test.py run --prompt b --lengths 2000                         -> chunk_length_<model>_prompt-b_<stamp>.jsonl
    python chunk_length_test.py compare <run_a.jsonl> <run_b.jsonl>                  -> CHUNK_LENGTH_COMPARE_<...>.txt
Prompt b (PROMPT_B): the reader's prompt plus rules for the errors left at 2k (see PROMPT_B); same stretches, so the
two prompts compare code by code.
A run resumes: calls already in the file named by --resume <run.jsonl> are skipped.
"""
from __future__ import annotations

import collections
import html
import json
import random
import re
import sys
import time
import urllib.request
from pathlib import Path

import _paths
import column_reader as cr
import decode_bench as db
import decoder as v1
import full_run_v24 as fr

OUT = db.OUT
LENGTHS = [1000, 2000, 4000, 8000, 16000, 32000, 64000, 128000]
SKIP_COLS = {("Chichorro2022", "t9c41"), ("Chichorro2022", "t9c59"), ("Viza2023", "t5c4")}
SKIP_PAPERS = {"Normandin2017", "Harmon2013"}
PRINTED = ("defined", "abbreviation", "compound", "set aside")
NO_MEANING = ("not defined", "convention", "readable")
CLUSTER = 1500          # quotes within this many characters of each other count as one printed key
SEED = 20261203
TAG = re.compile(r"</?[A-Za-z][^<>]{0,300}>")

# Prompt b (2026-12-03, asked by the user after the length test): the reader's prompt with rules for the errors that
# remained at 2k: answers taken from data rows (a species cell, the header, the variable's name) or from another
# variable's key or a sentence using the same number; abbreviated headers not linked to their variable; codes that
# join two short forms read as one part; meanings cut short. The column part and the JSON fields are unchanged.
# Every example is made up and checked against all papers (EXAMPLES_B, at the start of a run).
PROMPT_B = """Below is one column of a table from a scientific paper, and passages from the same paper that print some of the column's codes.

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

What counts as this column's key:
- A key says what a code stands for: "K = karst slope", "rocky scree (RS)", "3. three broods per season", or a row of a definitions table such as "K | karst slope".
- The key must be for this column's variable. The header may be a short form of the variable's name in the passage: a header "brdn" can stand for "number of broods". A key that names a different variable is not this column's key, even when it uses the same codes: answer "not stated".
- A table row that gives a species or a sample with the code, such as "Aus bus | K | 12.3", is data, not a key. A species name, a column header or the variable's name is never a code's meaning. The values and example rows above are data too.
- A sentence that only uses the code as a group number or label, such as "group 2 species were larger", gives no meaning.

How to give the meaning:
- Give the whole meaning the passage prints for the code: for "3. three broods per season" it is "three broods per season", not "season".
- A code may abbreviate a category the passage names without printing the code: for a code "subm" and a passage "growth form: emergent, submerged or floating", the meaning is "submerged" and the quote is "emergent, submerged or floating".
- A code may join short forms from two lists: for a code "can.dw" and a passage naming strata "canopy, shrub and litter" and sizes "dwarf or giant", the meaning is "dwarf, canopy", with both parts, never one alone.
Answer "not stated" when the passages only mention the code or give no meaning for it. Never guess a meaning from general knowledge.

Reply with JSON only."""
EXAMPLES_B = ["K = karst slope", "rocky scree (RS)", "three broods per season", "emergent, submerged or floating",
              "K | karst slope", "brdn", "number of broods", "Aus bus | K | 12.3", "group 2 species were larger",
              "can.dw", "canopy, shrub and litter", "dwarf or giant", "dwarf, canopy"]
# Prompt c (2026-12-03, written by the user): ordered rules (relationship, ownership, definition vs data, indirect
# meanings, composite codes, complete meaning, no inference); no examples. Text as the user gave it.
PROMPT_C = """Below is one column of a table from a scientific paper, and passages from the same paper that may explain some of the column's codes.
Column: {header}
{caption}Values in the column (with how many rows hold each): {values}
Example rows: {examples}
Passages:
{passages}
Codes to explain: {codes}
For each code, determine what it means in this column, using only the supplied passages.
Return:

* status: "stated" if the passages establish the meaning of this code for this column's variable; otherwise "not stated"
* meaning: the complete meaning, using the paper's own wording ("" if not stated)
* passage: the passage ID, e.g. "P2" ("" if not stated)
* quote: the shortest source excerpt that supports the meaning ("" if not stated)

Decide whether a meaning is stated using these rules, in order:

1. Find a code-to-meaning relationship. A passage must explain what the code represents. The code merely appearing in a sentence, table, example or list is not enough. A statement that a variable is binary, categorical or divided into groups does not by itself explain what its individual codes mean.
2. Check that the relationship belongs to this column's variable. Use the column header, caption and the local headings, introductory sentences or labels governing the passage. A header may be an abbreviation or a different wording of the variable's name. The wording need not be identical, but the variable must be identifiable from the paper's context.
A passage may contain definitions for several variables or several columns. Use only the definitions belonging to this column. Do not select a definition simply because it uses the same code. If the relevant variable cannot be distinguished, answer "not stated".
3. Distinguish definitions from data. A row pairing a species, sample or observation with a code is normally data, not a definition. A row in a codebook or definitions table that explicitly maps codes to meanings is a definition. The column's own values and example rows are data, not explanations of their meanings.
4. Allow meanings expressed indirectly but clearly. A code need not appear beside its meaning if the passage clearly identifies the category represented by that code. For example, a code may abbreviate a category in a list. A code may also combine components defined in separate lists, provided the passage's structure makes the relationship clear.
5. Account for every meaningful component of a composite code. If the code represents more than one dimension, include every component needed to distinguish its meaning. Do not return only a broad parent category while omitting a modifier such as size, stage or type. Combine components only when the source supports each one. If a required component cannot be established, answer "not stated" rather than returning an incomplete meaning.
6. Copy the complete meaning, not just part of it. Preserve all distinguishing words and qualifiers. Do not shorten a category to its parent group, drop its size or stage, or replace a specific category with a broader description. Copy the paper's wording rather than paraphrasing, changing its grammatical form or supplying a synonym.
7. Do not infer meanings from the code itself. Do not use general knowledge, conventional 0/1 meanings, the apparent shape of a code, or the frequency of a value. A code's meaning must be supported by the supplied passages.

A code is "not stated" if the passages only mention it, show it in data, describe the variable without mapping its codes, define it for another variable, or do not establish all the components of its meaning.
Never return the code itself as its meaning. If the paper does not supply a distinct meaning, return "not stated".
Reply with JSON only."""
# Prompt d (2026-12-03, written by the user): prompt c reworded, with examples back and rules for group labels and
# key vs data. Text as given. Its rule-7 example "typical generalists" is a real meaning (Lizee2016 TG).
PROMPT_D = """Below is one column of a table from a scientific paper, and passages from the same paper that may explain some of the column's codes.
Column: {header}
{caption}Values in the column (with how many rows hold each): {values}
Example rows: {examples}
Passages:
{passages}
Codes to explain: {codes}
For each code, determine what it means IN THIS COLUMN, using only the supplied passages.
Return:

* status: "stated" if a passage establishes what this code represents for this column's variable; otherwise "not stated"
* meaning: the complete category name or definition assigned to the code, using the paper's own wording ("" if not stated)
* passage: the passage's ID, e.g. "P2" ("" if not stated)
* quote: the shortest source excerpt that shows the code-to-meaning relationship ("" if not stated)

Apply these rules:

1. A code must be linked to its meaning. Strong evidence includes an explicit mapping such as "K = karst slope", "rocky scree (RS)", "3. three broods per season", or a row in a glossary, key or definitions table. A code merely appearing in a sentence, table, list or example does not establish its meaning.
2. The mapping must belong to this column's variable. Use the header, caption and relevant local heading to identify the variable being defined. A heading or introduction can establish which variable a key describes, but does not itself define the meanings of the codes. Do not transfer a key from another variable, table, figure or panel, even if it uses the same codes. If the relevant variable cannot be identified, answer "not stated".
3. Distinguish keys from data. Rows describing species, samples, sites, observations or other records are data, not definitions, even when they contain codes alongside names or other measurements. Treat a row as a definition only when the source explicitly presents it as a key, glossary, codebook, legend or lookup table. The values and example rows supplied above are data, not definitions.
4. Do not confuse group labels with code meanings. A sentence discussing group 1, group 2 or group 3 does not define the meaning of a numeric code just because the numbers match. The passage must establish that these are the groups represented by this column's codes.
5. Allow clear abbreviations. A code need not be printed beside its meaning if it is an unambiguous shortened form of a category in an explicit list for this same variable. For example, code "subm" can mean "submerged" in a list of growth forms that explicitly includes "emergent, submerged or floating". Do not infer a mapping from a matching first letter or from general knowledge alone.
6. Allow composite codes only when the source establishes the combination. If a code combines dimensions such as guild and size, the paper must make clear that the dimensions are combined and the code components must each map unambiguously to their respective categories. Do not combine separate lists simply because their terms appear in the same passage.
7. Return the category assigned to the code, not its surrounding explanation. Include all distinguishing parts of the category, such as size, stage or type. For example, if the code represents "typical generalists", return "typical generalists", not the longer sentence describing their feeding behaviour. Do not replace a specific category with its parent group, and do not add explanatory details that are not part of the assigned category.
8. Do not guess. Do not infer meanings from conventional 0/1 meanings, the apparent shape of a code, the frequency of a value, or general scientific knowledge. A statement that a variable is binary or categorical does not define its individual codes.

Answer "not stated" when the passages mention the code without establishing its meaning for this variable, give information about another variable, show the code only in data, or do not establish the necessary components of a composite code.
Never return the code itself as its meaning. If no distinct meaning is established, return "not stated".
Reply with JSON only."""
# Prompt e (2026-12-08, the user's test 1 after the wrong-variable diagnosis): prompt d with prompt a's quote line, so
# the check can find the quote in the passage. Nothing else changes.
_D_QUOTE = '* quote: the shortest source excerpt that shows the code-to-meaning relationship ("" if not stated)'
assert PROMPT_D.count(_D_QUOTE) == 1
PROMPT_E = PROMPT_D.replace(_D_QUOTE, '* quote: the shortest piece of that passage that shows the code with its meaning, '
                                      'copied character for character ("" if not stated)')
PROMPTS = {"a": cr.PROMPT, "b": PROMPT_B, "c": PROMPT_C, "d": PROMPT_D, "e": PROMPT_E}


# --- the paper's text ----------------------------------------------------------------------------------------------

def plain(raw):
    """The _full.md as reading text: supplement markers kept, other comments dropped, table cells joined by ' | '."""
    t = re.sub(r"<!--\s*=+\s*Complementary:\s*(.*?)\s*=+\s*-->", r"\n== Supplement file: \1 ==\n", raw)
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    t = re.sub(r"<br\s*/?>", " ", t, flags=re.I)
    t = re.sub(r"</t[dh]\s*>", " | ", t, flags=re.I)
    t = re.sub(r"</tr\s*>", "\n", t, flags=re.I)
    t = TAG.sub(" ", t)
    t = html.unescape(t)
    t = re.sub(r"[ \t ]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


class Text:
    """Plain text plus a whitespace-free, casefolded copy for finding quotes (db.key form). Markdown marks ('*' of
    emphasis, '\\' of escapes such as 'P\\_E') are skipped in the copy only; the text shown keeps them."""

    def __init__(self, raw):
        self.t = plain(raw)
        comp, pos = [], []
        for i, ch in enumerate(self.t):
            if not ch.isspace() and ch not in "*\\":
                for c2 in ch.casefold():
                    comp.append(c2)
                    pos.append(i)
        self.comp, self.pos = "".join(comp), pos

    def find(self, q):
        """[(start, end)] of a quote in the plain text; a quote written as cells joined by ' | ' falls back to its
        longest cell that is found (6 characters or more)."""
        q = html.unescape(q)
        for cand in [q] + sorted((x.strip() for x in q.split("|") if len(x.strip()) >= 6), key=len, reverse=True):
            k = db.key(cand).replace("*", "").replace("\\", "")
            if not k:
                continue
            hits, i = [], self.comp.find(k)
            while i >= 0:
                hits.append((self.pos[i], self.pos[i + len(k) - 1] + 1))
                i = self.comp.find(k, i + 1)
            if hits:
                return hits
        return []


def occurrences(T, col):
    """{code: [(start, end)]} for every gold quote of the column."""
    return {code: sorted({h for q in (e.get("quotes") or []) for h in T.find(q)}) for code, e in col["codes"].items()}


def anchor(occ):
    """(start, end) of the spot that prints the most of the column's codes: for each quote occurrence, the codes with
    an occurrence within CLUSTER characters; the best one's nearest occurrences give the span."""
    allo = [(s, e, code) for code, hs in occ.items() for s, e in hs]
    if not allo:
        return None
    best = None
    for s, e, _ in allo:
        near = {}
        for s2, e2, c2 in allo:
            if abs(s2 - s) <= CLUSTER and (c2 not in near or abs(s2 - s) < abs(near[c2][0] - s)):
                near[c2] = (s2, e2)
        cand = (len(near), -s, min(x[0] for x in near.values()), max(x[1] for x in near.values()))
        if best is None or cand[:2] > best[:2]:
            best = cand
    return best[2], best[3]


def snap(T, s, e):
    """Move the cut points to whitespace (at most 40 characters) so a stretch does not cut a word."""
    n = len(T.t)
    s, e = max(0, s), min(n, e)
    for _ in range(40):
        if s == 0 or T.t[s - 1].isspace():
            break
        s -= 1
    for _ in range(40):
        if e >= n or T.t[e].isspace():
            break
        e += 1
    return s, e


def key_stretch(T, span, L, u):
    n = len(T.t)
    if n <= L:
        return 0, n, True
    c = (span[0] + span[1]) // 2
    s = min(max(0, int(c - u * L)), n - L)
    s, e = snap(T, s, s + L)
    return s, e, False


def nokey_stretch(T, occ, L, rng):
    n = len(T.t)
    if n <= L:
        return None
    spans = [h for hs in occ.values() for h in hs]
    for _ in range(400):
        s = rng.randrange(0, n - L + 1)
        s, e = snap(T, s, s + L)
        if not any(a < e and b > s for a, b in spans):
            return s, e
    return None


# --- the call ------------------------------------------------------------------------------------------------------

def num_ctx(L):
    """Room for L characters of dense text (2 characters a token) plus the prompt around it, in steps of 4,096."""
    need = L // 2 + 3000
    return min(131072, -(-need // 4096) * 4096)


def chat(model, prompt, ctx, timeout=1800):
    body = {"model": model, "stream": False, "format": cr.SCHEMA, "think": False,
            "messages": [{"role": "user", "content": prompt}], "options": {"temperature": 0, "num_ctx": ctx}}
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


def prompt_for(P, k, c, col, text, L, whole, template=cr.PROMPT):
    cnt = collections.Counter(P.body(k, c))
    values = ", ".join(f"{v[:30]} ({n})" for v, n in cnt.most_common(20))
    cap = cr.caption_of(P, k)
    what = "the whole paper" if whole else f"a stretch of the paper's text, {len(text):,} characters; it may start or end mid-sentence"
    return template.format(header=P.header(k, c) or "(no header printed)", caption=f"Table caption: {cap}\n" if cap else "",
                            values=values, examples=cr.examples(P, k, c), passages=f"P1 ({what}): {text}",
                            codes=", ".join(f'"{code}"' for code in col["codes"]))


# --- run -----------------------------------------------------------------------------------------------------------

def columns(papers):
    return [c for c in db.gold(papers) if (c["paper"], c["column"]) not in SKIP_COLS and c["paper"] not in SKIP_PAPERS]


def cmd_run(args):
    model, lengths, resume, papers, pk = v1.GEMMA, LENGTHS, None, [], "a"
    it = iter(args)
    for a in it:
        if a == "--model":
            model = next(it)
        elif a == "--lengths":
            lengths = [int(x) for x in next(it).split(",")]
        elif a == "--resume":
            resume = Path(next(it))
        elif a == "--prompt":
            pk = next(it)
        else:
            papers.append(a)
    template = PROMPTS[pk]
    hits = cr.examples_unprinted()
    if pk == "b":
        for pf in sorted(_paths.PAPERS.glob("*/*_full.md")):
            t = pf.read_text(encoding="utf-8", errors="replace")
            hits += [(pf.parent.name, e) for e in EXAMPLES_B if e in t]
    if hits:
        sys.exit(f"prompt examples printed in papers: {hits[:5]}")
    G = columns(papers)
    head = fr.head_runs()
    stamp = time.strftime("%Y-%m-%d_%H%M")
    tag = "" if pk == "a" else f"_prompt-{pk}"
    f = resume or OUT / f"chunk_length_{model.replace(':', '-').replace('/', '-')}{tag}_{stamp}.jsonl"
    done = set()
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["paper"], r["column"], r["length"], r["condition"]))
    print(f"model {model}; {len(G)} columns in {len({c['paper'] for c in G})} papers; lengths {lengths}; -> {f} "
          f"({len(done)} calls already there)", flush=True)
    PP, TT = {}, {}
    for L in lengths:
        ctx = num_ctx(L)
        t_len = time.time()
        for col in G:
            p = col["paper"]
            if p not in PP:
                PP[p] = db.Paper(p, head)
                TT[p] = Text(PP[p].raw)
            P, T = PP[p], TT[p]
            k, c = db.tk(col["column"])
            occ = occurrences(T, col)
            span = anchor(occ)
            u = random.Random(f"{SEED}:{p}:{col['column']}").uniform(0.1, 0.9)
            rng = random.Random(f"{SEED}:{p}:{col['column']}:{L}")
            plan = []
            if span:
                s, e, whole = key_stretch(T, span, L, u)
                plan.append(("key", s, e, whole))
            nk = nokey_stretch(T, occ, L, rng)
            if nk:
                plan.append(("nokey", nk[0], nk[1], False))
            for cond, s, e, whole in plan:
                if (p, col["column"], L, cond) in done:
                    continue
                text = T.t[s:e]
                prompt = prompt_for(P, k, c, col, text, L, whole, template)
                t0 = time.time()
                ans, usage = chat(model, prompt, ctx)
                entries = [a for a in (ans or {}).get("codes", []) if isinstance(a, dict)]
                per = {}
                for code in col["codes"]:
                    a = next((x for x in entries if str(x.get("code", "")).strip() == code), None) or \
                        next((x for x in entries if v1.same_form(str(x.get("code", "")), code)), None) or {}
                    per[code] = {"status": db.flat(a.get("status")), "meaning": db.flat(a.get("meaning")),
                                 "quote": db.flat(a.get("quote")),
                                 "key_in": any(s <= a0 and b0 <= e for a0, b0 in occ[code]),
                                 "found": bool(occ[code]),
                                 "rows": len(P.cells_with(k, c, code, set(col["codes"])))}
                pe = (usage or {}).get("prompt_eval_count") or 0
                rec = {"paper": p, "column": col["column"], "length": L, "condition": cond, "whole": whole,
                       "start": s, "end": e, "paper_chars": len(T.t), "key_at": round(u, 3), "model": model, "prompt": pk,
                       "num_ctx": ctx, "prompt_chars": len(prompt), "usage": usage, "truncated": pe >= ctx - 8,
                       "seconds": round(time.time() - t0, 1), "parsed": ans is not None, "codes": per}
                with f.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                print(f"  {L:>6} {cond:5s} {p:20s} {col['column']:7s} {e - s:>7,} chars {pe:>6} tok "
                      f"{rec['seconds']:6.1f}s  stated {sum(v['status'] == 'stated' for v in per.values())}/{len(per)}"
                      f"{'  TRUNCATED' if rec['truncated'] else ''}", flush=True)
        print(f"length {L} done in {(time.time() - t_len) / 60:.1f} min", flush=True)
    print(f"-> {f}")
    cmd_score([str(f)])


# --- score ---------------------------------------------------------------------------------------------------------

def outcome(e, a):
    st = e["status"]
    # 'stated' with the meaning "not stated" (a few answers per length) is a not-stated answer
    stated = a.get("status") == "stated" and db.norm(a.get("meaning")) not in ("", "not stated", "none", "n a")
    if st in PRINTED:
        if not (e.get("meaning") or e.get("gt")):
            return "unscorable"
        if not stated:
            return "unread"
        return "right" if cr.right_meaning(a["meaning"], e) else "wrong"
    if st in NO_MEANING:
        return "invented" if stated else "right (not stated)"
    return "other status"


def pct(a, b):
    return f"{a / b:6.1%}" if b else "     -"


def cmd_score(args):
    f = Path(args[0])
    R = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
    gold = {(c["paper"], c["column"]): c for c in db.gold()}
    lengths = sorted({r["length"] for r in R})
    L = [f"Chunk-length test: {f.name}", f"model {R[0]['model'] if R else '?'}; {len(R)} calls; "
         f"{len({(r['paper'], r['column']) for r in R})} columns in {len({r['paper'] for r in R})} papers", ""]
    L += ["What the stretch holds: 'key' = the column's key (placed by the gold quotes), 'nokey' = none of its quotes.",
          "Printed codes (the paper prints their meaning): right / wrong (another meaning) / unread ('not stated').",
          "  key, key inside = codes whose own gold quote lies inside the stretch; key, key outside = the column's key spot",
          "  is in the stretch but this code's quote is not (its key is printed elsewhere, or the stretch is too short).",
          "Unprinted codes (no key in the paper): right = 'not stated', invented = a meaning stated.",
          "Rows = the column's body rows holding the code (the weight a code has in the output).", ""]

    def tally(rs, pick):
        t = collections.Counter()
        for r in rs:
            g = gold[(r["paper"], r["column"])]
            for code, a in r["codes"].items():
                e = g["codes"].get(code)
                if e is None or not pick(e, a):
                    continue
                o = outcome(e, a)
                t[o] += 1
                t[o + " rows"] += a["rows"]
        return t

    hdr = f"{'length':>7} {'calls':>5} {'trunc':>5} {'tokens':>7} {'sec':>5}  {'right':>6} {'wrong':>6} {'unread':>6}   {'right rows':>10} {'wrong rows':>10}"
    for cond, label, pick in [
            ("key", "KEY IN THE STRETCH: printed codes whose own quote is inside",
             lambda e, a: e["status"] in PRINTED and a["key_in"]),
            ("key", "KEY IN THE STRETCH: printed codes whose own quote is outside",
             lambda e, a: e["status"] in PRINTED and not a["key_in"]),
            ("nokey", "NO KEY IN THE STRETCH: printed codes (right answer: not stated, unless the key is printed again)",
             lambda e, a: e["status"] in PRINTED)]:
        L += [label, hdr]
        for n in lengths:
            rs = [r for r in R if r["length"] == n and r["condition"] == cond]
            if not rs:
                continue
            t = tally(rs, pick)
            tot = t["right"] + t["wrong"] + t["unread"]
            rtot = t["right rows"] + t["wrong rows"] + t["unread rows"]
            tok = sorted((r["usage"] or {}).get("prompt_eval_count") or 0 for r in rs)
            sec = sorted(r["seconds"] for r in rs)
            L.append(f"{n:>7} {len(rs):>5} {sum(r['truncated'] for r in rs):>5} {tok[len(tok) // 2]:>7} "
                     f"{sec[len(sec) // 2]:>5.0f}  {pct(t['right'], tot)} {pct(t['wrong'], tot)} {pct(t['unread'], tot)}   "
                     f"{pct(t['right rows'], rtot):>10} {pct(t['wrong rows'], rtot):>10}   (codes {tot})")
        L.append("")
    L += ["UNPRINTED codes (the paper prints no key): invented meanings", f"{'length':>7}  {'key':>14}  {'nokey':>14}"]
    for n in lengths:
        row = []
        for cond in ("key", "nokey"):
            t = tally([r for r in R if r["length"] == n and r["condition"] == cond], lambda e, a: e["status"] in NO_MEANING)
            tot = t["invented"] + t["right (not stated)"]
            row.append(f"{t['invented']:>3}/{tot:<3} {pct(t['invented'], tot)}")
        L.append(f"{n:>7}  {row[0]:>14}  {row[1]:>14}")
    L.append("")
    L += ["Per column, key condition, printed codes with their quote inside: right/total at each length "
          "(w = the stretch is the whole paper)"]
    cols = sorted({(r["paper"], r["column"]) for r in R})
    L.append(f"{'column':30s} " + " ".join(f"{n // 1000:>5}k" for n in lengths))
    for pc in cols:
        cells = []
        for n in lengths:
            rs = [r for r in R if (r["paper"], r["column"]) == pc and r["length"] == n and r["condition"] == "key"]
            t = tally(rs, lambda e, a: e["status"] in PRINTED and a["key_in"])
            tot = t["right"] + t["wrong"] + t["unread"]
            cells.append(f"{t['right']}/{tot}{'w' if rs and rs[0]['whole'] else ''}" if tot else "-")
        L.append(f"{pc[0] + ' ' + pc[1]:30s} " + " ".join(f"{x:>6}" for x in cells))
    nf = sum(1 for r in R if r["condition"] == "key" and r["length"] == lengths[0] for a in r["codes"].values() if not a["found"])
    L += ["", f"printed or unprinted codes whose gold quote was not found in the text (never 'inside'): {nf}"]
    out = OUT / f"CHUNK_LENGTH_REPORT_{f.stem.replace('chunk_length_', '')}.txt"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"-> {out}")


def cmd_compare(args):
    """Two runs on the same stretches (e.g. prompt a and prompt b): per length and condition, how each code's outcome
    moved, then every code whose outcome or meaning changed. -> CHUNK_LENGTH_COMPARE_<b>.txt"""
    fa, fb = Path(args[0]), Path(args[1])
    load = lambda f: {(r["paper"], r["column"], r["length"], r["condition"]): r
                      for r in map(json.loads, f.read_text(encoding="utf-8").splitlines()) if r}
    A, B = load(fa), load(fb)
    gold = {(c["paper"], c["column"]): c for c in db.gold()}
    both = sorted(set(A) & set(B), key=lambda x: (x[2], x[3], x[0], x[1]))
    L = [f"Compare {fa.name} (a) -> {fb.name} (b): {len(both)} calls in both", ""]
    moved, lines = collections.Counter(), collections.defaultdict(list)
    for key in both:
        ra, rb = A[key], B[key]
        if (ra["start"], ra["end"]) != (rb["start"], rb["end"]):
            L.append(f"  different stretch, skipped: {key}")
            continue
        g = gold[(key[0], key[1])]
        for code, aa in ra["codes"].items():
            e, ab = g["codes"].get(code), rb["codes"].get(code)
            if e is None or ab is None:
                continue
            if key[3] == "key" and e["status"] in PRINTED and not aa["key_in"]:
                continue                     # as the score's main table: printed codes whose quote is inside
            oa, ob = outcome(e, aa), outcome(e, ab)
            group = (key[2], key[3], "printed" if e["status"] in PRINTED else "unprinted")
            moved[group + (oa, ob)] += 1
            moved[group + (oa, ob, "rows")] += aa["rows"]
            if oa != ob or db.norm(aa["meaning"]) != db.norm(ab["meaning"]):
                lines[group].append(f"  {oa:>18} -> {ob:<18} {key[0]} {key[1]} {code!r} rows {aa['rows']} | gold "
                                    f"{(e.get('meaning') or '; '.join(e.get('gt') or []))[:40]!r} | a {aa['meaning'][:50]!r}"
                                    f" | b {ab['meaning'][:50]!r} q {ab['quote'][:60]!r}")
    for group in sorted({k[:3] for k in moved}):
        L.append(f"length {group[0]}, {group[1]}, {group[2]} codes: outcome a -> b (codes, rows)")
        for k in sorted(k for k in moved if k[:3] == group and len(k) == 5):
            L.append(f"  {k[3]:>18} -> {k[4]:<18} {moved[k]:>4} codes {moved[k + ('rows',)]:>6} rows"
                     f"{'' if k[3] == k[4] else '   *'}")
        L.append("  changed codes (outcome or meaning):")
        L += lines[group] or ["  (none)"]
        L.append("")
    out = OUT / f"CHUNK_LENGTH_COMPARE_{fb.stem.replace('chunk_length_', '')}.txt"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"-> {out}")


def cmd_plan(args):
    """No model: what each column's stretches would hold (quotes found, key spot, nokey available)."""
    G = columns(args)
    head = fr.head_runs()
    PP, TT = {}, {}
    nf = 0
    for col in G:
        p = col["paper"]
        if p not in PP:
            PP[p] = db.Paper(p, head)
            TT[p] = Text(PP[p].raw)
        T = TT[p]
        occ = occurrences(T, col)
        span = anchor(occ)
        miss = [code for code, hs in occ.items() if not hs and col["codes"][code]["status"] in PRINTED]
        nf += len(miss)
        u = random.Random(f"{SEED}:{p}:{col['column']}").uniform(0.1, 0.9)
        ins = []
        for L in LENGTHS:
            if span:
                s, e, _ = key_stretch(T, span, L, u)
                ins.append(sum(any(s <= a and b <= e for a, b in occ[code]) for code in occ))
        print(f"{p:20s} {col['column']:7s} chars {len(T.t):>9,} codes {len(occ):>2} printed-not-found {len(miss)} "
              f"span {span} key at {u:.2f} codes inside by length {ins}")
    print(f"columns {len(G)}, printed codes with no quote found: {nf}")


if __name__ == "__main__":
    cmd, rest = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    {"run": cmd_run, "score": cmd_score, "compare": cmd_compare, "plan": cmd_plan}.get(cmd, lambda a: sys.exit(__doc__))(rest)
