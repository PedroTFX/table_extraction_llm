"""Merge the organism-filter tags (scratch, 2026-12-14): the 12-11 Bonsai run's tags, with only the tables whose
questions the change alters (changed_tables.json) taken from the new tag run. Every other table asks nimble the
same questions, so its differences are run noise; they are listed as such, not applied. Writes
root_merged/full_run/tags/<paper>.json for the papers whose merged tags differ, and MERGE.txt."""
import json
from pathlib import Path

M = Path.home() / "model_tests"
O = M / "orgfilter"
S = json.load(open(O / "set.json"))
BASE = M / "e2e_pc3/root_bonsai/full_run/tags"
NEW = O / "root_tags/full_run/tags"
OUT = O / "root_merged/full_run/tags"
OUT.mkdir(parents=True, exist_ok=True)
fam_cols = {p: {c.split(" ", 1)[1] for c in v} for p, v in S["famgen"].items()}
lines, n_noise, fam_moves = [], 0, []
for p in S["set"]:
    if not (BASE / f"{p}.json").exists() or not (NEW / f"{p}.json").exists():
        lines.append(f"{p}: tags missing (base {(BASE / f'{p}.json').exists()}, new {(NEW / f'{p}.json').exists()})")
        continue
    b, n = json.load(open(BASE / f"{p}.json")), json.load(open(NEW / f"{p}.json"))
    ch = {str(i) for i in S["changed"].get(p, [])}
    m = dict(b)
    for k in ch:
        if k in n:
            m[k] = n[k]
    for k in sorted(set(b) | set(n), key=int):
        bt, nt = b.get(k) or {}, n.get(k) or {}
        bf, nf = bt.get("fields", {}), nt.get("fields", {})
        g = lambda d, h: (d.get(h) or ["-"])[0]
        diffs = [(h, g(bf, h), g(nf, h)) for h in sorted(set(bf) | set(nf)) if g(bf, h) != g(nf, h)]
        if bt.get("organism") == nt.get("organism") and not diffs:
            continue
        kind = "CHANGED" if k in ch else "noise"
        n_noise += kind == "noise"
        for h, x, y in diffs:
            if str(h)[:30] in fam_cols.get(p, ()):
                fam_moves.append(f"{p} t{k} [{kind}] family/genus column {str(h)[:30]!r}: {x} -> {y}")
        lines.append(f"{p} t{k} [{kind}] organism {bt.get('organism')!r} -> {nt.get('organism')!r}; "
                     + "; ".join(f"{str(h)[:30]!r}: {x} -> {y}" for h, x, y in diffs[:10]))
    if m != b:
        (OUT / f"{p}.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
        lines.append(f"  -> {p}: merged tags differ from the 12-11 run, rerun")
lines += ["", f"noise tables (same questions, other answer, not applied): {n_noise}",
          "family/genus columns whose tag moved:"] + (fam_moves or ["  none"])
(O / "MERGE.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
