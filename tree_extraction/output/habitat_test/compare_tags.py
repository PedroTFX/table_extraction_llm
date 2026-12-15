"""Habitat test, step 2 (scratch, no model): compare the place-split tags with the Bonsai run's tags of 2026-12-11.
A column counts as changed BY THE SPLIT when its new path goes through the new place node; every other change is run
noise (nimble answers with 6 requests at a time drift a little between runs). Writes the merged tags (baseline + only
the split's changes) for the papers the split changes, to seed the full rerun.
usage: python3 compare_tags.py <baseline root> <test root> <merged root> <out.txt>
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

base, test, merged, out = (Path(a) for a in sys.argv[1:5])
paths = {}
for line in open(test / "paths.jsonl", encoding="utf-8"):
    e = json.loads(line)
    p, _, t = e["seed"].partition("#")
    paths[(p, t)] = e.get("paths") or {}
SPLIT = re.compile(r"named_place|habitat_kind|\bplace\b")
lines, split_rows, noise, reach, changed = [], [], Counter(), Counter(), set()
for nf in sorted((test / "full_run" / "tags").glob("*.json")):
    p = nf.stem
    bf = base / "full_run" / "tags" / f"{p}.json"
    if not bf.exists():
        lines.append(f"{p}: no baseline tags"); continue
    B, N = json.loads(bf.read_text(encoding="utf-8")), json.loads(nf.read_text(encoding="utf-8"))
    M = json.loads(json.dumps(B))
    sig_path = {}
    for t, tab in N.items():                         # tables sharing a header signature share one call's paths
        if (p, t) in paths:
            sig_path[tuple(tab.get("fields", {}))] = paths[(p, t)]
    for t, tab in N.items():
        pa = paths.get((p, t)) or sig_path.get(tuple(tab.get("fields", {}))) or {}
        bt = (B.get(t) or {}).get("fields", {})
        for h, v in (tab.get("fields") or {}).items():
            nfld = (v or ["none"])[0]
            bfld = (bt.get(h) or ["none"])[0]
            path = str(pa.get(h, ""))
            via = bool(SPLIT.search(path))
            if via:
                reach["habitat_kind" if "habitat_kind" in path else "named_place" if "named_place" in path else "?"] += 1
            if nfld == bfld:
                continue
            if via:
                split_rows.append(f"{p:20s} t{t:>3s} '{h[:40]}': {bfld} -> {nfld}   path {path[-160:]}")
                M.setdefault(t, {"fields": {}, "organism": None, "tags": {}})["fields"][h] = v
                changed.add(p)
            else:
                noise[(bfld, nfld)] += 1
    if p in changed:
        d = merged / "full_run" / "tags"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{p}.json").write_text(json.dumps(M, indent=1, ensure_ascii=False), encoding="utf-8")
lines.append("columns whose new path reaches the place split: " + str(dict(reach)))
lines.append(f"\nCHANGED BY THE SPLIT ({len(split_rows)} columns, {len(changed)} papers): {sorted(changed)}")
lines += split_rows
lines.append(f"\nOTHER CHANGES (run noise, not applied): {sum(noise.values())} columns")
lines += [f"  {a} -> {b}: {n}" for (a, b), n in noise.most_common(15)]
out.write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
