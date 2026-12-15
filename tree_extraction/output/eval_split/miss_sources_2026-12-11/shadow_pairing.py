"""shadow_pairing.py — 2026-12-12 scratch, NO MODEL, READ-ONLY: a shadow of the repeatable scorer that proposes trait-name
pairs the scorer cannot test by values (fewer than 5 shared species), with the evidence for each, and re-scores with the
accepted pairs only. source/evaluate.py is not changed; its functions are wrapped in this process.

For each run trait the scorer left unpaired and each GT trait left unpaired that share species (< 5 of them):
  shared species; GT rows / run rows on them; agreeing rows (multiset intersection per species, so multiplicities
  count); distinct agreeing values; agreement = agreeing / min(GT rows, run rows); name similarity (the scorer's
  _type_sim); unit and statistic agreement (majority on each side); competitors (other GT traits this run trait agrees
  with, other run traits agreeing with this GT trait).
Verdict:
  accepted    agreement >= 0.8 and no competitor within half the best agreeing rows, and EITHER >= 20 agreeing rows
              with >= 5 distinct agreeing values (many independent observations) OR >= 5 agreeing rows with name
              similarity >= 0.75 (name and values both)
  rejected    agreement < 0.5, or no agreeing row
  unresolved  everything else (few observations, few distinct values, competitors): never counted as a match
usage (remote, cwd tree_extraction/src/v24): python shadow_pairing.py <out prefix> <name=prediction root> ... [--leave a,b]
"""
import contextlib
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import evaluate as ev
from mineru_extract import classify_folder

ev.ASSESS_MISS_SEVERITY = False
args = sys.argv[1:]
leave = set()
if "--leave" in args:
    i = args.index("--leave")
    leave = set(args[i + 1].split(","))
    args = args[:i] + args[i + 2:]
OUTP, RUNS = args[0], [a.split("=", 1) for a in args[1:]]
PAPERS = [ln.split(",")[0] for ln in (_paths.SUB / "output_frozen_109" / "tuning_summary.csv").read_text(
    encoding="utf-8").splitlines()[1:] if ln.strip() and ln.split(",")[0] not in leave]
N = lambda v: ev.normalize_value(v, False)
F_ID, F_TYPE, F_VAL = ev.F_ID, ev.F_TYPE, ev.F_VAL

CAP, EXTRA_MAP = {}, {}
_rt = ev.remap_pred_types


def rt(gt, pred, use_llm=True):
    out_rows, tmap = _rt(gt, pred, use_llm=use_llm)
    if EXTRA_MAP:
        out_rows = [{**r, F_TYPE: EXTRA_MAP[r[F_TYPE]]} if r.get(F_TYPE) in EXTRA_MAP else r for r in out_rows]
    CAP.setdefault("gt", gt)
    CAP.setdefault("pred", out_rows)
    return out_rows, tmap


ev.remap_pred_types = rt


def score(pred_f, gt_path):
    CAP.clear()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ev.evaluate(str(pred_f), str(gt_path), ev.DEFAULT_KEY, False, semantic=True, use_llm=False)
    t = buf.getvalue()
    g = lambda lab: int((re.search(lab + r"\s*:\s*(\d+)", t) or [0, 0])[1])
    return g(r"matched \(TP\)"), g(r"missed \(FN\)"), g(r"spurious, in scope")


def f1(tp, fn, fp):
    d = 2 * tp + fn + fp
    return 2 * tp / d if d else 0.0


def majority(rows, f):
    c = Counter(N(r.get(f, "")) for r in rows if N(r.get(f, "")))
    return c.most_common(1)[0][0] if c else ""


def candidates(gt, pred):
    gtn = {N(r[F_TYPE]) for r in gt}
    prn = {N(r[F_TYPE]) for r in pred}
    gt_by, pr_by = defaultdict(list), defaultdict(list)
    for r in gt:
        if N(r[F_TYPE]) not in prn:
            gt_by[r[F_TYPE]].append(r)
    for r in pred:
        if N(r[F_TYPE]) not in gtn:
            pr_by[r[F_TYPE]].append(r)
    gsp = {t: defaultdict(Counter) for t in gt_by}
    for t, rows in gt_by.items():
        for r in rows:
            gsp[t][N(r[F_ID])][N(r[F_VAL])] += 1
    psp = {t: defaultdict(Counter) for t in pr_by}
    for t, rows in pr_by.items():
        for r in rows:
            psp[t][N(r[F_ID])][N(r[F_VAL])] += 1
    out = []
    for P, prow in pr_by.items():
        for T, grow in gt_by.items():
            shared = set(psp[P]) & set(gsp[T])
            if not shared or len(shared) >= 5:
                continue                       # >= 5 shared species: the scorer's own value pass decides
            agree = sum(sum((psp[P][s] & gsp[T][s]).values()) for s in shared)
            if not agree:
                continue
            g_rows = sum(sum(gsp[T][s].values()) for s in shared)
            p_rows = sum(sum(psp[P][s].values()) for s in shared)
            distinct = len(set().union(*[set((psp[P][s] & gsp[T][s]).keys()) for s in shared]))
            out.append({"run": P, "gt": T, "species": len(shared), "gt_rows": g_rows, "run_rows": p_rows,
                        "agree_rows": agree, "distinct": distinct, "agreement": round(agree / min(g_rows, p_rows), 3),
                        "name_sim": round(ev._type_sim(P, T), 3),
                        "unit": [majority(grow, "measurementUnit"), majority(prow, "measurementUnit")],
                        "stat": [majority(grow, "measurementStatistic"), majority(prow, "measurementStatistic")]})
    best_run = defaultdict(list)
    best_gt = defaultdict(list)
    for c in out:
        best_run[c["run"]].append(c)
        best_gt[c["gt"]].append(c)
    decided = []
    for c in out:
        rivals = [x for x in best_run[c["run"]] if x is not c] + [x for x in best_gt[c["gt"]] if x is not c]
        top_rival = max((x["agree_rows"] for x in rivals), default=0)
        c["competitor_rows"] = top_rival
        if c["agreement"] < 0.5:
            v = "rejected"
        elif c["agreement"] >= 0.8 and top_rival < 0.5 * c["agree_rows"] and (
                (c["agree_rows"] >= 20 and c["distinct"] >= 5) or (c["agree_rows"] >= 5 and c["name_sim"] >= 0.75)):
            v = "accepted"
        else:
            v = "unresolved"
        c["verdict"] = v
        decided.append(c)
    # one-to-one: a run trait or GT trait takes its best accepted pair only
    acc = sorted([c for c in decided if c["verdict"] == "accepted"], key=lambda c: -c["agree_rows"])
    used_r, used_g = set(), set()
    for c in acc:
        if c["run"] in used_r or c["gt"] in used_g:
            c["verdict"] = "unresolved"
            c["note"] = "lost the one-to-one assignment to a stronger pair"
            continue
        used_r.add(c["run"])
        used_g.add(c["gt"])
    return decided


report, all_pairs = {}, []
for name, root in RUNS:
    rows = []
    for p in PAPERS:
        pred_f = Path(root) / p / f"{p}.csv"
        if not pred_f.exists():
            continue
        _, gt_path, _ = classify_folder(_paths.PAPERS / p)
        EXTRA_MAP.clear()
        base = score(pred_f, gt_path)
        pairs = candidates(CAP["gt"], CAP["pred"])
        for c in pairs:
            all_pairs.append({"run_name": name, "paper": p, **c})
        acc = {c["run"]: c["gt"] for c in pairs if c["verdict"] == "accepted"}
        shadow = base
        if acc:
            EXTRA_MAP.update(acc)
            shadow = score(pred_f, gt_path)
            EXTRA_MAP.clear()
        rows.append({"paper": p, "base": base, "shadow": shadow, "f1_base": f1(*base), "f1_shadow": f1(*shadow),
                     "accepted": len(acc), "unresolved": sum(c["verdict"] == "unresolved" for c in pairs),
                     "rejected": sum(c["verdict"] == "rejected" for c in pairs)})
        print(f"{name:7s} {p:24s} F1 {f1(*base):.3f} -> {f1(*shadow):.3f}  pairs a/u/r "
              f"{rows[-1]['accepted']}/{rows[-1]['unresolved']}/{rows[-1]['rejected']}", flush=True)
    report[name] = rows

L = ["Shadow few-species trait pairing (read-only; source/evaluate.py unchanged) — tables only, tuning papers"
     + (f" without {', '.join(sorted(leave))}" if leave else "") + ".",
     "Pairs proposed only where the scorer cannot pair by values (< 5 shared species). Unresolved pairs never count.", ""]
for name, rows in report.items():
    n = len(rows)
    mb, ms = sum(r["f1_base"] for r in rows) / n, sum(r["f1_shadow"] for r in rows) / n
    moved = [r for r in rows if abs(r["f1_shadow"] - r["f1_base"]) > 1e-9]
    L.append(f"{name}: {n} papers, mean F1 {mb:.4f} -> {ms:.4f} ({ms - mb:+.4f}); papers that move: "
             + ", ".join(f"{r['paper']} {r['f1_base']:.3f}->{r['f1_shadow']:.3f}" for r in moved))
L += ["", "PAIRS (run, paper: run trait -> GT trait | species, GT rows, run rows, agreeing rows, distinct agreeing values, "
      "agreement, name similarity, unit GT/run, statistic GT/run, best competitor's agreeing rows)", ""]
for v in ("accepted", "unresolved", "rejected"):
    ps = [x for x in all_pairs if x["verdict"] == v]
    L.append(f"== {v}: {len(ps)}")
    for x in sorted(ps, key=lambda x: (-x["agree_rows"], x["paper"]))[:80]:
        L.append(f"  {x['run_name']:7s} {x['paper']}: {x['run'][:40]!r} -> {x['gt'][:40]!r} | sp {x['species']}, "
                 f"GT {x['gt_rows']}, run {x['run_rows']}, agree {x['agree_rows']}, distinct {x['distinct']}, "
                 f"{x['agreement']:.2f}, name {x['name_sim']:.2f}, unit {x['unit']}, stat {x['stat']}, "
                 f"rival {x['competitor_rows']}" + (f" ({x['note']})" if x.get("note") else ""))
Path(OUTP + ".txt").write_text("\n".join(L) + "\n", encoding="utf-8")
Path(OUTP + ".json").write_text(json.dumps({"report": report, "pairs": all_pairs}, ensure_ascii=False, indent=1),
                                encoding="utf-8")
print("\n".join(L[:12]))
