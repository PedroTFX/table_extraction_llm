"""owner_split.py — 2026-12-11 scratch, NO MODEL: the joint accounting (misses + their spurious twins + spurious-only rows)
split by who would fix it — pipeline, scorer, GT — and by the fix, each sized by the loss its rows cost (an upper bound:
what the fix recovers if it works on all of them). Every row has one owner and one fix, so the sizes sum to 1 - mean F1.
usage (remote, cwd tree_extraction/src/v24): python owner_split.py <trace.json> <run root> <score.json> <FP json> <out.txt>
       [leave]
"""
import difflib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import evaluate as ev

M = os.path.expanduser("~/model_tests/miss_trace")
src = open(f"{M}/miss_report.py").read()
ns = {"re": re}
exec(src[src.index("PROSE = "):src.index("papers = [p for p")], ns)
stage_of, PROSE = ns["stage_of"], ns["PROSE"]
acc = open(f"{M}/accounting.py").read()
ns2 = {"re": re}
exec(acc[acc.index("MOVES = ["):acc.rindex("papers = [p for p")], ns2)
MOVES = ns2["MOVES"]

trace = json.load(open(sys.argv[1]))["papers"]
root = Path(sys.argv[2]) / "full_run_v24"
score = {r["paper"]: r for r in json.load(open(sys.argv[3]))}
fpj = json.load(open(sys.argv[4]))
out = sys.argv[5]
leave = set(sys.argv[6].split(",")) if len(sys.argv) > 6 else set()
N = lambda v: ev.normalize_value(v, False)
squash = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower())
papers = [p for p in trace if p not in leave and "rows" in trace[p] and p in score]
n = len(papers)

FIX = {
    "P1": ("pipeline", "prose step: traits printed in the text (prose papers, and text-only values in table papers)"),
    "P2": ("pipeline", "table layout: tables too big for the head reader, continuation pages, mid-table headings"),
    "P3a": ("pipeline", "column roles: a species column not tagged species"),
    "P3b": ("pipeline", "column roles: a trait column not tagged a trait, or dropped by a later layer"),
    "P4a": ("pipeline", "species step: one-species papers, the paper's species not given to the table's rows"),
    "P4b": ("pipeline", "species step: rows without a species, non-taxa read as species"),
    "P4c": ("pipeline", "species step: higher-taxon / summary rows written as species"),
    "P5": ("pipeline", "fold category columns and species x category matrices into one trait"),
    "P5r": ("pipeline", "fold a start column and an end column into one range (the GT writes '26/9-22/6')"),
    "P7d": ("pipeline", "rows whose value is 'unknown' / 'unclassified' / NA, which the GT leaves out"),
    "P6a": ("pipeline", "legend list: entries missing, or another variable's key offered"),
    "P6b": ("pipeline", "decoder choice: nimble with the right entry offered (QK 'word', keeps the code, other entry)"),
    "P6c": ("pipeline", "yes-no layer writes Yes / No where the legend gives meanings"),
    "P7a": ("pipeline", "split list cells into one row per item"),
    "P7b": ("pipeline", "strip footnote marks from values"),
    "P7c": ("pipeline", "values the GT does not record (SD / ratio rows, list parts, marks) written as values"),
    "P8a": ("pipeline", "trait names: head reader gave no usable column name"),
    "P8b": ("pipeline", "trait names: group heading or statistic words kept in the name"),
    "P8c": ("pipeline", "trait names: printed codes / abbreviations not written out"),
    "P9": ("pipeline", "copies: a value written more times than the GT has it (tables printed twice)"),
    "S1": ("scorer", "pair trait names by values when a trait has fewer than 5 species"),
    "S2": ("scorer", "the one-to-one name pass gives the GT name to another run trait (many-to-one not allowed)"),
    "S3": ("scorer", "values agree but neither the name pass nor the value pass pairs the names"),
    "S4": ("scorer", "species names: run vs GT spellings of the same species"),
    "S6": ("scorer", "normalise case, spaces and hyphens in values"),
    "W": ("scorer or GT", "wording of a decoded meaning: the paper's legend vs the GT's words"),
    "G1": ("GT", "GT value not printed as the GT has it (derived, converted or wrong)"),
    "G2": ("GT", "GT species name not printed as the GT writes it"),
    "G4": ("GT", "GT typo or wording not printed in the paper"),
    "G5": ("GT", "GT keeps the printed code where the paper defines its meaning"),
    "G6": ("GT", "GT does not cover these species for the trait (e.g. Schirmel's spiders)"),
    "U1": ("unresolved", "short GT value that no table cell holds"),
    "U2": ("unresolved", "GT value in a table, not in a row naming the species"),
    "U3": ("unresolved", "other numbers (statistic swaps, units, rounding)"),
    "U4": ("unresolved", "the run wrote fewer copies of a value than the GT"),
    "U5": ("unresolved", "other values"),
}


def load(f):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def decode_fix(dec, r, grp):
    pred = r.get("pred")
    pv = pred[2] if pred and len(pred) > 2 else None
    if grp == "yesno":
        return "P6c"
    if not pv or pv[0] is None:
        return "P6a"
    k, c, _rr, cell, _out = pv
    d = dec.get(f"{k}:{c}")
    cr = ((d or {}).get("cells") or {}).get(cell)
    labels = [lab for o in ((cr or {}).get("options") or {}).values() for lab in (o.get("labels") or [])]
    gt = r["value"]
    right = any(squash(gt) and (squash(gt) in squash(lab) or squash(lab) in squash(gt)) for lab in labels)
    if d is None or cr is None or not labels:
        return "P6a"
    return "P6b" if right else "P6a"


def miss_fix(p, r, ctx):
    lab, det = r["label"], r.get("detail", "")
    st = stage_of(lab)
    for test, new in MOVES:
        if test(p, r):
            st = new
    s = st[:1]
    if p in PROSE:
        return "P1"
    if s == "A":
        src_ = (ctx["clusters"].get(r["trait"]) or {}).get("source") or {}
        if src_.get("purity", 0) >= 0.9 or src_.get("balanced", 0) >= 0.6:
            return "P2"            # the trait's coded column exists; this species sits in a table not joined to it
        return "P1"
    if s == "B":
        if "value not printed" in lab:
            return "G1"
        if "species not printed" in lab:
            return "G2"
        if "short value" in lab:
            return "U1"
        return "U2"
    if s == "C":
        return "P5"
    if s == "D":
        return "P2"
    if s in "EF":
        return "P3a" if "species' column" in lab or "no column tagged species" in lab else "P3b"
    if s == "G":
        return "P4a" if p == "Luo2023" or "one-species" in det else "P4b"
    if s == "H":
        return "S4"
    if s == "I":
        t, pred = r["trait"], r.get("pred") or [""]
        run = str(pred[0] or "")
        if ctx["nsp"].get(t, 0) < 5:
            return "S1"
        if re.search(r"\(no name|#\d", run):
            return "P8a"
        if (N(t) and N(t) in N(run) and len(N(run)) > len(N(t))) or \
                re.search(r"\b(mean|sd|s\.d\.|se|standard deviation|standard error|median|min|max)\b", run, re.I):
            return "P8b"
        if re.search(r"[A-Za-z]\.[A-Za-z]", run) or len(run.strip()) <= 6:
            return "P8c"
        if t in ctx["tm_targets"]:
            return "S2"
        return "S3"
    if s in "JKN" and not lab.startswith("copies"):
        pred = r.get("pred") or ["", ""]
        rv, gv = N(pred[1]), N(r["value"])
        m_ = re.fullmatch(r"(.*\d.*?)\s*[-–]\s*(.*\d.*)", gv or "")     # a range: digits on both sides
        if rv and m_ and rv in (N(m_.group(1)), N(m_.group(2))):
            return "P5r"
        if s in "JK":
            grp = "yesno" if "Yes / No" in lab else "dec"
            return decode_fix(ctx["dec"], r, grp)
        pv = pred[2] if len(pred) > 2 else None        # stage N: a decoder record with entries means a decoding miss
        if pv and pv[0] is not None:
            cr = ((ctx["dec"].get(f"{pv[0]}:{pv[1]}") or {}).get("cells") or {}).get(pv[3])
            if cr and any(o.get("labels") for o in (cr.get("options") or {}).values()):
                return decode_fix(ctx["dec"], r, "dec")
    if s == "L":
        if "list kept" in lab:
            return "P7a"
        if "decoded, wording differs" in lab:
            return "W"
        if "right in the cell, changed" in lab:
            return "G5"
        pred = r.get("pred") or ["", "", None]
        val = str(pred[1] or "")
        if re.search(r"[\^\*†‡§¶]|\[\d+\]", val):
            return "P7b"
        if squash(val) == squash(r["value"]):
            return "S6"
        return "G4"
    if s == "M":
        return "U3"
    if s == "N":
        return "U4" if lab.startswith("copies") else "U5"
    return "U5"


fn_fix, fp_fix = Counter(), Counter()
fix_papers, fix_rows, fix_ex = defaultdict(Counter), Counter(), defaultdict(list)
twin_fix = {}
fps_by_paper = defaultdict(list)
for row in fpj["fp_rows"]:
    fps_by_paper[row[0]].append(row)
mean_f1 = 0.0
for p in papers:
    s_ = score[p]
    den = 2 * s_["tp"] + s_["fn"] + s_["fp"]
    mean_f1 += (2 * s_["tp"] / den if den else 0) / n
    tm = fpj["type_maps"].get(p, {})
    ctx = {"nsp": fpj["gt_species_per_trait"].get(p, {}), "tm_targets": set(tm.values()),
           "dec": load(root / "decode" / f"{p}.json"), "clusters": trace[p].get("clusters") or {}}
    by_st = defaultdict(Counter)
    for r in trace[p]["rows"]:
        f = miss_fix(p, r, ctx)
        fn_fix[f] += 1 / den / n
        fix_rows[f] += 1
        fix_papers[f][p] += 1
        by_st[(N(r["species"]), N(r["trait"]))][f] += 1
        if len(fix_ex[f]) < 300:
            pred = r.get("pred") or ["", ""]
            fix_ex[f].append((p, r["species"], r["trait"], r["value"], str(pred[0])[:40], str(pred[1])[:40]))
    gt_species = {N(x) for x in ctx["nsp"]} if False else None
    gt_names = None
    for row in fps_by_paper.get(p, []):
        _p, sp, tr_, val, cause, w, orig, cell, sN, tN = row
        fam = cause.split(":")[0]
        if fam == "value":
            c = by_st.get((sN, tN))
            f = c.most_common(1)[0][0] if c else "U5"
        elif fam == "extra_val":
            f = "P7c"
        elif fam == "copies":
            f = "P9"
        elif fam == "not_taxon":
            f = "P4b"
        else:   # gt_species
            words = re.findall(r"[A-Za-z]+", sp)
            if N(val) in ("unknown", "unclassified", "na", "n/a", "nd", "-", "?", "none", "not known"):
                f = "P7d"
            elif len(words) == 1 and words[0][:1].isupper() or re.search(r"(idae|inae|ini|ae)\b", sp.split()[0] if sp.split() else ""):
                f = "P4c"
            else:
                if gt_names is None:
                    gt_names = sorted({str(r["species"]) for r in trace[p]["rows"]} | set())
                close = difflib.get_close_matches(sp, gt_names, n=1, cutoff=0.88) if gt_names else []
                f = "S4" if close else "G6"
        fp_fix[f] += w
        fix_rows[f] += 1
        fix_papers[f][p] += 1
        if len(fix_ex[f]) < 300 and fam != "value":
            fix_ex[f].append((p, sp, f"{orig} -> {tr_}", "(spurious)", "", val[:40]))

total = sum(fn_fix.values()) + sum(fp_fix.values())
L = ["Who would fix what — the gemma end-to-end run (2026-12-11), tables only, "
     f"{n} tuning papers{' without ' + ', '.join(sorted(leave)) if leave else ''}, repeatable scorer.",
     f"1 - mean F1 = {1 - mean_f1:.4f}; sum of the fixes = {total:.4f}. Each missed GT row, its spurious twin and each",
     "spurious-only row has one owner and one fix; a fix's size is the loss of its rows (the most it can recover).", "",
     "BY OWNER", ""]
own = defaultdict(lambda: [0.0, 0.0])
for f in set(fn_fix) | set(fp_fix):
    own[FIX[f][0]][0] += fn_fix.get(f, 0)
    own[FIX[f][0]][1] += fp_fix.get(f, 0)
L.append(f"  {'owner':14s} {'misses':>7} {'spurious':>9} {'total':>7} {'share':>6}")
for o, (a, b) in sorted(own.items(), key=lambda z: -(z[1][0] + z[1][1])):
    L.append(f"  {o:14s} {a:>7.4f} {b:>9.4f} {a + b:>7.4f} {(a + b) / (1 - mean_f1):>6.1%}")
L += ["", "BY FIX (largest first)", "",
      f"  {'fix':5s} {'owner':12s} {'loss':>7} {'(misses':>8} {'spurious)':>10} {'rows':>7}  what"]
for f in sorted(set(fn_fix) | set(fp_fix), key=lambda f: -(fn_fix.get(f, 0) + fp_fix.get(f, 0))):
    a, b = fn_fix.get(f, 0), fp_fix.get(f, 0)
    L.append(f"  {f:5s} {FIX[f][0]:12s} {a + b:>7.4f} {a:>8.4f} {b:>10.4f} {fix_rows[f]:>7,}  {FIX[f][1]}")
    L.append(f"        papers: " + ", ".join(f"{p} {k}" for p, k in fix_papers[f].most_common(6)))
    seen = set()
    for e in fix_ex[f]:
        if e[0] in seen or len(seen) >= 2:
            continue
        seen.add(e[0])
        L.append(f"        e.g. {e[0]}: {e[1][:28]!r} {e[2][:40]!r} = {e[3][:36]!r}"
                 + (f" | run {e[4]!r} = {e[5]!r}" if e[4] or e[5] else ""))
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
