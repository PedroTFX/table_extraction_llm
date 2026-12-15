"""Scratch 2026-12-14: tags with nimble-picked organism options (root_orgq) against the 12-11 Bonsai run's tags.

For every table whose tags differ, both tag sets go through the v4 organism step's own decision (organism_tree.
decide_table: a cells-only question per species-tagged column, as in the pipeline), so the table's species column is
the one the later stages would use. Reports per table: the organism pick, species-tagged columns, other tag changes,
v4's outcome, and the species values the table would give (distinct cells), gained and lost.
    python compare_orgq.py <base tags dir> <new tags dir> <out prefix>        (nimble, one request at a time)"""
import collections
import json
import sys
from pathlib import Path

import column_tree as ct
import decoder as v1
import full_run as fr
import full_run_v24 as frv
import organism_tree as ot

base_dir, new_dir, out = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
head = frv.head_runs()
client = ct.DecisionClient(v1.NIMBLE, 1)


def fields_of(tag):
    return {h: v[0] for h, v in (tag or {}).get("fields", {}).items()}


def species_values(t, fields, org, ctx):
    """v4's decision as in organism_tree.run, then the species of every record."""
    if not t.records:
        return "no records", None, set()
    if not any(fields.get(c.name) in fr.TRAITS for c in t.columns):
        return "no trait columns", None, set()
    if not any(fields.get(c.name) == "verbatimIdentification" for c in t.columns):
        return "no species-tagged column", None, set()
    dec = ot.decide_table(client, t, fields, ctx)
    vals = {ot.species_from(dec, r) for r in t.records} - {"", None}
    return dec["outcome"], dec, vals


rows, lines = [], []
papers = sorted(p.stem for p in new_dir.glob("*.json"))
for p in papers:
    bf = base_dir / f"{p}.json"
    if not bf.exists():
        continue
    base, new = json.loads(bf.read_text(encoding="utf-8")), json.loads((new_dir / f"{p}.json").read_text(encoding="utf-8"))
    for t, ctx in frv.tables_of(p, head):
        k = str(t.table_index)
        b, n = base.get(k), new.get(k)
        if b is None or n is None:
            continue
        fb, fn = fields_of(b), fields_of(n)
        changed = {h: (fb.get(h), fn.get(h)) for h in set(fb) | set(fn) if fb.get(h) != fn.get(h)}
        if b.get("organism") == n.get("organism") and not changed:
            continue
        ob, db, vb = species_values(t, fb, b.get("organism"), ctx)
        on, dn, vn = species_values(t, fn, n.get("organism"), ctx)
        r = {"paper": p, "table": t.table_index, "org_base": b.get("organism"), "org_new": n.get("organism"),
             "changed": {str(h): v for h, v in changed.items()},
             "vi_base": sorted(str(h) for h, f in fb.items() if f == "verbatimIdentification"),
             "vi_new": sorted(str(h) for h, f in fn.items() if f == "verbatimIdentification"),
             "v4_base": [ob, (db or {}).get("organism")], "v4_new": [on, (dn or {}).get("organism")],
             "n_species_base": len(vb), "n_species_new": len(vn),
             "gained": sorted(vn - vb)[:12], "lost": sorted(vb - vn)[:12],
             "n_gained": len(vn - vb), "n_lost": len(vb - vn)}
        rows.append(r)
        lines.append(f"{p} t{t.table_index}: organism {r['org_base']!r} -> {r['org_new']!r}; species-tagged "
                     f"{r['vi_base']} -> {r['vi_new']}\n    v4: {r['v4_base']} -> {r['v4_new']}; species values "
                     f"{len(vb)} -> {len(vn)} (+{r['n_gained']} -{r['n_lost']})"
                     + (f"\n    gained: {r['gained']}" if r["gained"] else "")
                     + (f"\n    lost: {r['lost']}" if r["lost"] else "")
                     + "".join(f"\n    tag {h[:40]!r}: {a} -> {c}" for h, (a, c) in list(r["changed"].items())[:12]))
        print(lines[-1], flush=True)
Path(out + ".json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
c = collections.Counter()
for r in rows:
    c["tables changed"] += 1
    c["organism pick changed"] += r["org_base"] != r["org_new"]
    c["species values change after v4"] += bool(r["n_gained"] or r["n_lost"])
    c["species values gained (sum)"] += r["n_gained"]
    c["species values lost (sum)"] += r["n_lost"]
Path(out + ".txt").write_text("\n".join(f"{v:6d} {k}" for k, v in c.items()) + "\n\n" + "\n".join(lines),
                              encoding="utf-8")
print("\n".join(f"{v:6d} {k}" for k, v in c.items()))
v1.unload(v1.NIMBLE)
