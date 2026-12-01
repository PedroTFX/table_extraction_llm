"""
identity_decision.py — step 3B of the decoding redesign (2026-12-01): a separate legend -> column decision. Nothing is
wired into the pipeline; held_b is untouched.

Frozen inputs: the structured bundles of step 3A (source_structure, rules frozen; column_reader3 reader-struct), the
3A readers' answers, gold 2026-12-01 (identity records; Uemori2022 t3c6 'conflicting').

The decision. For every column of the benchmark and every passage of its structured bundle (as shown, with its
structural context), one call asks a model whether the passage defines the codes of THIS column. It sees the column
(header path, with an inherited header's provenance; caption; values; example rows) and the passage. It never sees a
reader's answer. Answer: decision 'this column' / 'another variable' / 'not established', and the printed words that
show which variable the passage's definitions belong to.

Gold class of each (column, passage) pair, fixed before the run:
  this column      the passage, as shown, prints a gold quote of a code of this column (defined, abbreviation,
                   conflicting, or the statement a convention column rests on)
  sibling          it prints a gold quote of another column of the paper, or (labelled by eye before the run,
                   identity_labels_<date>.json) a real legend for another variable that uses this column's codes
  other            anything else (results text, data rows, headings, unrelated legends)
Compositional columns (Noriega2023 t7c11, Normandin2017 t8c4) are reported apart.

Scoring (fixed before the run):
  - the confusion matrix, gold class x decision, per model; overall, by the gold's identity kind (same-unit columns
    are the controls), and on the named sibling papers (Tonelli, Vidal, Wallon, Fiedler, Guariento);
  - evidence: printed (in the passage as shown, the header or the caption) and naming the variable (an informative
    word shared with the gold's identity words);
  - the gate: a 3A reader's decoded meaning stands only if the passage it cites is judged 'this column' (by the same
    model; also the cross gate). Reported on accepted outputs and raw readings: wrong-variable decodes removed, right
    decodes removed (by identity kind), and C1-C4 after the gate.
  Decision criterion (the review's): does the gate materially reduce wrong-variable decodes without removing right
  decodes on same-unit columns?

    python identity_decision.py pairs              -> identity_pairs_<date>.json, IDENTITY_PAIRS_<date>.txt (no model)
    python identity_decision.py run <model>        -> identity_run_<model>_<stamp>.json
    python identity_decision.py score <run> [...]  -> IDENTITY_REPORT_<date>.txt, identity_scored_<date>.json
"""
from __future__ import annotations

import collections
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import _paths
import column_reader as cr
import decode_bench as db
import decoder as v1
import full_run_v24 as fr
import legend_coverage as lc
import source_structure as ss

OUT = db.OUT
CHANNEL, BUDGET = "header-ranked+abbrev", (8, 6000)
DEF = ("defined", "abbreviation", "conflicting")
COMPOSITIONAL = {("Noriega2023", "t7c11"), ("Normandin2017", "t8c4")}
SIBLING_PAPERS = ("Tonelli2021", "Vidal2023", "Wallon2024", "Fiedler2021", "Guariento2020")
EXAMPLES = ["Diet: H, herbivore"]

PROMPT = """Below is one column of a table from a scientific paper, and one passage from the same paper, shown with the context the paper prints around it (a heading, the list or block it belongs to, the sentence it continues).

Column: {header}
{caption}Values in the column (with how many rows hold each): {values}
Example rows: {examples}

Passage ({where}): {passage}

Does this passage define what the codes of THIS column mean?
- decision: "this column" if the passage gives meanings for the codes of the variable this column records; "another variable" if the passage gives meanings for codes, but of a different variable (another column or another table that uses the same codes: a passage "Diet: H, herbivore" does not define a column "Habitat" that also holds H); "not established" if the passage gives no meanings for codes, or nothing printed shows which variable its meanings belong to
- evidence: the printed words, copied exactly from the passage, its context, the column header or the caption, that show which variable the passage's meanings belong to ("" if none)

Reply with JSON only."""
SCHEMA = {"type": "object", "required": ["decision", "evidence"],
          "properties": {"decision": {"type": "string", "enum": ["this column", "another variable", "not established"]},
                         "evidence": {"type": "string"}}}


# --- pairs (no model) ------------------------------------------------------------------------------------------------

def quotes_of(e):
    return list(e.get("quotes") or []) + list(e.get("quotes_text") or [])


def bundles():
    """The structured bundle of every gold column, rebuilt as step 3A built it (deterministic)."""
    head = fr.head_runs()
    G = [c for c in db.gold() if (c["paper"], c["column"]) not in cr.SKIP]
    out = []
    for p in sorted({c["paper"] for c in G}):
        P = db.Paper(p, head)
        S = ss.Structure(P, head.get(p, []))
        cols = [c for c in G if c["paper"] == p]
        for col in cols:
            k, c = db.tk(col["column"])
            codes = db.column_codes(P, k, c, col)
            header = S.header(k, c)
            src = S.header_from.get(k)
            shown = f"{header} (the head of table {src}, which this table continues)" if src is not None else header
            cap = cr.caption_of(P, k) or (cr.caption_of(P, src) if src is not None else "")
            take, used = db.bundle(ss.candidates_structured(P, S, k, c, codes, header, CHANNEL), codes, *BUDGET)
            out.append((P, S, col, cols, k, c, shown, cap, take))
        print(f"  {p:22s} done", flush=True)
    return out


def gold_class(col, cols, x, labels):
    own = [q for e in col["codes"].values() if e["status"] in DEF or e["status"] == "convention" for q in quotes_of(e)]
    if own and db.covered([x], own):
        return "this column"
    lab = labels.get(f"{col['paper']}|{col['column']}|{x['u']['uid']}")
    if lab:
        return lab
    for other in cols:
        if other is col:
            continue
        oq = [q for e in other["codes"].values() if e["status"] in DEF for q in quotes_of(e)]
        if oq and db.covered([x], oq):
            return "sibling"
    return "other"


def cmd_pairs():
    lf = OUT / "identity_labels_2026-12-01.json"
    labels = json.loads(lf.read_text(encoding="utf-8")) if lf.exists() else {}
    recs, L = [], []
    for P, S, col, cols, k, c, shown, cap, take in bundles():
        idn = col.get("identity") or {}
        for i, x in enumerate(take, 1):
            cls = gold_class(col, cols, x, labels)
            codes_next = [code for code in col["codes"] if db.next_to_word(code, x["text"])]
            recs.append({"paper": col["paper"], "column": col["column"], "uid": x["u"]["uid"], "position": i,
                         "gold": cls, "identity_kind": idn.get("kind"), "compositional": (col["paper"], col["column"]) in COMPOSITIONAL,
                         "statuses": sorted({e["status"] for e in col["codes"].values()}), "codes_next_to_word": codes_next})
            if cls in ("other", "sibling") and codes_next:
                L.append(f"  [{cls}] {col['paper']}|{col['column']}|{x['u']['uid']}  header {shown[:50]!r} codes {codes_next[:5]}: "
                         f"{x['text'][:260]!r}")
    c = collections.Counter(r["gold"] for r in recs)
    L.insert(0, f"{len(recs)} pairs: " + ", ".join(f"{k} {v}" for k, v in c.most_common()) +
             "; negatives printing a code of the column next to a word, for labelling by eye:")
    (OUT / "identity_pairs_2026-12-01.json").write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
    (OUT / "IDENTITY_PAIRS_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(L[0], f"({len(L) - 1} listed)")


# --- run -------------------------------------------------------------------------------------------------------------

def chat(prompt, model, timeout=600):
    body = {"model": model, "stream": False, "format": SCHEMA, "think": False,
            "messages": [{"role": "user", "content": prompt}], "options": {"temperature": 0, "num_ctx": 16384}}
    for attempt in range(3):
        try:
            req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                res = json.loads(r.read())
            usage = {k: res.get(k) for k in ("prompt_eval_count", "eval_count")}
            try:
                return json.loads(res.get("message", {}).get("content", "")), usage
            except json.JSONDecodeError:
                return None, usage
        except urllib.error.HTTPError as ex:
            msg = ex.read().decode(errors="replace")
            if "think" in msg and "think" in body:
                body.pop("think")
                continue
            if attempt == 2:
                raise RuntimeError(msg)
            time.sleep(10)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(10)


def cmd_run(model):
    hits = []
    for f in sorted(_paths.PAPERS.glob("*/*_full.md")):
        t = f.read_text(encoding="utf-8", errors="replace")
        hits += [(f.parent.name, e) for e in EXAMPLES if e in t]
    if hits:
        sys.exit(f"prompt examples printed in papers: {hits[:5]}")
    pairs = {(r["paper"], r["column"], r["uid"]): r for r in
             json.loads((OUT / "identity_pairs_2026-12-01.json").read_text(encoding="utf-8"))}
    stamp, res, n = time.strftime("%Y-%m-%d_%H%M"), [], 0
    for P, S, col, cols, k, c, shown, cap, take in bundles():
        cnt = collections.Counter(P.body(k, c))
        values = ", ".join(f"{v[:30]} ({m})" for v, m in cnt.most_common(20))
        for i, x in enumerate(take, 1):
            key = (col["paper"], col["column"], x["u"]["uid"])
            assert key in pairs, key                     # the bundles are the frozen ones the pairs were built on
            prompt = PROMPT.format(header=shown or "(no header printed)", caption=f"Table caption: {cap}\n" if cap else "",
                                   values=values, examples=cr.examples(P, k, c), where=cr.where(x["u"]), passage=x["text"])
            t0 = time.time()
            ans, usage = chat(prompt, model)
            ans = ans if isinstance(ans, dict) else {}
            res.append({"paper": key[0], "column": key[1], "uid": key[2], "position": i,
                        "decision": ans.get("decision") or "not established", "evidence": db.flat(ans.get("evidence")),
                        "passage_text": x["text"], "header": shown, "caption": cap, "usage": usage,
                        "seconds": round(time.time() - t0, 1)})
            n += 1
        print(f"  {col['paper']:20s} {col['column']:7s} " + " ".join(r["decision"][:4] for r in res if r["column"] == col["column"]
                                                               and r["paper"] == col["paper"]), flush=True)
    v1.unload(model)
    f = OUT / f"identity_run_{model.split(':')[0]}_{stamp}.json"
    f.write_text(json.dumps({"model": model, "stamp": stamp, "prompt": PROMPT, "runs": res}, indent=1, ensure_ascii=False),
                 encoding="utf-8")
    print(f"-> {f} ({n} calls)")


# --- design A (2026-12-01, after the review of 3B): one legend within a passage ---------------------------------------
#
# The same 536 pairs, gold, frozen bundles. A passage is cut into legend spans by geometry only (code; nothing
# judged): a label that opens a key ('Voltinism: U: …', 'overwintering stage: E = …', '2. Colony population: 1, …'),
# each structural-context block ('[same block: …]'), and, outside labelled spans, sentences and ';' items (never cut
# after an enumeration number or inside round brackets). The spans that print one of the column's codes next to a word, as 'CODE (meaning)' or
# as 'meaning (… CODE)' are asked about, one call each, with the whole passage shown
# and the span marked; a passage with no such span is asked about whole, as in 3B. The pair's decision is 'this
# column' if any span is, else 'another variable' if any span is, else 'not established'.

MARKER = re.compile(r"\[(?:heading|introduced by|continues|row of|same list|same block|continued by): ")
LABEL = re.compile(r"(?:\d{1,2}\.\s+)?[A-Za-z][\w/&'()-]{2,}(?:[ _-][\w/&'()-]+){0,5}\s?:\s")
KEYSTART = re.compile(r"\(?[A-Za-z0-9.]{1,6}\)?\s*(?:,|=|:|–|—|-)\s")
PRE = re.compile(r"(?:^|[.;]\s+|\]\s*|\[[a-z ]{3,20}:\s*|\s[–—]\s)$")
SENT = re.compile(r"(?<=;)\s+|(?<=[A-Za-z)\]]\.)\s+(?=[A-Z0-9(\[])")   # never after an enumeration number ('5. ')


def segments(text):
    """Legend spans of a passage as shown: [(start, end)]."""
    marks = {m.start() for m in MARKER.finditer(text)}
    labels = {m.start() for m in LABEL.finditer(text)
              if PRE.search(text[:m.start()]) and KEYSTART.match(text, m.end()) and m.start() not in marks}
    starts = sorted({0} | marks | labels)
    out = []
    for a, b in zip(starts, starts[1:] + [len(text)]):
        if a in labels:
            out.append((a, b))
            continue
        depth, inside = 0, set()                         # never cut inside round brackets ('(…; rank 1)')
        for j in range(a, b):
            depth = depth + (text[j] == "(") - (text[j] == ")") if depth or text[j] == "(" else 0
            depth = max(depth, 0)
            if depth:
                inside.add(j)
        cuts = [a] + [a + m.end() for m in SENT.finditer(text[a:b]) if a + m.start() not in inside] + [b]
        out += [(x, y) for x, y in zip(cuts, cuts[1:]) if text[x:y].strip()]
    return out


HEADING_NUM = re.compile(r"(\[heading:\s*|^\s*#+\s*)(\(?\d{1,2}(?:\.\d{1,2})*[.)]?)(?=\s)")


def mask_headings(t):
    """A recognised heading's own enumeration marker ('[heading: 5) Nesting patterns]', '## 2.3 | Methods') blanked, so
    that it never counts as a code; numbered entries of a list are untouched."""
    return HEADING_NUM.sub(lambda m: m.group(1) + " " * len(m.group(2)), t)


def legend_spans(text, codes, mask=False, rank=False):
    """The spans that print one of the codes next to a word or as 'CODE (meaning)' (else the whole passage).
    mask (2026-12-01, the review of design A): a heading's enumeration marker is not a code.
    rank (2026-12-01): also 'meaning (... CODE)'. The first design-A run had this rule with a stray control character
    in place of the regex word boundary, so it never matched; that run is equivalent to mask=False, rank=False."""
    def pairs_code(code, t):
        for f in v1.forms(code):
            if re.search(rf"(?<![\w.]){re.escape(f)}\s*\(\s*[A-Za-z]", t):                     # 'CODE (meaning)'
                return True
            if rank and re.search(rf"[A-Za-z][^()]{{0,80}}\([^()]*\b{re.escape(f)}\s*\)", t):  # 'meaning (... CODE)'
                return True
        return db.next_to_word(code, t)
    spans = [(a, b) for a, b in segments(text)
             if any(pairs_code(code, mask_headings(text[a:b]) if mask else text[a:b]) for code in codes)]
    return spans or [(0, len(text))]


PROMPT_A = """Below is one column of a table from a scientific paper, and one passage from the same paper, shown with the context the paper prints around it (a heading, the list or block it belongs to, the sentence it continues). A passage can define several variables; the question is about ONE legend in it, marked below.

Column: {header}
{caption}Values in the column (with how many rows hold each): {values}
Example rows: {examples}

Passage ({where}): {passage}

The legend in question (part of the passage above): «{legend}»

Does THIS legend give the meanings of the codes of THIS column?
- decision: "this column" if this legend's meanings are for the variable this column records; "another variable" if this legend's meanings are for a different variable (another column or another table that uses the same codes: a legend "Diet: H, herbivore" does not define a column "Habitat" that also holds H); "not established" if this legend gives no meanings for codes, or nothing printed shows which variable it belongs to. Other definitions elsewhere in the passage are evidence neither for nor against this legend.
- evidence: the printed words, copied exactly from the passage, its context, the column header or the caption, that show which variable THIS legend's meanings belong to ("" if none)

Reply with JSON only."""


def cmd_segments():
    """No model: the spans of every pair, for checking by eye before the run."""
    L, n_calls = [], 0
    for P, S, col, cols, k, c, shown, cap, take in bundles():
        for x in take:
            sp = legend_spans(x["text"], list(col["codes"]))
            n_calls += len(sp)
            if len(sp) > 1 or len(segments(x["text"])) > 1:
                L.append(f"== {col['paper']} {col['column']} {x['u']['uid']} header {shown[:40]!r}: {len(sp)} span(s) asked")
                L += [f"     «{x['text'][a:b][:170]}»" for a, b in sp]
    L.insert(0, f"design A: {n_calls} calls for 536 pairs; passages with more than one segment:")
    (OUT / "IDENTITY_SEGMENTS_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(L[0])


def cmd_run_a(model):
    hits = []
    for f in sorted(_paths.PAPERS.glob("*/*_full.md")):
        t = f.read_text(encoding="utf-8", errors="replace")
        hits += [(f.parent.name, e) for e in EXAMPLES if e in t]
    if hits:
        sys.exit(f"prompt examples printed in papers: {hits[:5]}")
    pairs = {(r["paper"], r["column"], r["uid"]): r for r in
             json.loads((OUT / "identity_pairs_2026-12-01.json").read_text(encoding="utf-8"))}
    stamp, res, n = time.strftime("%Y-%m-%d_%H%M"), [], 0
    for P, S, col, cols, k, c, shown, cap, take in bundles():
        cnt = collections.Counter(P.body(k, c))
        values = ", ".join(f"{v[:30]} ({m})" for v, m in cnt.most_common(20))
        for i, x in enumerate(take, 1):
            key = (col["paper"], col["column"], x["u"]["uid"])
            assert key in pairs, key
            segs = []
            for a, b in legend_spans(x["text"], list(col["codes"])):
                prompt = PROMPT_A.format(header=shown or "(no header printed)", caption=f"Table caption: {cap}\n" if cap else "",
                                         values=values, examples=cr.examples(P, k, c), where=cr.where(x["u"]),
                                         passage=x["text"], legend=x["text"][a:b].strip())
                ans, usage = chat(prompt, model)
                ans = ans if isinstance(ans, dict) else {}
                segs.append({"span": [a, b], "text": x["text"][a:b], "decision": ans.get("decision") or "not established",
                             "evidence": db.flat(ans.get("evidence")), "usage": usage})
                n += 1
            ds = [s["decision"] for s in segs]
            dec = "this column" if "this column" in ds else "another variable" if "another variable" in ds else "not established"
            pick = next(s for s in segs if s["decision"] == dec)
            res.append({"paper": key[0], "column": key[1], "uid": key[2], "position": i, "decision": dec,
                        "evidence": pick["evidence"], "passage_text": x["text"], "header": shown, "caption": cap,
                        "segments": segs})
        print(f"  {col['paper']:20s} {col['column']:7s} " + " ".join(r["decision"][:4] for r in res if r["column"] == col["column"]
                                                               and r["paper"] == col["paper"]), flush=True)
    v1.unload(model)
    f = OUT / f"identity_runA_{model.split(':')[0]}_{stamp}.json"
    f.write_text(json.dumps({"model": model, "stamp": stamp, "prompt": PROMPT_A, "design": "A", "runs": res}, indent=1,
                            ensure_ascii=False), encoding="utf-8")
    print(f"-> {f} ({n} calls)")


VERSIONS = {"heading": dict(mask=True, rank=False), "heading+rank": dict(mask=True, rank=True)}


def cmd_segments2():
    """No model: the spans each correction drops or adds, against the first design-A run's spans."""
    L, tot = [], collections.Counter()
    for P, S, col, cols, k, c, shown, cap, take in bundles():
        for x in take:
            base = set(legend_spans(x["text"], list(col["codes"])))
            for name, kw in VERSIONS.items():
                new_ = set(legend_spans(x["text"], list(col["codes"]), **kw))
                if new_ != base:
                    tot[name] += 1
                    L.append(f"== [{name}] {col['paper']} {col['column']} {x['u']['uid']}")
                    L += [f"     - «{x['text'][a:b][:150]}»" for a, b in sorted(base - new_)]
                    L += [f"     + «{x['text'][a:b][:150]}»" for a, b in sorted(new_ - base)]
    L.insert(0, "pairs whose spans change: " + ", ".join(f"{k} {v}" for k, v in tot.items()))
    (OUT / "IDENTITY_SEGMENTS2_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(L[0])


def cmd_run_a2(model, reuse_file):
    """Corrected design A (2026-12-01): the same prompt, pairs, gold and bundles; spans of two versions (VERSIONS). A
    span whose text equals a span of the earlier run (reuse_file) keeps that decision (its prompt is identical); only
    new spans are asked. The pair's decision is recorded per version ('decision' is 'heading+rank')."""
    old = json.loads(Path(reuse_file).read_text(encoding="utf-8"))
    prev = {(r["paper"], r["column"], r["uid"], sg["text"]): sg for r in old["runs"] for sg in r["segments"]}
    stamp, res, asked, reused = time.strftime("%Y-%m-%d_%H%M"), [], 0, 0
    for P, S, col, cols, k, c, shown, cap, take in bundles():
        cnt = collections.Counter(P.body(k, c))
        values = ", ".join(f"{v[:30]} ({m})" for v, m in cnt.most_common(20))
        for i, x in enumerate(take, 1):
            key = (col["paper"], col["column"], x["u"]["uid"])
            per = {name: legend_spans(x["text"], list(col["codes"]), **kw) for name, kw in VERSIONS.items()}
            pool = {}
            for a, b in sorted({sp for sps in per.values() for sp in sps}):
                t = x["text"][a:b]
                p = prev.get(key + (t,))
                if p:
                    pool[(a, b)] = dict(p, span=[a, b], reused=True)
                    reused += 1
                    continue
                prompt = PROMPT_A.format(header=shown or "(no header printed)", caption=f"Table caption: {cap}\n" if cap else "",
                                         values=values, examples=cr.examples(P, k, c), where=cr.where(x["u"]),
                                         passage=x["text"], legend=t.strip())
                ans, usage = chat(prompt, model)
                ans = ans if isinstance(ans, dict) else {}
                pool[(a, b)] = {"span": [a, b], "text": t, "decision": ans.get("decision") or "not established",
                                "evidence": db.flat(ans.get("evidence")), "usage": usage, "reused": False}
                asked += 1
            rec = {"paper": key[0], "column": key[1], "uid": key[2], "position": i, "passage_text": x["text"],
                   "header": shown, "caption": cap}
            for name, sps in per.items():
                segs = [pool[sp] for sp in sps]
                ds = [sg["decision"] for sg in segs]
                dec = "this column" if "this column" in ds else "another variable" if "another variable" in ds else "not established"
                pick = next(sg for sg in segs if sg["decision"] == dec)
                rec[f"decision_{name}"], rec[f"evidence_{name}"], rec[f"segments_{name}"] = dec, pick["evidence"], segs
            rec["decision"], rec["evidence"], rec["segments"] = rec["decision_heading+rank"], rec["evidence_heading+rank"], rec["segments_heading+rank"]
            res.append(rec)
        print(f"  {col['paper']:20s} {col['column']:7s} asked {asked} reused {reused}", flush=True)
    v1.unload(model)
    f = OUT / f"identity_runA2_{model.split(':')[0]}_{stamp}.json"
    f.write_text(json.dumps({"model": model, "stamp": stamp, "prompt": PROMPT_A, "design": "A corrected", "reuse": Path(reuse_file).name,
                             "versions": VERSIONS, "runs": res}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"-> {f} (asked {asked}, reused {reused})")


# --- design B (2026-12-01, after the review of corrected A): the legend's own label, then the decision ----------------
#
# A replacement for A, not a cascade: the same spans as corrected A ('heading+rank'), pairs, gold, bundles; gemma only.
# The model first copies the label printed WITH this legend (the words or mark that say what this key describes: its
# opening label, the heading or introduction it sits under, its block label, its table or caption, or a mark it shares
# with a header), where that label is printed, and the printed scope that limits it (a taxon, a table, a part of the
# study); then decides. The target column's header is what is being identified and never counts as the legend's label;
# a mention that maps no codes is not a label; other definitions in the passage count for nothing; a header that
# names nothing (a data value, a family name) cannot establish identity. Made-up examples, checked against all papers.

EXAMPLES_B = ["Diet: H, herbivore", "Body size of birds", "F, forest; G, grassland"]
PROMPT_B = """Below is one column of a table from a scientific paper, and one passage from the same paper, shown with the context the paper prints around it (a heading, the list or block it belongs to, the sentence it continues). A passage can define several variables; the question is about ONE legend in it, marked below.

Column: {header}
{caption}Values in the column (with how many rows hold each): {values}
Example rows: {examples}

Passage ({where}): {passage}

The legend in question (part of the passage above): «{legend}»

Work in two steps.
1. Copy the label of THIS legend: the words printed with this key that say what it describes (the label that opens it, the heading or introduction it sits under, the label of its block or row, its table or caption), or a mark it shares with a column header (such as * or †). Copy it from the passage or its context, never from the column header above. If nothing printed with this legend says what it describes, the label is "". A sentence that only mentions a variable, without giving its codes, is not a label.
   Also copy the scope printed with the label, if any: words that limit what it applies to (a group of organisms, a table, a part of the study). A key under the heading "Body size of birds" does not describe the body size of a column in a table of bats.
2. Decide, from that label and scope only:
   - "this column" if they identify the variable this column records (in the same or other words, or by a mark the column header also carries: a note "* F, forest; G, grassland" defines a column headed "Habitat*")
   - "another variable" if they identify a different variable (a key "Diet: H, herbivore" does not define a column "Habitat" that also holds H)
   - "not established" if the label is "", or nothing printed ties it to this column (for example, the column header shown is only a data value or a group name)
Other definitions elsewhere in the passage are evidence neither for nor against this legend.

Reply with JSON only."""
SCHEMA_B = {"type": "object", "required": ["label", "label_source", "scope", "decision"],
            "properties": {"label": {"type": "string"},
                           "label_source": {"type": "string", "enum": ["opens the legend", "heading or introduction",
                                                                        "block or row label", "table or caption",
                                                                        "mark shared with the column header", "none"]},
                           "scope": {"type": "string"},
                           "decision": {"type": "string", "enum": ["this column", "another variable", "not established"]}}}


def cmd_run_b(model):
    hits = []
    for f in sorted(_paths.PAPERS.glob("*/*_full.md")):
        t = f.read_text(encoding="utf-8", errors="replace")
        hits += [(f.parent.name, e) for e in EXAMPLES_B if e in t]
    if hits:
        sys.exit(f"prompt examples printed in papers: {hits[:5]}")
    global SCHEMA
    pairs = {(r["paper"], r["column"], r["uid"]): r for r in
             json.loads((OUT / "identity_pairs_2026-12-01.json").read_text(encoding="utf-8"))}
    stamp, res, n = time.strftime("%Y-%m-%d_%H%M"), [], 0
    saved, SCHEMA = SCHEMA, SCHEMA_B                     # chat() sends SCHEMA
    try:
        for P, S, col, cols, k, c, shown, cap, take in bundles():
            cnt = collections.Counter(P.body(k, c))
            values = ", ".join(f"{v[:30]} ({m})" for v, m in cnt.most_common(20))
            for i, x in enumerate(take, 1):
                key = (col["paper"], col["column"], x["u"]["uid"])
                assert key in pairs, key
                segs = []
                for a, b in legend_spans(x["text"], list(col["codes"]), **VERSIONS["heading+rank"]):
                    prompt = PROMPT_B.format(header=shown or "(no header printed)", caption=f"Table caption: {cap}\n" if cap else "",
                                             values=values, examples=cr.examples(P, k, c), where=cr.where(x["u"]),
                                             passage=x["text"], legend=x["text"][a:b].strip())
                    ans, usage = chat(prompt, model)
                    ans = ans if isinstance(ans, dict) else {}
                    lab = db.flat(ans.get("label"))
                    segs.append({"span": [a, b], "text": x["text"][a:b], "decision": ans.get("decision") or "not established",
                                 "label": lab, "label_source": ans.get("label_source") or "none", "scope": db.flat(ans.get("scope")),
                                 "label_printed": bool(lab) and db.key(lab) in db.key(x["text"]),
                                 "evidence": " ".join(z for z in (lab, db.flat(ans.get("scope"))) if z), "usage": usage})
                    n += 1
                ds = [sg["decision"] for sg in segs]
                dec = "this column" if "this column" in ds else "another variable" if "another variable" in ds else "not established"
                pick = next(sg for sg in segs if sg["decision"] == dec)
                res.append({"paper": key[0], "column": key[1], "uid": key[2], "position": i, "decision": dec,
                            "evidence": pick["evidence"], "passage_text": x["text"], "header": shown, "caption": cap,
                            "segments": segs})
            print(f"  {col['paper']:20s} {col['column']:7s} " + " ".join(r["decision"][:4] for r in res if r["column"] == col["column"]
                                                                   and r["paper"] == col["paper"]), flush=True)
    finally:
        SCHEMA = saved
    v1.unload(model)
    f = OUT / f"identity_runB_{model.split(':')[0]}_{stamp}.json"
    f.write_text(json.dumps({"model": model, "stamp": stamp, "prompt": PROMPT_B, "design": "B", "spans": "heading+rank",
                             "runs": res}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"-> {f} ({n} calls)")


# --- design B in two calls (2026-12-01, the review of B) -------------------------------------------------------------
# Call 1 copies the marked legend's own label, its source and scope from the passage, without seeing the column. Call 2
# decides from that label, its role and scope and the column (header with its provenance, caption, values), without
# seeing the passage, the legend's entries or a reader's answer. Code only classes the copied label (geometry): an
# empty label, one not printed in the passage as shown, or one of the legend's own entries (a code of the column with
# its meaning, copied because no label was found) goes to call 2 as 'no label printed', never as a label.

EXAMPLES_B2 = ["Diet: H, herbivore", "Body size of birds", "F, forest; G, grassland", "K, kelp forest"]
PROMPT_B2_COPY = """Below is one passage from a scientific paper, shown with the context the paper prints around it (a heading, the list or block it belongs to, the sentence it continues). A passage can hold several legends (keys that give the meanings of codes); the question is about ONE legend in it, marked below.

Passage ({where}): {passage}

The legend in question (part of the passage above): «{legend}»

Copy the label of THIS legend: the words printed with this key that say what it describes (the label that opens it, the heading or introduction it sits under, the label of its block or row, its table or caption), or a mark it carries that refers elsewhere (such as * or †). Copy it exactly from the passage or its context. One of the legend's own entries (a code with its meaning, such as "K, kelp forest") is not its label, and neither is a sentence that only mentions a variable without giving its codes. If nothing printed with this legend says what it describes, the label is "".
Also copy the scope printed with the label, if any: words that limit what it applies to (a group of organisms, a table, a part of the study), as "of birds" in "Body size of birds". The scope is "" if none is printed.

Reply with JSON only."""
SCHEMA_B2_COPY = {"type": "object", "required": ["label", "label_source", "scope"],
                  "properties": {"label": {"type": "string"},
                                 "label_source": {"type": "string", "enum": ["opens the legend", "heading or introduction",
                                                                              "block or row label", "table or caption",
                                                                              "a mark", "none"]},
                                 "scope": {"type": "string"}}}
PROMPT_B2_DECIDE = """A scientific paper prints a legend: a key that gives the meanings of codes. Below are the label printed with that legend, where it is printed, and the scope printed with it, and then one column of a table from the same paper. Decide whether the legend is for this column.

Legend label: {label}
Where the label is printed: {role}
Scope printed with the label: {scope}

Column: {header}
{caption}Values in the column (with how many rows hold each): {values}

- "this column" if the label, within its scope, names the variable this column records (in the same or other words), or is a mark the column header also carries: a note "* F, forest; G, grassland" defines a column headed "Habitat*"
- "another variable" if the label names a different variable (a key "Diet: H, herbivore" does not define a column "Habitat" that also holds H), or its scope excludes this column (a key under "Body size of birds" does not define the body size in a table of bats)
- "not established" if no label is printed with the legend, or nothing in the label and scope ties it to this column (for example, the column header shown is only a data value or a group name)

Reply with JSON only."""
SCHEMA_B2_DECIDE = {"type": "object", "required": ["decision"],
                    "properties": {"decision": {"type": "string", "enum": ["this column", "another variable", "not established"]}}}
ROLE_TEXT = {"opens the legend": "it opens the legend", "heading or introduction": "the heading or introduction the legend sits under",
             "block or row label": "the label of the block or row the legend belongs to", "table or caption": "the table title or caption",
             "a mark": "a mark the legend carries", "none": "not stated"}
NOT_A_LABEL = ("no label", "not printed", "entry")


def opens_key(t, text):
    """The label part of a copied label that opens a key ('Diet: 1, …', or a label printed in the passage right before
    its key), else None."""
    m = re.match(r"(.{3,90}?)\s?[:–—]\s", t)
    if m and KEYSTART.match(t, m.end()):                 # the copy runs on into its key
        return m.group(1).strip()
    core = t.rstrip(" :;,.–—")
    for mm in re.finditer(r"\s+".join(map(re.escape, core.split())), text):
        n = re.match(r"\s?[:–—]\s", text[mm.end():])
        if n and KEYSTART.match(text, mm.end() + n.end()):
            return core
    return None


def label_role(lab, src, text, codes):
    """(role, label shown to the decision call) for a copied label. Roles: 'no label'; 'not printed' (not in the
    passage as shown); 'heading or introduction' when it is printed inside a recognised heading; 'opens the legend'
    when it is printed right before its key ('6. Diet: 1, …'; a copy that runs on into its key is cut before it);
    'entry' when it is one of the legend's own entries: a bare code, a code with a separator and its meaning
    ('P = pasture', '5. Paracoprid 1: …', '(1) Small'), or a whole 'meaning (CODE)' item; else the source call 1 gave.
    A number followed by a short name and a colon is ambiguous by geometry ('(1) Trophic level: The …' is a variable,
    '5. Paracoprid 1: large …' a category); unless a key follows it, it counts as an entry."""
    t = lab.strip()
    if not t:
        return "no label", ""
    if db.key(t) not in db.key(text):
        return "not printed", ""
    if any(db.key(t) in db.key(h) for h in re.findall(r"\[heading:\s*([^\]]*)\]", text)):
        return "heading or introduction", t
    core = opens_key(t, text)
    if core:
        return "opens the legend", core
    for code in codes:
        for f in v1.forms(code):
            if not f:
                continue
            e = re.escape(f)
            if (re.fullmatch(rf"\(?{e}\)?[\s.,;:]*", t) or re.match(rf"(?:\({e}\)|{e}\s*[,=:–—-]|{e}[.)])\s*\(?[A-Za-z]", t)
                    or re.fullmatch(rf"[^()]{{1,80}}\(\s*{e}\s*\)[\s.,;:]*", t)):
                return "entry", ""
    return src, t


def shown_scope(scope, text):
    s = scope.strip()
    return s if s and s.lower() not in ("none", "no scope", "n/a", "same block") and db.key(s) in db.key(text) else ""


def cmd_roles_b2(run_b_file):
    """No model: the role rule applied to one-call B's copied labels, for checking by eye before the two-call run."""
    hits = [(f.parent.name, e) for f in sorted(_paths.PAPERS.glob("*/*_full.md"))
            for e in EXAMPLES_B2 if e in f.read_text(encoding="utf-8", errors="replace")]
    G = {(c["paper"], c["column"]): list(c["codes"]) for c in db.gold()}
    cnt, L = collections.Counter(), []
    for r in json.loads((OUT / run_b_file).read_text(encoding="utf-8"))["runs"]:
        for s in r["segments"]:
            role, shown = label_role(s["label"], s["label_source"], r["passage_text"], G[(r["paper"], r["column"])])
            cnt[role] += 1
            if role in ("entry", "not printed") or (role != s["label_source"] and role not in ("no label",)):
                L.append(f"  [{role:11s}] {r['paper']} {r['column']} {r['uid']} B:{s['decision'][:4]} label {s['label'][:70]!r} "
                         f"({s['label_source']}) shown {shown[:50]!r} scope shown {shown_scope(s['scope'], r['passage_text'])[:40]!r}")
    L = [f"prompt examples printed in papers: {hits}", "roles of one-call B's labels: " +
         ", ".join(f"{k} {v}" for k, v in cnt.most_common()), "labels classed as not a label, or whose role code changed:"] + sorted(L)
    (OUT / "IDENTITY_ROLES_B2_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:3]), f"({len(L) - 3} listed)")


def cmd_run_b2(model):
    hits = [(f.parent.name, e) for f in sorted(_paths.PAPERS.glob("*/*_full.md"))
            for e in EXAMPLES_B2 if e in f.read_text(encoding="utf-8", errors="replace")]
    if hits:
        sys.exit(f"prompt examples printed in papers: {hits[:5]}")
    global SCHEMA
    pairs = {(r["paper"], r["column"], r["uid"]): r for r in
             json.loads((OUT / "identity_pairs_2026-12-01.json").read_text(encoding="utf-8"))}
    stamp, res, n1, n2, copies, decided = time.strftime("%Y-%m-%d_%H%M"), [], 0, 0, {}, {}
    saved = SCHEMA                                       # chat() sends SCHEMA
    try:
        for P, S, col, cols, k, c, shown, cap, take in bundles():
            cnt = collections.Counter(P.body(k, c))
            values = ", ".join(f"{v[:30]} ({m})" for v, m in cnt.most_common(20))
            codes = list(col["codes"])
            for i, x in enumerate(take, 1):
                key = (col["paper"], col["column"], x["u"]["uid"])
                assert key in pairs, key
                segs = []
                for a, b in legend_spans(x["text"], codes, **VERSIONS["heading+rank"]):
                    ck = (col["paper"], x["text"], a, b)     # call 1 never sees the column, so one copy per span
                    reused1 = ck in copies
                    if not reused1:
                        SCHEMA = SCHEMA_B2_COPY
                        ans, u1 = chat(PROMPT_B2_COPY.format(where=cr.where(x["u"]), passage=x["text"],
                                                             legend=x["text"][a:b].strip()), model)
                        ans = ans if isinstance(ans, dict) else {}
                        copies[ck] = (db.flat(ans.get("label")), ans.get("label_source") or "none", db.flat(ans.get("scope")), u1)
                        n1 += 1
                    lab, src, scope, u1 = copies[ck]
                    role, lab_shown = label_role(lab, src, x["text"], codes)
                    scope_shown = shown_scope(scope, x["text"])
                    prompt = PROMPT_B2_DECIDE.format(
                        label=f'"{lab_shown}"' if lab_shown else "(no label printed with this legend)",
                        role=ROLE_TEXT.get(role, "not stated") if lab_shown else "no label printed",
                        scope=f'"{scope_shown}"' if scope_shown else "(none printed)",
                        header=shown or "(no header printed)", caption=f"Table caption: {cap}\n" if cap else "", values=values)
                    reused2 = prompt in decided
                    if not reused2:
                        SCHEMA = SCHEMA_B2_DECIDE
                        ans, u2 = chat(prompt, model)
                        decided[prompt] = ((ans if isinstance(ans, dict) else {}).get("decision") or "not established", u2)
                        n2 += 1
                    dec, u2 = decided[prompt]
                    segs.append({"span": [a, b], "text": x["text"][a:b], "decision": dec, "label": lab, "label_source": src,
                                 "scope": scope, "role": role, "label_shown": lab_shown, "scope_shown": scope_shown,
                                 "label_printed": bool(lab) and db.key(lab) in db.key(x["text"]),
                                 "evidence": " ".join(z for z in (lab_shown, scope_shown) if z),
                                 "copy_reused": reused1, "decision_reused": reused2,
                                 "usage": [None if reused1 else u1, None if reused2 else u2]})
                ds = [sg["decision"] for sg in segs]
                dec = "this column" if "this column" in ds else "another variable" if "another variable" in ds else "not established"
                pick = next(sg for sg in segs if sg["decision"] == dec)
                res.append({"paper": key[0], "column": key[1], "uid": key[2], "position": i, "decision": dec,
                            "evidence": pick["evidence"], "passage_text": x["text"], "header": shown, "caption": cap,
                            "segments": segs})
            print(f"  {col['paper']:20s} {col['column']:7s} " + " ".join(r["decision"][:4] for r in res if r["column"] == col["column"]
                                                                   and r["paper"] == col["paper"]), flush=True)
    finally:
        SCHEMA = saved
    v1.unload(model)
    f = OUT / f"identity_runB2_{model.split(':')[0]}_{stamp}.json"
    f.write_text(json.dumps({"model": model, "stamp": stamp, "prompt_copy": PROMPT_B2_COPY, "prompt_decide": PROMPT_B2_DECIDE,
                             "design": "B2", "spans": "heading+rank", "runs": res}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"-> {f} ({n1} copy calls, {n2} decision calls)")


# --- score -----------------------------------------------------------------------------------------------------------

READERS = {"gemma4": "base-gemma4-struct_2026-12-01_1256", "granite4.2": "base-granite4.2-struct_2026-12-01_1258"}


def cmd_score(run_files):
    G = {(c["paper"], c["column"]): c for c in db.gold()}
    pairs = {(r["paper"], r["column"], r["uid"]): r for r in
             json.loads((OUT / "identity_pairs_2026-12-01.json").read_text(encoding="utf-8"))}
    runs = {}
    for f in run_files:
        R = json.loads(Path(f).read_text(encoding="utf-8"))
        runs[R["model"].split(":")[0]] = {(r["paper"], r["column"], r["uid"]): r for r in R["runs"]}
    L = ["step 3B: the legend -> column decision (structured bundles, gold 2026-12-01); no reader answer shown", ""]
    DEC = ("this column", "another variable", "not established")
    for m, D in runs.items():
        L.append(f"== {m}: {len(D)} pairs")
        for name, sel in (("all pairs", lambda p: not p["compositional"]),
                          ("same-unit columns (named with the legend)", lambda p: p["identity_kind"] == "named with the legend"),
                          ("named in another unit", lambda p: p["identity_kind"] == "named in another unit"),
                          ("columns with no printed meaning", lambda p: p["identity_kind"] is None and not p["compositional"]),
                          ("the named sibling papers", lambda p: p["paper"] in SIBLING_PAPERS),
                          ("compositional (apart)", lambda p: p["compositional"])):
            cm = collections.Counter()
            for key, r in D.items():
                p = pairs[key]
                if sel(p):
                    cm[(p["gold"], r["decision"])] += 1
            if not cm:
                continue
            L.append(f"  {name}: gold class x decision ({', '.join(DEC)})")
            for g in ("this column", "sibling", "other"):
                row = [cm[(g, d)] for d in DEC]
                if sum(row):
                    L.append(f"     {g:12s} " + "  ".join(f"{v:4d}" for v in row) + f"   (n {sum(row)})")
            tp, fn = cm[("this column", "this column")], sum(cm[("this column", d)] for d in DEC[1:])
            fps = cm[("sibling", "this column")]
            fpo = cm[("other", "this column")]
            neg = sum(cm[(g, d)] for g in ("sibling", "other") for d in DEC)
            L.append(f"     recall {tp}/{tp + fn}; false associations: siblings {fps}/{sum(cm[('sibling', d)] for d in DEC)}, "
                     f"others {fpo}/{sum(cm[('other', d)] for d in DEC)}; precision {tp}/{tp + fps + fpo}")
        # evidence on true positives
        ok_p = ok_n = n = 0
        for key, r in D.items():
            p = pairs[key]
            if p["gold"] != "this column" or r["decision"] != "this column":
                continue
            n += 1
            ev = r["evidence"]
            hay = db.key(" ".join([r["passage_text"], r["header"] or "", r["caption"] or ""]))
            ok_p += bool(ev) and db.key(ev) in hay
            idw = lc.informative((G[key[:2]].get("identity") or {}).get("words", "") + " " + (r["header"] or ""))
            ok_n += bool(lc.informative(ev) & idw)
        L.append(f"  evidence on right 'this column' decisions: printed {ok_p}/{n}; names the variable (shares a word with the "
                 f"gold's identity words or the header) {ok_n}/{n}")
        L.append("")
    # the gate on the 3A readers' answers
    L.append("the gate on the step 3A readers (a decoded meaning stands only if the passage it cites is judged 'this column'):")
    scored = []
    for reader, rstamp in READERS.items():
        RR = json.loads((OUT / f"reader2_{rstamp}.json").read_text(encoding="utf-8"))
        S = {(x["paper"], x["column"], x["code"]): x for x in json.loads((OUT / f"reader2_scored_{rstamp}.json").read_text(encoding="utf-8"))}
        lab = json.loads((OUT / f"reader2_labels_{rstamp}.json").read_text(encoding="utf-8"))
        for judge, D in runs.items():
            stats = collections.Counter()
            removed = collections.defaultdict(list)
            for r in RR["runs"]:
                col = G[(r["paper"], r["column"])]
                kind = (col.get("identity") or {}).get("kind")
                for code, d in r["codes"].items():
                    x = S[(r["paper"], r["column"], code)]
                    a = d["answer"]
                    if a.get("status") != "stated" or not a.get("meaning"):
                        continue
                    m = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
                    uids = [r["bundle"][int(m.group(1)) - 1]] if m and 1 <= int(m.group(1)) <= len(r["bundle"]) else \
                        [u for j, u in enumerate(r["bundle"]) if db.key(a.get("quote", "")) and
                         db.key(a["quote"]) in db.key(D.get((r["paper"], r["column"], u), {}).get("passage_text", ""))]
                    keep = any(D.get((r["paper"], r["column"], u), {}).get("decision") == "this column" for u in uids)
                    raw = x["raw"]
                    if x["status"] not in DEF:
                        raw = "invented"
                    acc = x["outcome"]
                    for layer, val in (("raw", raw), ("accepted", acc)):
                        stats[(layer, val, keep)] += 1
                        stats[(layer, val, keep, "rows")] += x["rows"]
                    if not keep and raw == "right":
                        removed[kind].append(f"{r['paper']} {r['column']} {code!r}")
                    scored.append(dict(reader=reader, judge=judge, paper=r["paper"], column=r["column"], code=code,
                                       status=x["status"], rows=x["rows"], raw=raw, accepted=acc, keep=keep, kind=kind,
                                       cited=uids))
            L.append(f"  reader {reader}, judge {judge}:")
            for layer, wrong_vals in (("raw", ("wrong", "invented")), ("accepted", ("wrong legend", "hallucination"))):
                rk, rr = stats[(layer, "right", True)], stats[(layer, "right", False)]
                wk = sum(stats[(layer, v, True)] for v in wrong_vals)
                wr = sum(stats[(layer, v, False)] for v in wrong_vals)
                wkr = sum(stats[(layer, v, True, "rows")] for v in wrong_vals)
                wrr = sum(stats[(layer, v, False, "rows")] for v in wrong_vals)
                L.append(f"     {layer:8s}: right kept {rk}, removed {rr} ({stats[(layer, 'right', False, 'rows')]} rows); "
                         f"wrong/invented kept {wk} ({wkr} rows), removed {wr} ({wrr} rows)")
            L.append("     right raw readings removed, by identity kind: " +
                     "; ".join(f"{k}: {len(v)} ({', '.join(v[:6])})" for k, v in removed.items()))
    (OUT / "IDENTITY_REPORT_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    (OUT / "identity_scored_2026-12-01.json").write_text(json.dumps(scored, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pairs"
    if cmd == "pairs":
        cmd_pairs()
    elif cmd == "run":
        cmd_run(sys.argv[2])
    elif cmd == "score":
        cmd_score(sys.argv[2:])
    elif cmd == "segments":                              # design A, no model
        cmd_segments()
    elif cmd == "run-a":                                 # design A: one legend within a passage
        cmd_run_a(sys.argv[2])
    elif cmd == "run-b":                                 # design B: the legend's own label, then the decision
        cmd_run_b(sys.argv[2])
    elif cmd == "segments2":
        cmd_segments2()
    elif cmd == "run-a2":                                # corrected A: run-a2 <model> <earlier run-a file>
        cmd_run_a2(sys.argv[2], sys.argv[3])
    elif cmd == "roles-b2":                              # no model: the label-role rule on one-call B's labels
        cmd_roles_b2(sys.argv[2])
    elif cmd == "run-b2":                                # design B in two calls: copy the label, then decide
        cmd_run_b2(sys.argv[2])
    else:
        sys.exit(f"unknown command {cmd}")
