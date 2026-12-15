"""joint_accounting.py — 2026-12-11 scratch: misses and spurious rows in one exclusive split of (1 - mean F1).
A wrong value costs F1 twice: the missed GT row (stage from the miss trace) and the run's row with the other value
(an in-scope spurious row, its 'twin', given the same stage by fp_trace.py). Spurious rows with no missed GT row behind
them (species or values the GT does not have, extra copies, non-taxa read as species) are their own blocks.
usage: python3 joint_accounting.py <ACCOUNTING-style trace.json> <score.json> <FP json> <out.txt> [leave]
"""
import json
import re
import sys
from collections import Counter

src = open("miss_report.py").read()
ns = {"re": re}
exec(src[src.index("PROSE = "):src.index("papers = [p for p")], ns)
stage_of, PROSE = ns["stage_of"], ns["PROSE"]
acc = open("accounting.py").read()
ns2 = {"re": re}
exec(acc[acc.index("MOVES = ["):acc.rindex("papers = [p for p")], ns2)
MOVES, REVIEWER = ns2["MOVES"], ns2["REVIEWER"]

trace = json.load(open(sys.argv[1]))["papers"]
score = {r["paper"]: r for r in json.load(open(sys.argv[2]))}
fp = json.load(open(sys.argv[3]))
out = sys.argv[4]
leave = set(sys.argv[5].split(",")) if len(sys.argv) > 5 else set()
papers = [p for p in trace if p not in leave and "rows" in trace[p] and p in score]
n = len(papers)

fn_loss, mean_f1 = Counter(), 0.0
for p in papers:
    s = score[p]
    den = 2 * s["tp"] + s["fn"] + s["fp"]
    mean_f1 += (2 * s["tp"] / den if den else 0) / n
    for r in trace[p]["rows"]:
        st = "A0. prose papers (prose step, not traced here)" if p in PROSE else stage_of(r["label"])
        for test, new in MOVES:
            if test(p, r):
                st = new
        fn_loss[st[:2].strip(". ")] += 1 / den / n

fp_loss = Counter()
FP_ONLY = {"gt_species": "FP-only: species the GT does not have for the trait (GT coverage, higher-taxon rows, "
                         "name variants)",
           "extra_val": "FP-only: more values than the GT for a species + trait (SD / ratio rows, list parts, marks)",
           "copies": "FP-only: more copies of a value than the GT",
           "not_taxon": "FP-only: rows read as species that are no taxon"}
for cause, v in fp["loss"].items():
    fam = cause.split(":")[0]
    if fam == "value":
        st = cause.split("-> ")[-1]
        fp_loss[st[:2].strip(". ")] += v
    else:
        fp_loss[FP_ONLY[fam]] += v

NAMES = {}
for s in list(fn_loss) + [k for k in fp_loss if len(k) <= 2]:
    pass
LBL = {"A0": "prose papers (prose step, not traced here)", "A": "value or species only in the text",
       "B": "GT value or name not printed as the GT has it", "C": "table shape the GT folds (category columns, matrices)",
       "D": "table layout (MinerU / head reader)", "E": "decisions: kind / relevance / later layers",
       "F": "decisions: column tags", "G": "species step: rows without a species", "H": "species names differ",
       "I": "trait name differs, values right (naming / scorer pairing)", "J": "decoding: codes left as codes",
       "K": "decoding: wrong meaning", "L": "same meaning, other form (wording, marks, lists)",
       "M": "other numbers", "N": "other values"}
total = sum(fn_loss.values()) + sum(fp_loss.values())
L = [f"Joint exclusive accounting, gemma end-to-end run (2026-12-11), tables only, {n} papers"
     f"{' without ' + ', '.join(sorted(leave)) if leave else ''}: misses and spurious rows together.",
     f"1 - mean F1 = {1 - mean_f1:.4f}; sum below = {total:.4f}.", "",
     f"{'stage':66s} {'misses':>7} {'spurious':>9} {'total':>7} {'share':>6}"]
rv = Counter()
for k in sorted(set(fn_loss) | {k for k in fp_loss if k in LBL}):
    a, b = fn_loss.get(k, 0), fp_loss.get(k, 0)
    L.append(f"{k + '. ' + LBL[k]:66s} {a:>7.4f} {b:>9.4f} {a + b:>7.4f} {(a + b) / (1 - mean_f1):>6.1%}")
    rv[REVIEWER.get(k, "?")] += a + b
for k, v in sorted(((k, v) for k, v in fp_loss.items() if k not in LBL), key=lambda z: -z[1]):
    L.append(f"{k:66s} {'':>7} {v:>9.4f} {v:>7.4f} {v / (1 - mean_f1):>6.1%}")
    rv["6 spurious rows with no missed GT row behind them"] += v
L.append(f"{'total':66s} {sum(fn_loss.values()):>7.4f} {sum(fp_loss.values()):>9.4f} {total:>7.4f}")
L += ["", "THE REVIEWER'S KINDS, misses and their spurious twins together", ""]
for k in sorted(rv):
    L.append(f"  {k:55s} {rv[k]:.4f}  {rv[k] / (1 - mean_f1):.1%}")
L += ["", f"Spurious rows put in scope by the scorer's trait renames: loss {sum(fp['renamed_loss'].values()):.4f} "
      "(the rename turns a run row outside the GT's traits into an in-scope spurious row; many renames are right, "
      "the value then is not)."]
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
