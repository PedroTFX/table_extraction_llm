"""Scratch 2026-12-14: upper bound of rows each changed table can write (records with a species x trait cells), base vs
new tags, no model. Uses ORGQ_COMPARE.json for v4's species column."""
import json
import full_run_v24 as frv
TR = {"measurementType", "measurementValue"}
O = "/home/ptrindade/model_tests/orgfilter/"
B = "/home/ptrindade/model_tests/e2e_pc3/root_bonsai/full_run/tags/"
rows = json.load(open(O + "ORGQ_COMPARE.json"))
head = frv.head_runs()
tabs = {}
for p in sorted({r["paper"] for r in rows}):
    for t, ctx in frv.tables_of(p, head):
        tabs[(p, t.table_index)] = t
def cells(t, fields, sp_col):
    tr = [c.name for c in t.columns if fields.get(c.name) in TR]
    n = 0
    for rec in t.records:
        if sp_col and not str(rec.get(sp_col) or "").strip():
            continue
        n += sum(1 for c in tr if str(rec.get(c) or "").strip())
    return n, len(tr)
tot = {"leak": 0, "removed": 0}
for r in rows:
    t = tabs[(r["paper"], r["table"])]
    nb = {h: v[0] for h, v in json.load(open(B + r["paper"] + ".json"))[str(r["table"])]["fields"].items()}
    nn = {h: v[0] for h, v in json.load(open(O + "root_orgq/full_run/tags/" + r["paper"] + ".json"))[str(r["table"])]["fields"].items()}
    cb, kb = cells(t, nb, r["v4_base"][1]); cn, kn = cells(t, nn, r["v4_new"][1])
    trait_change = {h for h in set(nb) | set(nn) if (nb.get(h) in TR) != (nn.get(h) in TR)}
    sp = "species changes" if (r["n_gained"] or r["n_lost"]) else ""
    if sp or trait_change:
        print(f"{r['paper']:18s} t{r['table']:<3} {sp:16s} species col {r['v4_base'][1]!s:14.14} -> {r['v4_new'][1]!s:14.14} "
              f"trait cols {kb}->{kn} cells {cb}->{cn} | trait tag flips: {sorted(trait_change)[:4]}")
