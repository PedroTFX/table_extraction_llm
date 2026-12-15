"""miss_report.py — 2026-12-11 scratch: the trace of a run's misses (miss_trace.py) summed by stage.
Loss to the mean F1 is split exactly: per paper 1 - F1 = (FN + FP) / (2TP + FN + FP), so each missed row costs
1 / (2TP + FN + FP) of its paper, and a paper is 1/n of the mean.
usage: python3 miss_report.py <trace.json> <score.json (score_latest output, for FP)> <out.txt> [papers to leave out]
"""
import json
import re
import sys
from collections import Counter, defaultdict

trace = json.load(open(sys.argv[1]))["papers"]
score = {r["paper"]: r for r in json.load(open(sys.argv[2]))}
out = sys.argv[3]
leave = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else set()

PROSE = {"Xu2024", "Xia2022", "Ustjuzhanin2024"}
SP = r"^(species: )?"
STAGE = [   # (label pattern, stage)
    (r"^reach: (value only in the text|species only in the text)", "A. not in the tables (text)"),
    (r"^reach: (value not printed|species not printed|short value)", "B. GT value or name not printed as the GT has it"),
    (r"^reach: value in a table, not in a row", "B. GT value or name not printed as the GT has it"),
    (r"^shape:", "C. table shape the GT folds (category columns, species x category matrices)"),
    (SP + r"(table: not read by the head reader|row: not a record|table: rotated|column: not in the plan)",
     "D. table layout (MinerU / head reader)"),
    (SP + r"(table: built, left out|column: dropped by relevance|column: tagged a trait, untagged)",
     "E. decisions: kind / relevance / later layers dropped it"),
    (SP + r"(table: no column tagged species|table: the species' column not tagged|row: the species' column not tagged|"
          r"column: not tagged a trait)", "F. decisions: column tags"),
    (SP + r"(table: in the plan, no row at all|row: record without species|row: the run's trait comes from a table|"
          r"row: record read)", "G. species step: rows without a species"),
    (r"^species: its row was read, the name written differs", "H. species names differ (run vs GT)"),
    (r"^name: ", "I. trait name differs, values right (naming / scorer pairing)"),
    (r"(value|name\+value): (.*code left undecoded|.*written Yes / No)", "J. decoding: codes left as codes"),
    (r"(value|name\+value): .*decoded to another meaning", "K. decoding: wrong meaning"),
    (r"(value|name\+value): .*(decoded, wording differs|same words, other form|right in the cell, changed|list kept)",
     "L. same meaning, other form (wording, marks, lists)"),
    (r"(value|name\+value): .*another number", "M. other numbers"),
    (r"(value|name\+value)", "N. other values"),
    (r"^copies:", "O. fewer copies than the GT"),
]


def stage_of(label):
    if label.startswith("A0."):
        return label
    for pat, st in STAGE:
        if re.search(pat, label):
            return st
    return "Z. unclassified"


papers = [p for p in trace if p not in leave and "rows" in trace[p] and p in score]
n = len(papers)
rows_by, loss_by, papers_by = Counter(), Counter(), defaultdict(Counter)
stage_rows, stage_loss, stage_papers = Counter(), Counter(), defaultdict(Counter)
fp_loss, mean_f1, tot_fn = 0.0, 0.0, 0
examples = defaultdict(list)
for p in papers:
    sc = score[p]
    tp, fn, fp = sc["tp"], sc["fn"], sc["fp"]
    den = 2 * tp + fn + fp
    f1 = 2 * tp / den if den else 0.0
    mean_f1 += f1 / n
    fp_loss += (fp / den if den else 0) / n
    rows = trace[p]["rows"]
    if len(rows) != fn:
        print("FN differs", p, len(rows), fn)
    tot_fn += len(rows)
    for r in rows:
        lab, st = r["label"], stage_of(r["label"])
        if p in PROSE:
            lab = st = "A0. prose papers (their prose rows come from step 2, not traced here)"
        w = 1 / den / n if den else 0
        rows_by[lab] += 1
        loss_by[lab] += w
        papers_by[lab][p] += 1
        stage_rows[st] += 1
        stage_loss[st] += w
        stage_papers[st][p] += 1
        if len(examples[lab]) < 400:
            examples[lab].append((p, r))

L = [f"Where the misses of the gemma end-to-end run (2026-12-11, nimble + gemma4:e4b, property_check run 3) come from.",
     f"Tables only (full_run_v24), {n} tuning papers{' without ' + ', '.join(sorted(leave)) if leave else ''}; "
     f"repeatable scorer; mean F1 {mean_f1:.4f}, loss to the mean {1 - mean_f1:.4f}; {tot_fn:,} missed GT rows.",
     "Each missed GT row is traced to the first stage that lost it (miss_trace.py: the run re-assembled with each row's",
     "source cell, the GT value's source cell found in the paper's tables, the run's trait matched by values).",
     "loss = the share of (1 - mean F1) the rows cost; spurious rows (FP) cost " + f"{fp_loss:.4f} of it.", ""]
L.append(f"{'stage':72s} {'rows':>7} {'papers':>6} {'loss':>7}")
for st in sorted(stage_rows):
    L.append(f"{st:72s} {stage_rows[st]:>7,} {len(stage_papers[st]):>6} {stage_loss[st]:>7.4f}")
L.append(f"{'spurious rows (FP)':72s} {'':>7} {'':>6} {fp_loss:>7.4f}")
L.append(f"{'total':72s} {tot_fn:>7,} {'':>6} {sum(stage_loss.values()) + fp_loss:>7.4f}")
# stage I: is the run's name a head-reader placeholder? is the trait one the scorer cannot pair by values (< 5 species)?
iro = [(p, r) for p in papers if p not in PROSE for r in trace[p]["rows"] if r["label"].startswith("name: ")]
nsp = defaultdict(set)
for p in papers:
    for r in trace[p]["rows"]:
        nsp[(p, r["trait"])].add(r["species"])
ph = sum(1 for _p, r in iro if r.get("pred") and re.search(r"\(no name|#\d", str(r["pred"][0])))
few = sum(1 for p, r in iro if len(nsp[(p, r["trait"])]) < 5)
L += ["", f"stage I, {len(iro):,} rows: the run's name is a head-reader placeholder ('(no name, column n)', 'Family #n') "
          f"in {ph:,}; the trait has fewer than 5 species (the scorer pairs names by values only from 5) in {few:,}."]
L += ["", "BY LABEL (stage letter, rows, papers, loss; the papers with most rows)", ""]
for st in sorted(stage_rows):
    L.append(f"== {st}")
    for lab, c in sorted(((l, c) for l, c in rows_by.items() if stage_of(l) == st), key=lambda z: -loss_by[z[0]]):
        top = ", ".join(f"{p} {k}" for p, k in papers_by[lab].most_common(6))
        L.append(f"   {c:>6,} rows {len(papers_by[lab]):>3} papers loss {loss_by[lab]:.4f}  {lab}")
        L.append(f"          {top}")
        seen = set()
        for p, r in examples[lab]:
            if p in seen or len(seen) >= 3:
                continue
            seen.add(p)
            pred = r.get("pred")
            ps = f" | run: {str(pred[0])[:40]!r} = {str(pred[1])[:50]!r}" if pred else ""
            L.append(f"          e.g. {p}: {r['species'][:28]!r} {r['trait'][:34]!r} = {r['value'][:44]!r}{ps}"
                     + (f" | {r['detail'][:110]}" if r.get("detail") else ""))
L += ["", "PAPERS (loss to the mean, F1, missed rows by stage letter)", ""]
for p in sorted(papers, key=lambda p: -(1 - 2 * score[p]["tp"] / max(1, 2 * score[p]["tp"] + score[p]["fn"] + score[p]["fp"]))):
    sc = score[p]
    den = 2 * sc["tp"] + sc["fn"] + sc["fp"]
    f1 = 2 * sc["tp"] / den if den else 0
    if sc["fn"] == 0:
        continue
    c = Counter(stage_of(r["label"])[0] for r in trace[p]["rows"])
    L.append(f"  {p:22s} loss {(1 - f1) / n:.4f} F1 {f1:.3f} FN {sc['fn']:>6} FP {sc['fp']:>5}  "
             + " ".join(f"{k}{v}" for k, v in sorted(c.items(), key=lambda z: -z[1])))
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L[:40]))
