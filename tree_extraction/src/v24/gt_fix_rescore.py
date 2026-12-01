"""Re-score existing predictions against the GT before and after the 2026-12-01 GT fixes (code only, no model).

The repeatable scorer (evaluate with use_llm=False, miss-severity off), the same as det_score in full_run_v18.
The old GT of each paper is read from git at OLD_REF (the commit before the fixes); the new GT is the working tree.
Only papers whose GT file differs between the two are re-scored twice; the others score the same either way.

usage (on the remote, from tree_extraction/src/v24):
  ../../../.venv/bin/python -u gt_fix_rescore.py <old_ref> <run_dir> [<run_dir> ...]
  e.g. ../../../.venv/bin/python -u gt_fix_rescore.py 5398e084 full_run_v18
Writes <OUTPUT>/gt_fix_rescore/RESCORE_<run_dir>.txt with the totals, the split groups and every changed paper.
"""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import _paths  # noqa: F401  (puts source/ on the path)
import evaluate as ev
from mineru_extract import classify_folder

ev.ASSESS_MISS_SEVERITY = False
REPO = _paths.REPO
OUT = _paths.OUTPUT / "gt_fix_rescore"


def score(pred, gt):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ev.evaluate(str(pred), str(gt), ev.DEFAULT_KEY, False, semantic=True, use_llm=False)
    t = buf.getvalue()
    g = lambda lab: int((re.search(lab + r"\s*:\s*(\d+)", t) or [0, 0])[1])
    return {"tp": g(r"matched \(TP\)"), "fn": g(r"missed \(FN\)"), "fp": g(r"spurious, in scope")}


def f1(d):
    p = d["tp"] / (d["tp"] + d["fp"]) if d["tp"] + d["fp"] else 0.0
    r = d["tp"] / (d["tp"] + d["fn"]) if d["tp"] + d["fn"] else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def old_gt(ref, gt_path, tmp):
    rel = gt_path.resolve().relative_to(REPO.resolve()).as_posix()
    blob = subprocess.run(["git", "-C", str(REPO), "show", f"{ref}:{rel}"], capture_output=True)
    if blob.returncode:
        return None
    f = Path(tmp) / gt_path.name
    f.write_bytes(blob.stdout)
    return f


def groups():
    """paper -> split group (v15 split: tuning = dev + held_a, held_b), when the split file is there."""
    f = _paths.OUTPUT / "eval_split" / "split_v15.json"
    return json.loads(f.read_text(encoding="utf-8"))["assign"] if f.exists() else {}


def main(ref, runs):
    OUT.mkdir(parents=True, exist_ok=True)
    grp = groups()
    for run in runs:
        root = next((r for r in (Path(run), _paths.OUTPUT / run, _paths.SUB / run) if (r / "Vidal2023").is_dir()), None)
        if root is None:
            print(f"no prediction folder found for {run}"); continue
        run = Path(run).name
        rows = []
        with tempfile.TemporaryDirectory() as tmp:
            for pdir in sorted(p for p in _paths.PAPERS.iterdir() if p.is_dir()):
                p = pdir.name
                pred = root / p / f"{p}.csv"
                if not pred.exists():
                    continue
                try:
                    _, gt, _ = classify_folder(pdir)
                except Exception:
                    continue
                if not gt:
                    continue
                new = score(pred, gt)
                og = old_gt(ref, Path(gt), tmp)
                if og is None:
                    old = new
                elif og.read_bytes() == Path(gt).read_bytes():
                    old = new
                else:
                    old = score(pred, og)
                rows.append((p, old, new))
                if grp.get(p) != "held_b":
                    print(f"{p:24s} {f1(old):.3f} -> {f1(new):.3f}", flush=True)
        L = [f"GT fix re-score, {run}, old GT = git {ref}, new GT = working tree; repeatable scorer (use_llm=False)"]

        def block(name, rs):
            if not rs:
                return
            a = {k: sum(r[1][k] for r in rs) for k in ("tp", "fn", "fp")}
            b = {k: sum(r[2][k] for r in rs) for k in ("tp", "fn", "fp")}
            fa, fb = [f1(r[1]) for r in rs], [f1(r[2]) for r in rs]
            L.append(f"{name}: {len(rs)} papers  micro F1 {f1(a):.3f} -> {f1(b):.3f}  mean F1 {sum(fa) / len(fa):.3f} -> "
                     f"{sum(fb) / len(fb):.3f}  TP {a['tp']} -> {b['tp']}  FN {a['fn']} -> {b['fn']}  FP {a['fp']} -> {b['fp']}")

        block("all", rows)
        for gname in ("dev", "held_a", "held_b"):
            block(gname, [r for r in rows if grp.get(r[0]) == gname])
        block("tuning (dev + held_a)", [r for r in rows if grp.get(r[0]) in ("dev", "held_a")])
        L.append("")
        L.append("papers whose score changed (old F1 -> new F1; TP / FN / FP old -> new); held_b papers are counted, not named:")
        L.append(f"  held_b papers changed: {sum(1 for p, a, b in rows if a != b and grp.get(p) == 'held_b')}")
        for p, a, b in sorted(rows, key=lambda r: f1(r[2]) - f1(r[1]), reverse=True):
            if a != b and grp.get(p) != "held_b":
                L.append(f"  {p:24s} {f1(a):.3f} -> {f1(b):.3f}  {f1(b) - f1(a):+.3f}  TP {a['tp']}->{b['tp']}  "
                         f"FN {a['fn']}->{b['fn']}  FP {a['fp']}->{b['fp']}")
        (OUT / f"RESCORE_{run}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
        print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["full_run_v18"])
