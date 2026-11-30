"""Vidal2023 retest after adding its supplement S2 (Tables S3/S4 define the trait codes), 2026-11-30.
Run from tree_extraction/src/v24 on the remote after Vidal2023_full.md was rebuilt with MinerU. Writes only to
~/decode_diag_2026-11-30/. The shared gold file is not changed: Vidal's columns get an in-memory revision.
  1. retrieval: the combined bundle (8 passages / 6,000 characters) rebuilt on the new markdown; is the S2
     definition in it?
  2. the reader carried forward: base prompt (column_reader.PROMPT), check v3; gemma4:e4b, temperature 0.
  3. Vidal's codes old (old markdown, old gold, base run) against new; the benchmark totals with Vidal replaced.
"""
import collections, copy, json, time
from pathlib import Path
import column_reader as cr
import column_reader2 as cr2
import column_reader3 as c3
import decode_bench as db
import decoder as v1
import full_run_v24 as fr

OUT = Path.home() / "decode_diag_2026-11-30"
OUT.mkdir(exist_ok=True)
BD = Path("../../output/decoding_bench")
P_ = "Vidal2023"
# the gold revision from S2's Table S3 (ants, t11) and Table S4 (bees, t12): (meaning, quote) per code
NEW = {
    "t11c7": {"NSD": ("non-strictly diurnal", "(1) Non-strictly diurnal (NSD)"), "SD": ("strictly diurnal", "(2) Strictly diurnal (SD)")},
    "t11c8": {"1.0": ("individual", "(1) Individual"), "2.0": ("group", "(2) Group"), "3.0": ("collective", "(3) Collective")},
    "t11c9": {"0.0": ("no", "(0) No"), "1.0": ("yes", "(1) Yes")},
    "t11c10": {"0.0": ("no", "(0) No"), "1.0": ("yes", "(1) Yes")},
    "t11c11": {"0.0": ("no", "(0) No"), "1.0": ("yes", "(1) Yes")},
    "t11c14": {"1.0": ("low", "(1) Low"), "2.0": ("medium", "(2) Medium"), "3.0": ("high", "(3) High")},
    "t12c4": {"0.0": ("ground", "(0) Ground"), "1.0": ("wood", "(1) Wood"), "2.0": ("snail shells", "(2) Snail shells"), "3.0": ("hives", "(3) Hives")},
    "t12c5": {"0.0": ("very small", "(0) Very small"), "1.0": ("small", "(1) Small"), "2.0": ("medium", "(2) Medium"), "3.0": ("large", "(3) Large")},
    "t12c6": {"1.0": ("short", "(1) Short"), "2.0": ("long", "(2) Long")},
}
head = fr.head_runs()
GOLD = {(c["paper"], c["column"]): c for c in db.gold()}
P = db.Paper(P_, head)
print("units", len(P.units), "tables", len(P.grids), flush=True)
RUN = json.loads((BD / "reader_run_2026-11-29_2233.json").read_text(encoding="utf-8"))
old_ans = {(r["column"], code): d["answer"] for r in RUN["runs"] if r["condition"] == "combined" and r["paper"] == P_
           for code, d in r["codes"].items()}
OLD = json.loads((BD / "reader2_scored_base+v3_2026-11-29_2233.json").read_text(encoding="utf-8"))
L = []
def say(s=""):
    L.append(s); print(s, flush=True)

new_rows = []
say(f"Vidal2023 retest with S2: {len(P.units)} units, {len(P.grids)} tables (S2 appended after S1)")
for cn, codes in NEW.items():
    col = copy.deepcopy(GOLD[(P_, cn)])
    for code, (m, q) in codes.items():
        e = col["codes"][code]
        e.update(status="defined", meaning=m, quotes=[q], pairing="enumeration")
    k, c = db.tk(cn)
    header = P.header(k, c)
    cc = db.column_codes(P, k, c, col)
    take, used = db.bundle(db.candidates(P, k, c, cc, header, c3.CHANNEL), cc, *cr.BUDGET)
    prompt = cr.prompt_for(P, k, c, col, take)
    t0 = time.time()
    ans, usage = cr.chat(prompt)
    ents = [a for a in (ans or {}).get("codes", []) if isinstance(a, dict)]
    say(f"\n== {cn} header {header!r} (GT trait {col.get('traits_gt')}); {len(take)} passages, {time.time() - t0:.1f}s")
    for i, x in enumerate(take, 1):
        has = sorted(code for code, (m, q) in codes.items() if db.key(q) in db.key(x["text"]))
        say(f"   P{i} ({cr.where(x['u'])}) gold for {has or '-'}: {x['text'][:110]!r}")
    for code, e in col["codes"].items():
        a = next((x for x in ents if str(x.get("code", "")).strip() == code), None) or \
            next((x for x in ents if v1.same_form(str(x.get("code", "")), code)), None) or {}
        ok, why = c3.check_v3(a, take, list(col["codes"])) if a else (False, "no answer")
        ev = db.covered(take, e["quotes"])
        d = {"check": ok, "why": why, "evidence_in_bundle": ev,
             "answer": {k2: db.flat(a.get(k2)) for k2 in ("status", "meaning", "passage", "quote")},
             "rows": len(P.cells_with(k, c, code, set(col["codes"])))}
        out = cr.outcome(e, d, {}, None)
        raw = cr2.raw_reading(e, d["answer"], None)
        o = next(x for x in OLD if x["paper"] == P_ and x["column"] == cn and x["code"] == code)
        oa = old_ans.get((cn, code), {})
        say(f"   {code!r:6s} gold {e['meaning']!r:18s} evidence {'in' if ev else 'NOT in'} bundle | new: {out} (raw {raw}) "
            f"{d['answer']['meaning'][:45]!r} quote {d['answer']['quote'][:40]!r} [{why}] | old: {o['outcome']} {oa.get('meaning', '')[:35]!r}")
        new_rows.append(dict(condition="base+v3", paper=P_, column=cn, code=code, status=e["status"], gold=e["meaning"],
                             rows=d["rows"], outcome=out, raw=raw, why=why, evidence=ev,
                             **{f"a_{k2}": v for k2, v in d["answer"].items()}))
v1.unload(v1.GEMMA)

def criteria(rows, tag):
    d = [x for x in rows if x["status"] in cr.DEFINED]
    ev = [x for x in d if x["evidence"]]
    right_ev = sum(x["outcome"] == "right" for x in ev)
    wrong = sum(x["outcome"] == "wrong legend" for x in d)
    rd = sum(x["rows"] for x in d) or 1
    rr = sum(x["rows"] for x in d if x["outcome"] == "right")
    rw = sum(x["rows"] for x in d if x["outcome"] == "wrong legend")
    hall = sum(x["outcome"] == "hallucination" for x in rows if x["status"] in cr.NO_MEANING)
    rev = sum(x["outcome"] == "review" for x in rows)
    say(f"\n{tag}: defined / abbreviation {len(d)} codes, {rd} rows; C1 denominator {len(ev)}; open cases {rev}")
    say(f"  {'PASS' if right_ev >= 0.9 * len(ev) else 'FAIL'}  C1 right {right_ev}/{len(ev)} = {right_ev / len(ev):.1%}")
    say(f"  {'PASS' if wrong <= 0.03 * len(d) and rw <= 0.015 * rd else 'FAIL'}  C2 wrong {wrong}/{len(d)} codes (limit {0.03 * len(d):.1f}), {rw}/{rd} rows ({rw / rd:.2%})")
    say(f"  {'PASS' if hall <= 2 else 'FAIL'}  C3 hallucinations {hall}")
    say(f"  {'PASS' if rr >= 0.83 * rd else 'FAIL'}  C4 rows right {rr}/{rd} = {rr / rd:.1%}")
    c = collections.Counter(x["outcome"] for x in d)
    say("  defined outcomes: " + ", ".join(f"{k} {v}" for k, v in c.most_common()))

criteria([x for x in OLD], "before (base+v3, old markdown, old gold)")
criteria([x for x in OLD if x["paper"] != P_] + new_rows, "after (Vidal with S2, revised Vidal gold)")
(OUT / "VIDAL_RETEST.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
(OUT / "vidal_retest_rows.json").write_text(json.dumps(new_rows, indent=1, ensure_ascii=False), encoding="utf-8")
print("->", OUT / "VIDAL_RETEST.txt")
