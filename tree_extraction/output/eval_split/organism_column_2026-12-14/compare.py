"""Per-paper F1 of the organism-filter rerun against the 12-11 Bonsai run on the same papers (scratch)."""
import json
from pathlib import Path

O = Path.home() / "model_tests/orgfilter"


def f1(r):
    p = r["tp"] / (r["tp"] + r["fp"]) if r["tp"] + r["fp"] else 0
    q = r["tp"] / (r["tp"] + r["fn"]) if r["tp"] + r["fn"] else 0
    return 2 * p * q / (p + q) if p + q else 0


A = {r["paper"]: r for r in json.load(open(O / "score_base.json"))}
B = {r["paper"]: r for r in json.load(open(O / "score_org.json"))}
s = [0.0, 0.0]
for p in sorted(A):
    if p not in B:
        print(f"{p:20s} missing in the rerun")
        continue
    a, b = A[p], B[p]
    s[0] += f1(a)
    s[1] += f1(b)
    print(f"{p:20s} {f1(a):.3f} -> {f1(b):.3f} {f1(b) - f1(a):+.3f}  TP {a['tp']}->{b['tp']} "
          f"FN {a['fn']}->{b['fn']} FP {a['fp']}->{b['fp']}")
n = len([p for p in A if p in B])
print(f"mean on {n} {s[0] / n:.4f} -> {s[1] / n:.4f} ; over 80: {(s[1] - s[0]) / 80:+.4f}")
