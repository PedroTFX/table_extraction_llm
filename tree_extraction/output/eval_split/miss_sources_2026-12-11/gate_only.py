"""Live wide-table gate only (no inventory, no reader): for each paper, which tables with >=5 columns nimble passes.
A paper with no passing table has a byte-identical inventory to the flag-off run, so its output cannot change.
usage (remote, from tree_extraction/src/v24): python gate_only.py out.json paper ...
"""
import json, os, sys
sys.path.insert(0, os.getcwd())
import _paths  # noqa
import legend_inventory as li
import wide_tables

out_path, papers = sys.argv[1], sys.argv[2:]
res = json.load(open(out_path)) if os.path.exists(out_path) else {}
for p in papers:
    if p in res:
        continue
    g = {j: li.ht.grid_from_html(h) for j, h in enumerate(li.hb.html_tables(p))}
    d = wide_tables.gate(p, g)
    res[p] = {str(j): v for j, v in d.items()}
    passed = [j for j, v in d.items() if v.get("pass")]
    print(f"{p:22s} {len(d):3d} wide  pass {passed}", flush=True)
    json.dump(res, open(out_path, "w"), indent=1, default=str)
print("papers with a passing table:", sorted(p for p, d in res.items() if any(v.get("pass") for v in d.values())))
