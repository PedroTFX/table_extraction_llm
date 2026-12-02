"""
column_verifier.py — check L (2026-12-02): the pairing check as a model's decision. The plan and the criteria were
fixed in output/decoding_bench/CHECK_L_PLAN_2026-12-02.md before any run. The readers' answers, the structured
bundles, the gold, the A2 gate, checks v3/v4 and column_reader*.py stay frozen. Nothing is built into the pipeline;
held_b is untouched.

check L. Code keeps only what is not a judgement of the pairing:
  - the answer is 'stated' with a meaning and a quote, and the meaning is not the code itself;
  - the quote is printed in the bundle: the cited passage first, then the others; each as shown, as its whole unit,
    and with its structural-context markers removed. The passage where it is printed is the citation from then on
    (the passage A2 judges).
Whether that passage pairs this code with this meaning is the model's decision (PROMPT_L, one call per answer, gemma,
temperature 0): 'yes' accepts; 'another code's meaning', 'not this meaning' and 'not given' refuse. No shape, wording
or abbreviation rule of checks v1-v4 is applied, and the meaning goes out as the reader gave it.
Reported apart, as a diagnostic: 'v3 or L' (L judges only what v3 refuses).

    python column_verifier.py selftest [model]            the gold-derived pairing self-test, check L and v3 on the same
                                                          pairings -> CHECK_L_SELFTEST_<date>.txt, checkL_selftest_<model>.json
    python column_verifier.py rescore <run.json> [model]  a frozen step-3A run's answers judged by check L
                                                          -> checkL_run_<stamp>_L.json and _Lc.json ('v3 or L'), each
                                                          scored by column_reader2's scoring; CHECK_L_CHANGES_<stamp>.txt
    python column_verifier.py analysis [model]            no model call -> CHECK_L_ANALYSIS_2026-12-02<tag>.txt, on that
                                                          verifier's files (tag '' for gemma, '-<model>' otherwise)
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
import column_reader2 as cr2
import column_reader3 as cr3
import column_reader4 as cr4
import decode_bench as db
import decoder as v1
import full_run_v24 as fr

OUT = db.OUT
V3 = cr3.check_v3
GEMMA = v1.GEMMA
DECISIONS = ["yes", "another code's meaning", "not this meaning", "not given"]

PROMPT_L = """A reader was asked what one code of a table column means, using passages of the same scientific paper. It answered with a meaning and a quote copied from the passage below. You check that answer against the passage.

Codes in the column: {codes}
Code: {code}
The reader's meaning: {meaning}
The reader's quote: {quote}

Passage: {passage}

Does the passage give THIS code THIS meaning?
- evidence: the printed words of the passage that pair this code with its meaning, copied exactly ("" if the passage pairs it with nothing)
- decision:
  "yes": the passage gives this code this meaning. Differences of form do not count against it: singular or plural, a word ending, capital letters, or a gloss, description or example that the passage prints for the same category, kept or left out. Example: when the passage prints "K = karst slope, RS = rocky scree", the meaning "Karst slopes" for K is "yes".
  "another code's meaning": the meaning is what the passage gives for a different code ("rocky scree" for K in that example).
  "not this meaning": the passage gives this code a meaning, but the reader's meaning names something else: only part of it, so that it means another or a broader category ("slope" for K); more than it, such as another code's category or the whole list added; or the name of the variable instead of this code's category.
  "not given": the passage gives no meaning for this code.
A code need not be printed: it may abbreviate a category the passage names. That counts only when the category is one item of a list the passage prints (for a code "subm", "submerged" in "emergent, submerged or floating") and no other item of that list fits the code's letters as well. A code made of parts ("subm.lg") takes one category for each part; a meaning that covers only some of its parts is "not this meaning".

Reply with JSON only."""
EXAMPLES_L = ["K = karst slope, RS = rocky scree", "Karst slopes", "emergent, submerged or floating", "subm.lg"]
SCHEMA_L = {"type": "object", "required": ["evidence", "decision"],
            "properties": {"evidence": {"type": "string"}, "decision": {"type": "string", "enum": DECISIONS}}}


def vtag(model):
    """File-name tag of the verifier: '' for gemma (the first run's names), '-<model>' for another (2026-12-02)."""
    return "" if model == GEMMA else "-" + model.split(":")[0]


def examples_check():
    """Stop before any call if a prompt example is printed in a paper of the set."""
    hits = [(f.parent.name, e) for f in sorted(_paths.PAPERS.glob("*/*_full.md"))
            for e in EXAMPLES_L if e in f.read_text(encoding="utf-8", errors="replace")]
    if hits:
        sys.exit(f"prompt examples printed in papers: {hits[:5]}")


def chat(prompt, model, timeout=900):
    """One request (temperature 0, 16k context, check L's schema), as column_reader3.chat."""
    body = {"model": model, "stream": False, "format": SCHEMA_L, "think": False,
            "messages": [{"role": "user", "content": prompt}], "options": {"temperature": 0, "num_ctx": 16384}}
    for attempt in range(3):
        try:
            req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            t0 = time.time()
            with urllib.request.urlopen(req, timeout=timeout) as r:
                res = json.loads(r.read())
            usage = {k: res.get(k) for k in ("prompt_eval_count", "eval_count")}
            usage["seconds"] = round(time.time() - t0, 2)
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
            time.sleep(10 * (attempt + 1))
        except Exception:
            if attempt == 2:
                raise
            time.sleep(10 * (attempt + 1))


def locate(a, take):
    """-> (passage number, text) where the quote is printed: the cited passage first, then the others; each as shown,
    as its whole unit, then with its structural-context markers removed. None if it is printed nowhere."""
    q = db.key(db.flat(a.get("quote")))
    if not q:
        return None
    cited = cr4._cited(a, take)
    for i in ([cited] if cited else []) + [j for j in range(1, len(take) + 1) if j != cited]:
        x = take[i - 1]
        shown = x.get("text") or ""
        for view in (shown, (x.get("u") or {}).get("flat") or "", cr4.unmarked(shown)):
            if view and q in db.key(view):
                return i, view
    return None


CACHE: dict = {}


def check_l(a, take, others=(), model=GEMMA):
    """-> (ok, why, record). record: the passage where the quote is printed ('P<n>'), the model's decision and
    evidence, the call's usage."""
    code, meaning, quote = str(a.get("code", "")), db.flat(a.get("meaning")), db.flat(a.get("quote"))
    if a.get("status") != "stated":
        return False, "not stated", {}
    if not meaning or not quote:
        return False, "no meaning or quote", {}
    if db.norm(meaning) == db.norm(code):
        return False, "meaning is the code", {}
    loc = locate(a, take)
    if not loc:
        return False, "quote not printed in the bundle", {}
    i, view = loc
    prompt = PROMPT_L.format(codes=", ".join(str(c) for c in others) or code, code=code, meaning=meaning, quote=quote,
                             passage=view)
    cached = prompt in CACHE
    if not cached:
        CACHE[prompt] = chat(prompt, model)
    ans, usage = CACHE[prompt]
    ans = ans if isinstance(ans, dict) else {}
    dec = ans.get("decision") if ans.get("decision") in DECISIONS else "no decision"
    rec = {"passage": f"P{i}", "decision": dec, "evidence": db.flat(ans.get("evidence")),
           "usage": {} if cached else usage}
    return dec == "yes", f"L: {dec}", rec


# --- the gold-derived pairing self-test (as column_reader.cmd_selftest) ------------------------------------------------

def cmd_selftest(model=GEMMA):
    examples_check()
    head = fr.head_runs()
    G = [c for c in db.gold() if (c["paper"], c["column"]) not in cr.SKIP]
    tally, recs = collections.Counter(), []
    for p in sorted({c["paper"] for c in G}):
        P = db.Paper(p, head)
        for col in (c for c in G if c["paper"] == p):
            spots = {}
            for code, e in col["codes"].items():
                if e["status"] != "defined":
                    continue
                for q in e["quotes"]:
                    for u in P.units:
                        for s, t in cr._pos_text(q, u["flat"]):
                            pm = cr.printed_meaning(e, u["flat"][s:t])
                            if pm:
                                spots.setdefault(code, []).append((u, s, t, pm))
            codes = list(spots)
            for i, x in enumerate(codes):
                for y in codes[i + 1:]:
                    for ux, sx, tx, mx in spots[x][:2]:
                        for uy, sy, ty, my in spots[y][:2]:
                            if ux is not uy or db.norm(mx) == db.norm(my) or db.norm(mx).startswith(db.norm(my)) \
                                    or db.norm(my).startswith(db.norm(mx)):
                                continue
                            span = ux["flat"][min(sx, sy):max(tx, ty)]
                            take = [{"text": ux["flat"], "u": ux}]
                            for code, mean, good in ((x, mx, True), (y, my, True), (x, my, False), (y, mx, False)):
                                a = {"code": code, "status": "stated", "meaning": mean, "quote": span, "passage": "P1"}
                                okl, whyl, rec = check_l(a, take, list(col["codes"]), model)
                                ok3, why3 = V3(a, take, list(col["codes"]))
                                tally[("L", good, okl)] += 1
                                tally[("v3", good, ok3)] += 1
                                recs.append({"paper": p, "column": col["column"], "code": code, "meaning": mean,
                                             "right_pairing": good, "quote": span, "L": okl, "decision": rec.get("decision"),
                                             "why": whyl, "evidence": rec.get("evidence") or "", "v3": ok3, "v3_why": why3,
                                             "usage": rec.get("usage")})
        print(f"  {p:22s} done", flush=True)
    v1.unload(model)
    summ = {n: {"right accepted": [tally[(n, True, True)], tally[(n, True, True)] + tally[(n, True, False)]],
                "wrong refused": [tally[(n, False, False)], tally[(n, False, True)] + tally[(n, False, False)]]}
            for n in ("L", "v3")}
    (OUT / f"checkL_selftest_{model.split(':')[0]}.json").write_text(
        json.dumps({"model": model, "prompt": PROMPT_L, "summary": summ, "pairings": recs}, indent=1, ensure_ascii=False),
        encoding="utf-8")
    L = [f"check L self-test ({model}) on the gold's pairings: right accepted {summ['L']['right accepted'][0]}/"
         f"{summ['L']['right accepted'][1]}, wrong refused {summ['L']['wrong refused'][0]}/{summ['L']['wrong refused'][1]}",
         f"check v3 on the same pairings: right accepted {summ['v3']['right accepted'][0]}/{summ['v3']['right accepted'][1]}, "
         f"wrong refused {summ['v3']['wrong refused'][0]}/{summ['v3']['wrong refused'][1]}", ""]
    for good in (True, False):
        c = collections.Counter(r["decision"] or r["why"] for r in recs if r["right_pairing"] == good)
        L.append(f"L's decisions on {'right' if good else 'wrong'} pairings: " + ", ".join(f"{k} {n}" for k, n in c.most_common()))
    L += ["", "every L verdict against the expected one (paper column code = meaning; decision; evidence; v3's verdict):"]
    for r in recs:
        if r["L"] != r["right_pairing"]:
            L.append(f"  {r['paper']} {r['column']} {r['code']!r} = {r['meaning'][:60]!r} ({'right' if r['right_pairing'] else 'wrong'}"
                     f" pairing) -> {r['why']}; evidence {r['evidence'][:80]!r}; v3 {r['v3']}; quote {r['quote'][:110]!r}")
    out = OUT / f"CHECK_L_SELFTEST_{time.strftime('%Y-%m-%d')}{vtag(model)}.txt"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:6]))


# --- rescore a frozen structured run -----------------------------------------------------------------------------------

def cmd_rescore(run_file, model=GEMMA):
    import source_structure as ss
    examples_check()
    head = fr.head_runs()
    R = json.loads(Path(run_file).read_text(encoding="utf-8"))
    G = {(c["paper"], c["column"]): c for c in db.gold()}
    runs_l, runs_c, L, cache, mism, n = [], [], [], {}, [], 0
    for r in R["runs"]:
        p = r["paper"]
        if p not in cache:
            P = db.Paper(p, head)
            cache[p] = (P, ss.Structure(P, head.get(p, [])))
        P, S = cache[p]
        col = G[(p, r["column"])]
        k, c = db.tk(r["column"])
        codes = db.column_codes(P, k, c, col)
        take, used = db.bundle(ss.candidates_structured(P, S, k, c, codes, S.header(k, c), cr3.CHANNEL), codes,
                               *cr.BUDGET)
        if [x["u"]["uid"] for x in take] != r["bundle"]:
            sys.exit(f"bundle differs from the recorded run: {p} {r['column']}")
        per_l, per_c = {}, {}
        for code, d in r["codes"].items():
            a0 = d["answer"]
            a = dict(a0, code=code)
            v3 = V3(a, take, list(col["codes"])) if a0.get("status") else (False, "no answer")
            if v3 != (d["check"], d["why"]):
                mism.append(f"  {p} {r['column']} {code!r}: recorded {d['check']} {d['why']!r}, now {v3}")
            ok, why, rec = check_l(a, take, list(col["codes"]), model) if a0.get("status") else (False, "no answer", {})
            n += bool(rec.get("usage"))
            ans = dict(a0, passage=rec["passage"]) if rec.get("passage") else dict(a0)
            base = {"v3": {"check": d["check"], "why": d["why"]}, "answer_orig": a0, "L": rec}
            per_l[code] = dict(d, answer=ans, check=ok, pairing_ok=ok, why=why, **base)
            okc = d["check"] or ok
            per_c[code] = dict(d, answer=a0 if d["check"] else ans, check=okc, pairing_ok=okc,
                               why=d["why"] if d["check"] else why, **base)
            if ok != d["check"]:
                e = col["codes"][code]
                L.append(f"  {p} {r['column']} {code!r} ({e['status']}; gold {e.get('meaning')!r}; {d['rows']} rows): "
                         f"v3 {'accept' if d['check'] else 'refuse'} ({d['why']}) -> L {'accept' if ok else 'refuse'} ({why})\n"
                         f"      answer: meaning {a0.get('meaning')!r} | passage {a0.get('passage')} -> {rec.get('passage', '-')}"
                         f" | quote {a0.get('quote')!r}\n      L's evidence: {rec.get('evidence', '')!r}")
        runs_l.append(dict(r, codes=per_l))
        runs_c.append(dict(r, codes=per_c))
    v1.unload(model)
    for tag, runs, name in ((f"L{vtag(model)}", runs_l, "check L"), (f"Lc{vtag(model)}", runs_c, "v3 or check L")):
        stamp = f"{R['stamp']}_{tag}"
        f = OUT / f"checkL_run_{stamp}.json"
        f.write_text(json.dumps(dict(R, stamp=stamp, check=name, verifier=model, verifier_prompt=PROMPT_L, runs=runs),
                                indent=1, ensure_ascii=False), encoding="utf-8")
        cr2.cmd_score(f, OUT / f"reader2_labels_{R['stamp']}.json")
    head_lines = [f"check L ({model}) on {R['stamp']} (answers unchanged): {n} calls; {len(L)} verdicts differ from v3; "
                  f"v3 reproduced on the rebuilt bundles: {'yes' if not mism else 'NO, ' + str(len(mism)) + ' mismatches'}"] + mism
    (OUT / f"CHECK_L_CHANGES_{R['stamp']}{vtag(model)}.txt").write_text("\n".join(head_lines + L) + "\n", encoding="utf-8")
    print(head_lines[0])
    return n


# --- analysis (no model) -----------------------------------------------------------------------------------------------

READ = {"gemma4": "base-gemma4-struct_2026-12-01_1256", "granite4.2": "base-granite4.2-struct_2026-12-01_1258"}
A2_FILE = "identity_runA2_gemma4_2026-12-01_1750.json"
COMPOSITIONAL = {("Noriega2023", "t7c11"), ("Normandin2017", "t8c4")}


def _load(stamp):
    S = {(x["paper"], x["column"], x["code"]): x
         for x in json.loads((OUT / f"reader2_scored_{stamp}.json").read_text(encoding="utf-8"))}
    f = OUT / (f"checkL_run_{stamp}.json" if re.search(r"_Lc?(?:-[\w.]+)?$", stamp) else f"reader2_{stamp}.json")
    R = {(r["paper"], r["column"]): r for r in json.loads(f.read_text(encoding="utf-8"))["runs"]}
    return S, R


def cmd_analysis(model=GEMMA):
    vt = vtag(model)
    A2, TXT = {}, {}
    for r in json.loads((OUT / A2_FILE).read_text(encoding="utf-8"))["runs"]:
        A2[(r["paper"], r["column"], r["uid"])] = r["decision_heading+rank"]
        TXT[(r["paper"], r["column"], r["uid"])] = r["passage_text"]

    def cited(R, k):
        r = R[k[:2]]
        a = r["codes"][k[2]]["answer"]
        m = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
        if m and 1 <= int(m.group(1)) <= len(r["bundle"]):
            return [r["bundle"][int(m.group(1)) - 1]]
        q = db.key(a.get("quote"))
        return [u for u in r["bundle"] if q and q in db.key(TXT.get((k[0], k[1], u)))]

    def metrics(S, R, gate):
        keep = (lambda k: True) if not gate else (lambda k: any(A2.get((k[0], k[1], u)) == "this column" for u in cited(R, k)))
        d = [k for k, x in S.items() if x["status"] in cr.DEFINED]
        clean = [k for k in d if S[k]["evidence"] and k[:2] not in COMPOSITIONAL]
        right = lambda k: S[k]["outcome"] == "right" and keep(k)
        wrong = [k for k in d if S[k]["outcome"] == "wrong legend" and keep(k)]
        hall = [k for k, x in S.items() if x["status"] in cr.NO_MEANING and x["outcome"] == "hallucination" and keep(k)]
        review = [k for k, x in S.items() if x["outcome"] == "review" and keep(k)]
        return {"c1": (sum(map(right, clean)), len(clean)), "c2": (len(wrong), len(d), sum(S[k]["rows"] for k in wrong),
                sum(S[k]["rows"] for k in d)), "c3": len(hall), "c4": (sum(S[k]["rows"] for k in d if right(k)),
                sum(S[k]["rows"] for k in d)), "review": review, "wrong": wrong, "hall": hall}

    def line(name, m):
        c1, c2 = m["c1"], m["c2"]
        ok2 = c2[0] <= 0.03 * c2[1] and c2[2] <= 0.015 * c2[3]
        return (f"  {name:14s} C1 {c1[0]}/{c1[1]} {c1[0] / c1[1]:.1%} {'PASS' if c1[0] >= 0.9 * c1[1] else 'FAIL'} | C2 "
                f"{c2[0]} codes, {c2[2] / c2[3]:.2%} rows {'PASS' if ok2 else 'FAIL'} | C3 {m['c3']} "
                f"{'PASS' if m['c3'] <= 2 else 'FAIL'} | C4 {m['c4'][0] / m['c4'][1]:.2%} "
                f"{'PASS' if m['c4'][0] >= 0.83 * m['c4'][1] else 'FAIL'}" + (f" | review {len(m['review'])}" if m["review"] else ""))

    L = [f"Check L (the pairing check as a model's decision), verifier {model}, tuning, against CHECK_L_PLAN_2026-12-02.md", ""]
    crit = []
    sf = OUT / f"checkL_selftest_{model.split(':')[0]}.json"
    if sf.exists():
        st = json.loads(sf.read_text(encoding="utf-8"))
        s = st["summary"]
        L.append(f"pairing self-test: L right accepted {s['L']['right accepted'][0]}/{s['L']['right accepted'][1]}, wrong "
                 f"refused {s['L']['wrong refused'][0]}/{s['L']['wrong refused'][1]}; v3 right {s['v3']['right accepted'][0]}/"
                 f"{s['v3']['right accepted'][1]}, wrong refused {s['v3']['wrong refused'][0]}/{s['v3']['wrong refused'][1]}")
        secs = [x["usage"].get("seconds") or 0 for x in st["pairings"] if x.get("usage")]
        L.append(f"  calls {len(secs)}, seconds {sum(secs):.0f}")
        crit.append(("pairing self-test, wrong refused >= 438/442", s["L"]["wrong refused"][0] >= 438,
                     f"{s['L']['wrong refused'][0]}/{s['L']['wrong refused'][1]}"))
        crit.append(("pairing self-test, right accepted >= 430/442", s["L"]["right accepted"][0] >= 430,
                     f"{s['L']['right accepted'][0]}/{s['L']['right accepted'][1]}"))
    else:
        L.append("pairing self-test: not run")
    L.append("")
    for reader, stamp in READ.items():
        if not (OUT / f"reader2_scored_{stamp}_L{vt}.json").exists():
            L += [f"== {reader}: check L not run", ""]
            continue
        S3, R3 = _load(stamp)
        SL, RL = _load(f"{stamp}_L{vt}")
        SC, RC = _load(f"{stamp}_Lc{vt}")
        L.append(f"== {reader} reader ({stamp}), verifier {model}")
        M = {}
        for gate in (False, True):
            for name, S, R in (("v3", S3, R3), ("L", SL, RL), ("v3 or L", SC, RC)):
                M[(name, gate)] = metrics(S, R, gate)
                L.append(line(f"{name}{' + A2' if gate else ''}", M[(name, gate)]))
        calls = [d["L"]["usage"] for r in RL.values() for d in r["codes"].values() if (d.get("L") or {}).get("usage")]
        L.append(f"  calls {len(calls)}, seconds {sum(u.get('seconds') or 0 for u in calls):.0f}, prompt tokens "
                 f"median {sorted(u.get('prompt_eval_count') or 0 for u in calls)[len(calls) // 2] if calls else 0}")
        dec = collections.Counter((d.get("L") or {}).get("decision") or d["why"] for r in RL.values() for d in r["codes"].values())
        L.append("  L's verdicts: " + ", ".join(f"{k} {v}" for k, v in dec.most_common()))
        caught = [k for k in S3 if S3[k]["outcome"] == "grounding: check caught a wrong answer"]
        acc = [k for k in caught if RL[k[:2]]["codes"][k[2]]["check"]]
        L.append(f"  answers v3 caught as wrong: {len(caught)}; accepted by L: {len(acc)} " +
                 str([f"{k[0]} {k[1]} {k[2]}" for k in acc]))
        refused = [k for k in S3 if S3[k]["outcome"] == "grounding: check refused a right answer"]
        got = [k for k in refused if SL[k]["outcome"] == "right"]
        L.append(f"  right readings v3 refused: {len(refused)}; accepted by L: {len(got)} codes, "
                 f"{sum(SL[k]['rows'] for k in got)}/{sum(S3[k]['rows'] for k in refused)} rows; not recovered: " +
                 (", ".join(f"{k[0]} {k[1]} {k[2]!r} ({RL[k[:2]]['codes'][k[2]]['why']})" for k in refused if k not in got) or "none"))
        lost = [k for k in S3 if S3[k]["outcome"] == "right" and SL[k]["outcome"] != "right"]
        L.append(f"  right decodes v3 accepts that L refuses: {len(lost)} codes, {sum(S3[k]['rows'] for k in lost)} rows" +
                 ("" if not lost else ": " + ", ".join(f"{k[0]} {k[1]} {k[2]!r} ({RL[k[:2]]['codes'][k[2]]['why']})" for k in lost)))
        for gate in (False, True):
            for nm_, key_ in (("wrong (C2)", "wrong"), ("hallucinated (C3)", "hall")):
                new = [k for k in M[("L", gate)][key_] if k not in M[("v3", gate)][key_]]
                if new:
                    L.append(f"  {nm_} under L{' + A2' if gate else ''} but not v3: " + ", ".join(
                        f"{k[0]} {k[1]} {k[2]!r} = {RL[k[:2]]['codes'][k[2]]['answer'].get('meaning')!r:.60}" for k in new))
        if reader == "gemma4":
            crit.append(("C1 (L, ungated) >= 168/186", M[("L", False)]["c1"][0] >= 168, f"{M[('L', False)]['c1'][0]}/{M[('L', False)]['c1'][1]}"))
            crit.append(("known wrong answers: all 15 refused", not acc and len(caught) == 15, f"{len(caught) - len(acc)}/{len(caught)} refused"))
            for gate in (False, True):
                a3, al = M[("v3", gate)], M[("L", gate)]
                ok = al["c2"][0] <= a3["c2"][0] and al["c2"][2] <= a3["c2"][2] and al["c3"] <= a3["c3"]
                crit.append((f"C2, C3 no regression{' with A2' if gate else ', ungated'}", ok,
                             f"wrong {al['c2'][0]} codes / {al['c2'][2]} rows (v3 {a3['c2'][0]} / {a3['c2'][2]}); C3 {al['c3']} (v3 {a3['c3']})"))
        L.append("  every verdict that differs from v3 (gold status; rows; v3 outcome -> L outcome; L's decision; evidence):")
        for k in sorted(k for k in S3 if R3[k[:2]]["codes"][k[2]]["check"] != RL[k[:2]]["codes"][k[2]]["check"]):
            d = RL[k[:2]]["codes"][k[2]]
            L.append(f"    {k[0]} {k[1]} {k[2]!r} ({S3[k]['status']}; gold {S3[k]['gold']!r}; {S3[k]['rows']} rows): {S3[k]['outcome']}"
                     f" -> {SL[k]['outcome']} [{d['why']}] meaning {d['answer'].get('meaning')!r:.70}; evidence "
                     f"{(d.get('L') or {}).get('evidence', '')!r:.90}")
        L.append("")
    L.append("criteria (gemma reader), fixed before the run:")
    L += [f"  {'PASS' if ok else 'FAIL'}  {name}: {det}" for name, ok, det in crit]
    (OUT / f"CHECK_L_ANALYSIS_2026-12-02{vt}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "selftest":
        cmd_selftest(sys.argv[2] if len(sys.argv) > 2 else GEMMA)
    elif cmd == "rescore":
        cmd_rescore(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else GEMMA)
    elif cmd == "analysis":
        cmd_analysis(sys.argv[2] if len(sys.argv) > 2 else GEMMA)
    else:
        sys.exit(__doc__)
