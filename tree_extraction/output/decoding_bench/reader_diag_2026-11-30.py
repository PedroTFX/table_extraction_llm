"""Why do the reader's failures keep happening: is the text present, or is it the model? (diagnostic, 2026-11-30)
Run from tree_extraction/src/v24 on the remote. Writes only to ~/decode_diag_2026-11-30/.
  A  no model: rebuild exactly what gemma saw for each failing column (bundle checked against the run's), flag
     which passages hold the gold evidence and which hold the quote gemma used; for the undefined columns, search
     the whole paper for the column's own words.
  B  gemma4:e4b, the base prompt: B0 the same prompt again (determinism), B1 only the passages with the gold
     evidence (reading-miss columns), B2 the passage gemma quoted removed (hallucination columns).
  C  nimble:9b, the same full prompts (a capacity probe; nimble is used elsewhere for yes/no decisions).
One model at a time; each unloaded after.
"""
import collections, json, re, sys, time, urllib.request
from pathlib import Path
import column_reader as cr
import decode_bench as db
import decoder as v1
import full_run_v24 as fr

OUT = Path.home() / "decode_diag_2026-11-30"
OUT.mkdir(exist_ok=True)
BD = Path("../../output/decoding_bench")
head = fr.head_runs()
G = {(c["paper"], c["column"]): c for c in db.gold()}
RUN = json.loads((BD / "reader_run_2026-11-29_2233.json").read_text(encoding="utf-8"))
runs = {(r["paper"], r["column"]): r for r in RUN["runs"] if r["condition"] == "combined"}
SC = {(x["paper"], x["column"], x["code"]): x for x in
      json.loads((BD / "reader2_scored_base+v3_2026-11-29_2233.json").read_text(encoding="utf-8"))}
HALL = [("Fiedler2021", "t7c2"), ("Vidal2023", "t11c14"), ("Vidal2023", "t11c8"), ("Wallon2024", "t28c5"), ("Wallon2024", "t28c11")]
READ = [("Noriega2023", "t7c11"), ("Normandin2017", "t8c4"), ("Tonelli2021", "t7c13"), ("Tonelli2021", "t7c14"),
        ("Uemori2022", "t3c1"), ("Uemori2022", "t3c6"), ("Guariento2020", "t4c17"), ("AmbspergTraun1991", "t0c4"),
        ("Keller1998", "t1c6"), ("Wallon2024", "t35c14")]
L = []
def say(s=""):
    L.append(s); print(s, flush=True)

def chat(model, prompt):
    body = {"model": model, "stream": False, "format": cr.SCHEMA,
            "messages": [{"role": "user", "content": prompt}], "options": {"temperature": 0, "num_ctx": 16384}}
    if model == v1.GEMMA:
        body["think"] = False
    t0 = time.time()
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        res = json.loads(r.read())
    try:
        ans = json.loads(res.get("message", {}).get("content", ""))
    except json.JSONDecodeError:
        ans = {"_raw": res.get("message", {}).get("content", "")[:500]}
    return ans, round(time.time() - t0, 1)

def answers(ans, col):
    ents = [a for a in (ans or {}).get("codes", []) if isinstance(a, dict)]
    out = {}
    for code in col["codes"]:
        a = next((x for x in ents if str(x.get("code", "")).strip() == code), None) or \
            next((x for x in ents if v1.same_form(str(x.get("code", "")), code)), None) or {}
        out[code] = a
    return out

def show(tag, col, ans, take, codes=None):
    for code, a in answers(ans, col).items():
        if codes and code not in codes:
            continue
        e = col["codes"][code]
        ok, why = cr.check(dict(a, code=code), take, list(col["codes"])) if a else (False, "no answer")
        auto = "right" if a.get("status") == "stated" and e["status"] in cr.DEFINED and cr.right_meaning(a.get("meaning", ""), e) else "?"
        say(f"    [{tag}] {code!r:12s} ({e['status']}; gold {e.get('meaning') or (e.get('gt') or [''])[0]!r}) -> "
            f"{a.get('status')} {str(a.get('meaning'))[:70]!r} | quote {str(a.get('quote'))[:60]!r} {a.get('passage')} | auto {auto}")

cache, ctx = {}, {}
say("A. what gemma saw (base prompt, combined bundle, 8 passages / 6,000 characters)")
for p, cn in HALL + READ:
    if p not in cache:
        cache[p] = db.Paper(p, head)
    P = cache[p]
    col = G[(p, cn)]
    k, c = db.tk(cn)
    header = P.header(k, c)
    codes = db.column_codes(P, k, c, col)
    take, used = db.bundle(db.candidates(P, k, c, codes, header, "header-ranked+abbrev"), codes, *cr.BUDGET)
    prompt = cr.prompt_for(P, k, c, col, take)
    same = [x["u"]["uid"] for x in take] == runs[(p, cn)]["bundle"]
    (OUT / f"prompt_{p}_{cn}.txt").write_text(prompt, encoding="utf-8")
    ctx[(p, cn)] = (P, col, take, prompt)
    say(f"\n== {p} {cn}  header {header!r}  GT trait {col.get('traits_gt')}  bundle same as run: {same}")
    say(f"   caption: {cr.caption_of(P, k)[:150]!r}")
    say(f"   gold note: {col.get('note', '')[:140]!r}")
    gq = {code: e.get("quotes") or [] for code, e in col["codes"].items()}
    for i, x in enumerate(take, 1):
        kt = db.key(x["text"])
        has_gold = sorted({code for code, qs in gq.items() for q in qs if db.key(q) in kt})
        used_by = sorted({code for code in col["codes"] if SC.get((p, cn, code), {}).get("a_quote")
                          and db.key(SC[(p, cn, code)]["a_quote"]) in kt})
        say(f"   P{i} ({cr.where(x['u'])}, {x['u']['uid']}, {len(x['text'])} ch) gold for {has_gold or '-'}; gemma quoted it for "
            f"{used_by or '-'}: {x['text'][:160]!r}")
    if (p, cn) in HALL:
        words = [w for w in re.findall(r"[A-Za-z]{5,}", re.sub(r"\([^)]*\)", " ", header or "")) ]
        hits = [u for u in P.units if any(w.lower() in u["flat"].lower() for w in words)]
        inb = {x["u"]["uid"] for x in take}
        say(f"   the column's own words {words}: printed in {len(hits)} units; in the bundle: "
            f"{sorted(u['uid'] for u in hits if u['uid'] in inb)}")
        for u in hits[:12]:
            fl = u["flat"]
            i = min([fl.lower().find(w.lower()) for w in words if w.lower() in fl.lower()])
            say(f"      {u['uid']} {u['structure']}: {fl[max(0, i - 80):i + 220]!r}")
    if p == "Fiedler2021":
        g = P.grids[k]
        say("   table t7 header row(s): " + " | ".join(f"c{cc}={P.header(k, cc)!r}" for cc in range(min(g.ncols, 8))))

say("\n\nB. gemma4:e4b-it-qat probes (base prompt and schema, temperature 0)")
for p, cn in HALL + READ:
    P, col, take, prompt = ctx[(p, cn)]
    say(f"\n== {p} {cn}")
    ans, s = chat(v1.GEMMA, prompt)
    show("B0 same prompt", col, ans, take)
    if (p, cn) in READ:
        miss = [code for code in col["codes"] if (p, cn, code) in SC and SC[(p, cn, code)]["status"] in cr.DEFINED
                and SC[(p, cn, code)]["raw"] != "right"]
        gq = [q for code in miss for q in col["codes"][code].get("quotes") or []]
        tg = [x for x in take if any(db.key(q) in db.key(x["text"]) for q in gq)]
        pr = cr.prompt_for(P, *db.tk(cn), col, tg)
        (OUT / f"prompt_goldonly_{p}_{cn}.txt").write_text(pr, encoding="utf-8")
        ans, s = chat(v1.GEMMA, pr)
        say(f"   B1 only the {len(tg)} passage(s) with the gold evidence of {miss}:")
        show("B1 gold only", col, ans, tg, miss)
    else:
        bad = {SC[(p, cn, code)].get("a_passage") for code in col["codes"] if SC.get((p, cn, code), {}).get("outcome") == "hallucination"
               or (SC.get((p, cn, code), {}).get("a_status") == "stated")}
        drop = {int(m.group(1)) for b in bad if b for m in [re.fullmatch(r"[Pp]?(\d+)", b.strip())] if m}
        tk = [x for i, x in enumerate(take, 1) if i not in drop]
        pr = cr.prompt_for(P, *db.tk(cn), col, tk)
        ans, s = chat(v1.GEMMA, pr)
        say(f"   B2 the passage(s) gemma quoted removed {sorted(drop)}:")
        show("B2 decoy removed", col, ans, tk)
v1.unload(v1.GEMMA)

say("\n\nC. nimble:9b-q4-gpu, the same full prompts (capacity probe)")
for p, cn in HALL + READ:
    P, col, take, prompt = ctx[(p, cn)]
    say(f"\n== {p} {cn}")
    try:
        ans, s = chat(v1.NIMBLE, prompt)
        if "_raw" in ans:
            say(f"    not JSON: {ans['_raw'][:200]!r}")
        else:
            show(f"C nimble {s}s", col, ans, take)
    except Exception as ex:
        say(f"    error {ex}")
v1.unload(v1.NIMBLE)
(OUT / "DIAG.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("->", OUT / "DIAG.txt")
