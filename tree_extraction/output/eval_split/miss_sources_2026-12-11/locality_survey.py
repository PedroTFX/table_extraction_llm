"""Locality survey (scratch, no model). For every tuning paper: which columns the column tree tagged verbatimLocality
(v24 tags of the Bonsai run of 2026-12-11), the values the run wrote into verbatimLocality, and where the GT keeps
those values: in its own verbatimLocality, or as a measurementValue (under which measurementType).
usage (remote, from tree_extraction/src/v24): python locality_survey.py <run_root> <out.txt> skip1,skip2
"""
import contextlib, csv, io, json, os, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, os.getcwd())
import _paths  # noqa
import evaluate as ev
from mineru_extract import classify_folder

root, out_path = Path(sys.argv[1]), Path(sys.argv[2])
skip = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set()
norm = lambda s: " ".join(str(s or "").lower().split())
lines, tot = [], Counter()
for pdir in sorted(p for p in (root / "two_step").iterdir() if p.is_dir()):
    p = pdir.name
    if p in skip or not (pdir / f"{p}.csv").exists():
        continue
    try:
        _, gt, _ = classify_folder(_paths.PAPERS / p)
    except Exception:
        continue
    if not gt:
        continue
    with contextlib.redirect_stdout(io.StringIO()):
        G = ev.load_xlsx(str(gt))
    gt_loc = Counter(norm(r.get("verbatimLocality")) for r in G if norm(r.get("verbatimLocality")))
    gt_val = defaultdict(Counter)
    for r in G:
        gt_val[norm(r.get("measurementValue"))][r.get("measurementType")] += 1
    tagf = root / "full_run_v24" / "tags" / f"{p}.json"
    tagged = []
    if tagf.exists():
        for ti, t in json.loads(tagf.read_text(encoding="utf-8")).items():
            for h, v in (t.get("fields") or {}).items():
                if v and v[0] == "verbatimLocality":
                    tagged.append(f"t{ti} '{h[:40]}' {v[1]:.2f}")
    R = list(csv.DictReader(open(pdir / f"{p}.csv", encoding="utf-8")))
    run_loc = Counter(norm(r.get("verbatimLocality")) for r in R if norm(r.get("verbatimLocality")))
    if not tagged and not run_loc and not gt_loc:
        continue
    in_loc = [v for v in run_loc if v in gt_loc]
    as_trait = Counter()
    for v in run_loc:
        if v not in gt_loc and v in gt_val:
            for mt, n in gt_val[v].items():
                as_trait[mt] += 1
    neither = [v for v in run_loc if v not in gt_loc and v not in gt_val]
    kind = ("GT locality" if in_loc and not as_trait else "GT trait" if as_trait and not in_loc else
            "both" if in_loc and as_trait else "GT has neither" if run_loc else "-")
    tot[kind] += 1
    lines.append(f"{p:22s} {kind:15s} run loc values {len(run_loc):4d} ({sum(run_loc.values())} rows); "
                 f"GT loc values {len(gt_loc):4d}; in GT loc {len(in_loc)}; as GT trait {dict(as_trait.most_common(3))}; "
                 f"neither {len(neither)}")
    lines.append(f"    tagged: {'; '.join(tagged[:6]) or '-'}")
    lines.append(f"    run e.g. {[v[:30] for v, _ in run_loc.most_common(5)]}  GT loc e.g. {[v[:30] for v, _ in gt_loc.most_common(4)]}")
lines.append("papers by where the GT keeps the run's locality values: " + str(dict(tot)))
out_path.write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
