"""accounting.py — 2026-12-11 scratch: the exact, exclusive split of (1 - mean F1) for the traced gemma run.
Every missed GT row has exactly one stage (the first that lost it); spurious rows (in-scope FP) are their own block.
Per paper, 1 - F1 = (FN + FP) / (2TP + FN + FP), so a missed row costs 1/(2TP+FN+FP) of its paper and each paper is 1/n
of the mean: the blocks sum to 1 - mean F1 exactly.
usage: python3 accounting.py <trace.json> <score.json> <out.txt> [papers to leave out]
"""
import json
import re
import sys
from collections import Counter, defaultdict

src = open("miss_report.py").read()
ns = {"re": re}
exec(src[src.index("PROSE = "):src.index("papers = [p for p")], ns)
stage_of, PROSE = ns["stage_of"], ns["PROSE"]

trace = json.load(open(sys.argv[1]))["papers"]
score = {r["paper"]: r for r in json.load(open(sys.argv[2]))}
out = sys.argv[3]
leave = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else set()

# moves made by hand after reading the cases (FINDINGS.md): the label the rules gave -> the stage that lost the rows
MOVES = [
    # Luo2023: one-species table, no species column by design; the paper's species was never given to its rows
    (lambda p, r: p == "Luo2023" and "no column tagged species" in r["label"], "G. species step: rows without a species"),
    # Weber2023 t5: two-column continuation page, second column lost its name and was tagged none: no trait column
    (lambda p, r: p == "Weber2023" and "in the plan, no row at all" in r["label"], "D. table layout (MinerU / head reader)"),
]
REVIEWER = {   # stage letter -> the reviewer's five kinds (+ scope)
    "A0": "0 scope: prose papers (prose step, not traced here)", "A": "0 scope: value or species only in the text",
    "D": "1 read / extract", "G": "1 read / extract", "H": "1 read / extract",
    "E": "2 role / relevance decision", "F": "2 role / relevance decision",
    "J": "3 decoding / value transformation", "K": "3 decoding / value transformation",
    "M": "3 decoding / value transformation", "N": "3 decoding / value transformation",
    "B": "4 source vs GT representation", "C": "4 source vs GT representation",
    "L": "4 source vs GT representation",
    "I": "5 trait identity / remapping (naming and scorer)",
}

papers = [p for p in trace if p not in leave and "rows" in trace[p] and p in score]
n = len(papers)
stage_loss, stage_rows, mean_f1, fp_loss = Counter(), Counter(), 0.0, 0.0
moved = Counter()
for p in papers:
    s = score[p]
    den = 2 * s["tp"] + s["fn"] + s["fp"]
    mean_f1 += (2 * s["tp"] / den if den else 0) / n
    fp_loss += (s["fp"] / den if den else 0) / n
    for r in trace[p]["rows"]:
        st = "A0. prose papers (prose step, not traced here)" if p in PROSE else stage_of(r["label"])
        for test, new in MOVES:
            if test(p, r):
                moved[(p, st[:2].strip(". "), new[:1])] += 1
                st = new
        stage_loss[st] += 1 / den / n
        stage_rows[st] += 1
total = sum(stage_loss.values()) + fp_loss
L = [f"Exact accounting of the loss to the mean F1, gemma end-to-end run (2026-12-11), tables only, {n} tuning papers"
     f"{' without ' + ', '.join(sorted(leave)) if leave else ''}, repeatable scorer.",
     f"mean F1 {mean_f1:.4f}; 1 - mean F1 = {1 - mean_f1:.4f}; sum of the blocks below = {total:.4f} "
     f"(difference {abs(1 - mean_f1 - total):.1e}).",
     "Each missed GT row has exactly one stage (the first that lost it), so the stages do not overlap.",
     "Moves by hand after reading the cases: " + "; ".join(f"{p} {a}->{b} {c} rows" for (p, a, b), c in moved.items()), "",
     f"{'stage (exclusive)':66s} {'rows':>7} {'loss':>8} {'share':>6}"]
for st in sorted(stage_loss):
    L.append(f"{st:66s} {stage_rows[st]:>7,} {stage_loss[st]:>8.4f} {stage_loss[st] / (1 - mean_f1):>6.1%}")
L.append(f"{'spurious rows (in-scope FP), not split by stage':66s} {'':>7} {fp_loss:>8.4f} {fp_loss / (1 - mean_f1):>6.1%}")
L.append(f"{'total':66s} {sum(stage_rows.values()):>7,} {total:>8.4f}")
rv = Counter()
for st, v in stage_loss.items():
    key = st.split(".")[0]
    rv[REVIEWER.get(key, "?")] += v
rv["6 spurious rows (in-scope FP)"] += fp_loss
L += ["", "THE REVIEWER'S FIVE KINDS (each stage in one kind; scope and FP apart)", ""]
for k in sorted(rv):
    L.append(f"  {k:55s} {rv[k]:.4f}  {rv[k] / (1 - mean_f1):.1%}")
fl = sum(v for s, v in stage_loss.items() if s.startswith("F."))
el = sum(v for s, v in stage_loss.items() if s.startswith("E."))
L += ["", "Notes on numbers given earlier:",
      f"- 'column tags' = stage F ({fl:.4f}); 'decisions' = F + E, later layers dropping a tagged column ({fl + el:.4f}).",
      "  (Given earlier as 0.034 / 0.041, before Viza's Body Length moved from F to C.) 'decisions ~0.045' (chat) also",
      "  counted the yes-no layer (0.0020) and nimble's decoder choices (~0.0048): those rows are inside stage J here,",
      "  so that figure double-counted them.",
      "- 'decoding 0.027' = J + K. The yes-no layer is inside J; 'wording 0.010' of decoded entries is inside L.",
      "- 'other ~0.010' in FINDINGS.md = M + N (N includes 'fewer copies than the GT')."]
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
