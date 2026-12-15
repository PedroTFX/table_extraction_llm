"""2026-12-11 scratch: every missed GT row of one run, per paper, with the scorer's cause and what the run had
instead, plus the run's column tags. Repeatable scorer (use_llm=False), no model. For the misses review page.
usage (remote, cwd tree_extraction/src/v24, TREE_OUTPUT=<run root> for the tags):
  python misses_extract.py <run name> <prediction root> <out.json> <paper,paper,...>
"""
import contextlib, io, json, os, re, shutil, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import evaluate as ev
from mineru_extract import classify_folder
import full_run_v24 as frv

ev.ASSESS_MISS_SEVERITY = False
run, pred_root, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
papers = sys.argv[4].split(",")
F_ID, F_TYPE, F_VAL = ev.F_ID, ev.F_TYPE, ev.F_VAL
KEEP = [F_ID, F_TYPE, F_VAL, "measurementUnit", "measurementStatistic", "sex", "lifeStage", "caste",
        "verbatimLocality", "measurementRemarks"]

CAP = {}
_match_rows = ev.match_rows


def _cap(gt, pred, kf, decode):
    m, mi, ex = _match_rows(gt, pred, kf, decode)
    if "gt" not in CAP:          # the first call is the headline match; later calls are the key-set scores
        CAP.update(gt=gt, pred=pred, missing=mi, extra=ex, decode=decode)
    return m, mi, ex


ev.match_rows = _cap


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def fmt(counter, gv_norm=None, k=4):
    """A few of the run's values for this species+trait: nearest numbers first when the GT value is a number."""
    items = list(counter.items())
    g = num(gv_norm)
    if g is not None and any(num(n) is not None for (_r, n), _c in items):
        items.sort(key=lambda it: (abs(num(it[0][1]) - g) if num(it[0][1]) is not None else 1e18, -it[1]))
    else:
        items.sort(key=lambda it: -it[1])
    s = " | ".join(f"{r} ×{c}" if c > 1 else f"{r}" for (r, _n), c in items[:k])
    more = len(items) - k
    return s + (f" | (+{more} more)" if more > 0 else "")


res = {}
for p in papers:
    pred = pred_root / p / f"{p}.csv"
    if not pred.exists():
        res[p] = {"absent": True}
        print(f"{p:24s} no prediction", flush=True)
        continue
    _, gt, _ = classify_folder(_paths.PAPERS / p)
    with tempfile.TemporaryDirectory() as tmp:
        cp = Path(tmp) / f"{p}.csv"
        shutil.copy(pred, cp)
        CAP.clear()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ev.evaluate(str(cp), str(gt), ev.DEFAULT_KEY, False, semantic=True, use_llm=False)
    t = buf.getvalue()
    g = lambda lab: int((re.search(lab + r"\s*:\s*(\d+)", t) or [0, 0])[1])
    tp, fn, fp = g(r"matched \(TP\)"), g(r"missed \(FN\)"), g(r"spurious, in scope")
    G, P, MI, EX, dec = CAP["gt"], CAP["pred"], CAP["missing"], CAP["extra"], CAP["decode"]
    assert len(MI) == fn, (p, len(MI), fn)
    idx = {id(r): i for i, r in enumerate(G)}
    n = lambda r, f: ev.normalize_value(r.get(f, ""), dec)

    pred_species = {n(r, F_ID) for r in P}
    types_of = defaultdict(set)
    vals_of = defaultdict(Counter)            # (species, type) -> Counter((raw, norm))
    type_rows = Counter()                     # raw pred type -> rows
    for r in P:
        s, ty = n(r, F_ID), n(r, F_TYPE)
        types_of[s].add(ty)
        vals_of[(s, ty)][(r.get(F_VAL, ""), n(r, F_VAL))] += 1
        type_rows[r.get(F_TYPE, "")] += 1
    pred_names = sorted({r.get(F_ID, "") for r in P})
    closest_sp = {}

    missed = {}
    for r in MI:
        i = idx[id(r)]
        s, ty, v = n(r, F_ID), n(r, F_TYPE), n(r, F_VAL)
        if s not in pred_species:
            gid = r.get(F_ID, "")
            if gid not in closest_sp:
                closest_sp[gid] = ev._closest_pred_species(gid, pred_names)
            b, sc = closest_sp[gid]
            missed[i] = ["species", f"closest name in the run: {b} ({sc:.2f})" if b else "no similar name in the run"]
        elif ty not in types_of[s]:
            missed[i] = ["trait", ""]
        else:
            c = vals_of[(s, ty)]
            if any(nv == v for (_rv, nv) in c):
                have = sum(cnt for (_rv, nv), cnt in c.items() if nv == v)
                missed[i] = ["copies", f"run has this value {have}× for this species+trait"]
            else:
                missed[i] = ["value", fmt(c, v)]

    gt_traits = Counter(r.get(F_TYPE, "") for r in G)
    gt_norm = {ev.normalize_value(tn, dec) for tn in gt_traits}
    fp_trait = Counter(r.get(F_TYPE, "") for r in EX if n(r, F_TYPE) in gt_norm)
    # for traits with 'trait missing' rows: the run's nearest trait names (after the scorer's remap)
    near = {}
    for tn in {G[i].get(F_TYPE, "") for i, (c, _x) in missed.items() if c == "trait"}:
        sims = sorted(((ev._type_sim(tn, pt), pt) for pt in type_rows if pt), reverse=True)[:3]
        near[tn] = [[pt, round(sm, 2), type_rows[pt]] for sm, pt in sims if sm > 0.2]
    tags = {str(k): {h: (v or ["none"])[0] for h, v in (e.get("fields") or {}).items()}
            for k, e in sorted(frv.known_tags(p, frv.FULL).items())}
    res[p] = {"tp": tp, "fn": fn, "fp": fp, "n_gt": len(G), "gt_traits": dict(gt_traits),
              "fp_trait": dict(fp_trait), "near": near, "tags": tags,
              "missed": {str(i): v for i, v in missed.items()},
              "rows": {str(i): [G[i].get(f, "") for f in KEEP] for i in missed}}
    print(f"{p:24s} TP {tp:>6} FN {fn:>6} FP {fp:>6}", flush=True)

out.write_text(json.dumps({"run": run, "keep": KEEP, "papers": res}, ensure_ascii=False), encoding="utf-8")
print("->", out, len(res))
