"""Vidal2023 with S2: can gemma read Tables S3/S4 when they are what it is given? (no retrieval)
  trait rows only  the trait's own rows (its first row, then the rows without a trait name)
  whole table      every row of Table S3 (ants, t11 columns) or S4 (bees, t12 columns)
Base prompt and schema, check v3, gemma4:e4b, temperature 0. Prints only; writes nothing."""
import copy
import column_reader as cr
import column_reader3 as c3
import decode_bench as db
import decoder as v1
import full_run_v24 as fr

src = open("/home/ptrindade/vidal_retest.py", encoding="utf-8").read()
a0 = src.index("NEW = {") + 6
NEW = eval(src[a0: src.index("\n}\n", a0) + 2])
head = fr.head_runs()
G = {(c["paper"], c["column"]): c for c in db.gold()}
P = db.Paper("Vidal2023", head)
rows = {t: [u for u in P.units if u["table"] == t and u["structure"] != "head cell"] for t in (16, 17)}
for cn, codes in NEW.items():
    col = copy.deepcopy(G[("Vidal2023", cn)])
    for code, (m, q) in codes.items():
        col["codes"][code].update(status="defined", meaning=m, quotes=[q])
    k, c = db.tk(cn)
    rs = rows[16 if cn.startswith("t11") else 17]
    i0 = min(i for i, u in enumerate(rs) if any(db.key(q) in u["key"] for m, q in codes.values()))
    blk = [rs[i0]]
    for u in rs[i0 + 1:]:
        if u["flat"].lstrip().startswith("("):
            blk.append(u)
        else:
            break
    for tag, units in (("trait rows only", blk), ("whole table", rs)):
        take = [{"text": u["flat"], "u": u} for u in units]
        ans, usage = cr.chat(cr.prompt_for(P, k, c, col, take))
        ents = [x for x in (ans or {}).get("codes", []) if isinstance(x, dict)]
        res = []
        for code in codes:
            a = next((x for x in ents if v1.same_form(str(x.get("code", "")), code)), {})
            ok, why = c3.check_v3(a, take, list(col["codes"])) if a else (False, "no answer")
            mark = "accepted" if ok else "refused"
            res.append(f"{code}={str(a.get('meaning'))[:24]!r} {mark}")
        print(f"{cn:7s} {P.header(k, c)!r:16s} {tag:16s} ({len(take):2d} rows): " + "; ".join(res), flush=True)
    if cn == "t11c8":
        print("        trait rows given:", [u["flat"][:60] for u in blk], flush=True)
v1.unload(v1.GEMMA)
