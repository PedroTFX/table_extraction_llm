"""col_gt.py — scratch 2026-12-15, NO MODEL: how much GT sits behind each table and column a tag test changed.

For every (paper, table) in the given CMP_<name>.json files, and every column whose tag changed there:
  tp      rows of the gemma 12-11 run (re-assembled with provenance by miss_trace.py) that come from that column / table
          and that the scorer matched to a GT row
  rows    all rows of that run from that column / table
  missed  GT rows the trace (trace_gemma.json) found printed in that column / table but missed by the run
The gemma and Bonsai runs of 12-11 have the same tags, so these weights hold for the Bonsai baseline too.

usage (remote, cwd tree_extraction/src/v24, TREE_OUTPUT=~/model_tests/miss_trace/root_gemma, TREE_TABLES=v24):
  python col_gt.py <trace_gemma.json> <out.json> CMP_a.json [CMP_b.json ...]
"""
import contextlib
import io
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import evaluate as ev
from mineru_extract import classify_folder
import full_run_v24 as frv

ev.ASSESS_MISS_SEVERITY = False
TRACE, OUT, CMPS = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
CAP = {}
_match_rows = ev.match_rows


def _cap(gt, pred, kf, decode):
    m, mi, ex = _match_rows(gt, pred, kf, decode)
    if "pred" not in CAP:
        CAP.update(pred=pred, extra=ex)
    return m, mi, ex


ev.match_rows = _cap


def prov(r):
    try:
        v = json.loads(r.get("externalLink") or "null")
    except ValueError:
        return None
    return v if isinstance(v, list) and len(v) >= 3 else None


trace = json.loads(TRACE.read_text(encoding="utf-8"))["papers"]
want = defaultdict(lambda: defaultdict(set))           # paper -> table -> changed headers
for f in CMPS:
    for e in json.loads(Path(f).read_text(encoding="utf-8")):
        want[e["paper"]][e["table"]].update(e.get("changed") or {})
with contextlib.redirect_stdout(io.StringIO()):
    head = frv.head_runs()

res = {}
for p in sorted(want):
    names = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for t, _ctx in frv.tables_of(p, head):
            names[t.table_index] = {c.index: c.name for c in t.columns}
    pred_f = frv.OUT / p / f"{p}.csv"
    _, gt_path, _ = classify_folder(_paths.PAPERS / p)
    CAP.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        ev.evaluate(str(pred_f), str(gt_path), ev.DEFAULT_KEY, False, semantic=True, use_llm=False)
    extra = Counter(tuple(sorted(r.items())) for r in CAP.get("extra", []))
    tp_c, rows_c, tp_t, rows_t = Counter(), Counter(), Counter(), Counter()
    for r in CAP.get("pred", []):
        pv = prov(r)
        if not pv:
            continue
        k, c = pv[0], pv[1]
        key = tuple(sorted(r.items()))
        hit = extra[key] == 0
        if not hit:
            extra[key] -= 1
        h = names.get(k, {}).get(c, f"#{c}")
        rows_c[(k, h)] += 1
        rows_t[k] += 1
        if hit:
            tp_c[(k, h)] += 1
            tp_t[k] += 1
    miss_c, miss_t = Counter(), Counter()
    for row in (trace.get(p) or {}).get("rows", []):
        s = row.get("src")
        if s:
            miss_c[(s[0], names.get(s[0], {}).get(s[1], f"#{s[1]}"))] += 1
            miss_t[s[0]] += 1
    out = {}
    for k, hs in want[p].items():
        out[str(k)] = {"tp": tp_t[k], "rows": rows_t[k], "missed": miss_t[k],
                       "cols": {h: {"tp": tp_c[(k, h)], "rows": rows_c[(k, h)], "missed": miss_c[(k, h)]}
                                for h in sorted(hs)}}
    res[p] = out
    print(p, {k: (v["tp"], v["missed"]) for k, v in out.items()}, flush=True)
OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
print("wrote", OUT)
