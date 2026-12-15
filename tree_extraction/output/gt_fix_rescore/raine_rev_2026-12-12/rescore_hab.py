"""Score Raine2018 of the 12-11 Bonsai run and of the place-split rerun against the repo GT and the revised GT
(scratch, no model)."""
import contextlib, io, os, re, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.getcwd())
import _paths  # noqa
import evaluate as ev
from mineru_extract import classify_folder
ev.ASSESS_MISS_SEVERITY = False
_, gt_old, _ = classify_folder(_paths.PAPERS / "Raine2018")
gt_new = Path.home() / "model_tests/raine_gt/Raine2018_rev.xlsx"
M = Path.home() / "model_tests"
runs = {"bonsai_12-11": M / "e2e_pc3/root_bonsai/two_step", "place_split": M / "habitat/root_hab/two_step"}
for name, root in runs.items():
    for lab, gt in (("old", gt_old), ("new", gt_new)):
        with tempfile.TemporaryDirectory() as t:
            cp = Path(t) / "Raine2018.csv"
            shutil.copy(root / "Raine2018/Raine2018.csv", cp)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                ev.evaluate(str(cp), str(gt), ev.DEFAULT_KEY, False, semantic=True, use_llm=False)
            s = buf.getvalue()
            g = lambda k: int((re.search(k + r"\s*:\s*(\d+)", s) or [0, 0])[1])
            tp, fn, fp = g(r"matched \(TP\)"), g(r"missed \(FN\)"), g(r"spurious, in scope")
            p = tp / (tp + fp) if tp + fp else 0
            r = tp / (tp + fn) if tp + fn else 0
            f1 = 2 * p * r / (p + r) if p + r else 0
            print(f"{name:13s} {lab} GT  TP {tp:5d} FN {fn:5d} FP {fp:5d}  P {p:.3f} R {r:.3f} F1 {f1:.3f}", flush=True)
            (M / f"raine_gt/hab_{name}_{lab}.txt").write_text(s, encoding="utf-8")
print("done")
