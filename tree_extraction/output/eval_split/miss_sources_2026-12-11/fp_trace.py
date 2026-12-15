"""fp_trace.py — 2026-12-11 scratch, NO MODEL: where the in-scope spurious rows (FP) of the traced gemma run come from.

Reads the run re-assembled with each row's source cell (miss_trace.py's copy root) and scores it again, keeping the
scorer's renames. An in-scope spurious row is a run row no GT row matched, whose trait name the GT has. Each one gets one
cause:
  value      the GT has this species + trait with another value: the spurious twin of a missed GT row, labelled with
             that miss's stage (from the miss trace)
  extra_val  the GT has this species + trait and all its rows are matched: the run wrote more values than the GT
  copies     the GT has this value for this species + trait, fewer times
  gt_species the GT has the trait but not this species, and has the species for other traits (or a taxon-like name
             the GT never lists): a species the GT does not cover for this trait
  not_taxon  the GT never lists this name and it is no taxon name (a site, a number, a header word, a fragment): a row
             read as a species that is not one
Flag: renamed  the run's own trait name was renamed by the scorer onto the GT trait (the rename put the row in scope).
Loss: per paper an FP row costs 1/(2TP+FN+FP) of the paper, each paper 1/n of the mean (as accounting.py).
usage (remote, cwd tree_extraction/src/v24): python fp_trace.py <copy root> <trace.json> <score.json> <out.txt> [leave]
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
ROOT, TRACE, SCORE, OUT = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
LEAVE = set(sys.argv[5].split(",")) if len(sys.argv) > 5 else set()
N = lambda v: ev.normalize_value(v, False)
F_ID, F_TYPE, F_VAL = ev.F_ID, ev.F_TYPE, ev.F_VAL

src = open(os.path.expanduser("~/model_tests/miss_trace/miss_report.py")).read()
ns = {"re": re}
exec(src[src.index("PROSE = "):src.index("papers = [p for p")], ns)
stage_of = ns["stage_of"]

trace = json.load(open(TRACE))["papers"]
score = {r["paper"]: r for r in json.load(open(SCORE))}
papers = [p for p in trace if p not in LEAVE and "rows" in trace[p] and p in score]
n = len(papers)

CAP = {}
_rt, _mr, _pe = ev.remap_pred_types, ev.match_rows, ev.partition_extra


def rt(gt, pred, use_llm=True):
    out = _rt(gt, pred, use_llm=use_llm)
    CAP.setdefault("before", pred)
    CAP.setdefault("after", out[0])
    CAP.setdefault("type_map", out[1])
    return out


def mr(gt, pred, kf, decode):
    m, mi, ex = _mr(gt, pred, kf, decode)
    if "matched" not in CAP:
        CAP.update(gt=gt, pred=pred, matched=m, missing=mi)
    return m, mi, ex


def pe(extra, scope, *a):
    ins, outs = _pe(extra, scope, *a)
    CAP.setdefault("in_scope", ins)
    return ins, outs


ev.remap_pred_types, ev.match_rows, ev.partition_extra = rt, mr, pe
NOT_NAME = re.compile(r"\b(total|totals|site|sites|plot|mean|sum|other|others|unknown|species|family|genus|sample|"
                      r"treatment|control|year|month|season|habitat|forest|grassland|meadow|transect|trap|station|"
                      r"region|area|zone|n\s*=)\b", re.I)


def taxon_like(s):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if not s or len(s.split()) > 7 or NOT_NAME.search(s) or re.fullmatch(r"[\d\W]+", s):
        return False
    return bool(re.match(r"^[A-Z][a-z]{2,}(idae|inae|ini)?(\s|$|\.)", s))


def prov(r):
    try:
        return json.loads(r.get("externalLink") or "null")
    except ValueError:
        return None


loss, rows, papers_of, exs = Counter(), Counter(), defaultdict(Counter), defaultdict(list)
DUMP, TYPE_MAPS, GT_SPN = [], {}, {}
renamed_loss, renamed_rows = Counter(), Counter()
fp_total = 0.0
for p in papers:
    pred_f = ROOT / "full_run_v24" / p / f"{p}.csv"
    _, gt_path, _ = classify_folder(_paths.PAPERS / p)
    CAP.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        ev.evaluate(str(pred_f), str(gt_path), ev.DEFAULT_KEY, False, semantic=True, use_llm=False)
    G, PR = CAP["gt"], CAP["pred"]
    ins = CAP.get("in_scope") or []
    ins = [x[0] if isinstance(x, tuple) else x for x in ins]
    s_ = score[p]
    den = 2 * s_["tp"] + s_["fn"] + s_["fp"]
    if not den or not ins:
        continue
    w = 1 / den / n
    before, after = CAP.get("before") or [], CAP.get("after") or []
    orig_type = {id(a): b[F_TYPE] for a, b in zip(after, before)} if len(before) == len(after) else {}
    gt_st = defaultdict(list)
    gt_species = set()
    for g in G:
        gt_st[(N(g[F_ID]), N(g[F_TYPE]))].append(g)
        gt_species.add(N(g[F_ID]))
    matched_gt = {id(g) for g, _p in CAP["matched"]}
    miss_label = defaultdict(list)
    for r in trace[p]["rows"]:
        miss_label[(N(r["species"]), N(r["trait"]))].append(r["label"])
    TYPE_MAPS[p] = CAP.get("type_map") or {}
    spn = defaultdict(set)
    for g in G:
        spn[g[F_TYPE]].add(N(g[F_ID]))
    GT_SPN[p] = {t: len(v) for t, v in spn.items()}
    for r in ins:
        sN, tN, vN = N(r[F_ID]), N(r[F_TYPE]), N(r[F_VAL])
        gl = gt_st.get((sN, tN), [])
        if gl:
            if vN in {N(g[F_VAL]) for g in gl}:
                cause = "copies: the GT has this value for this species + trait fewer times"
            elif all(id(g) in matched_gt for g in gl):
                cause = "extra_val: the GT has this species + trait, all matched; the run wrote more values"
            else:
                labs = Counter(miss_label.get((sN, tN), []))
                st = stage_of(labs.most_common(1)[0][0]) if labs else "?"
                cause = "value: the spurious twin of a missed GT row -> " + st
        elif sN in gt_species or taxon_like(r[F_ID]):
            cause = ("gt_species: a species the GT lists, not for this trait" if sN in gt_species
                     else "gt_species: a taxon the GT never lists")
        else:
            cause = "not_taxon: a name the GT never lists that is no taxon (site, number, header, fragment)"
        loss[cause] += w
        rows[cause] += 1
        papers_of[cause][p] += 1
        fp_total += w
        ren = orig_type.get(id(r), r[F_TYPE]) != r[F_TYPE]
        pv_ = prov(r)
        DUMP.append([p, r[F_ID], r[F_TYPE], r[F_VAL], cause, w, orig_type.get(id(r), r[F_TYPE]),
                     (pv_ or [None, None, None, ""])[3], sN, tN])
        if ren:
            renamed_loss[cause] += w
            renamed_rows[cause] += 1
        if len(exs[cause]) < 400:
            pv = prov(r)
            exs[cause].append((p, r[F_ID], orig_type.get(id(r), r[F_TYPE]), r[F_TYPE], r[F_VAL],
                               (pv or [None, None, None, ""])[3], [g[F_VAL] for g in gl][:3]))

L = [f"Spurious rows in scope (FP) of the gemma end-to-end run (2026-12-11), tables only, {n} tuning papers"
     f"{' without ' + ', '.join(sorted(LEAVE)) if LEAVE else ''}; repeatable scorer.",
     f"FP loss to the mean: {fp_total:.4f} (accounting.py: 0.0731). renamed = the scorer renamed the run's trait onto the"
     " GT trait (the rename put the row in scope).", "",
     f"{'cause':92s} {'rows':>7} {'loss':>7} {'renamed':>8}"]
fam = Counter()
for c in sorted(loss, key=lambda c: -loss[c]):
    L.append(f"{c:92s} {rows[c]:>7,} {loss[c]:>7.4f} {renamed_rows[c]:>8,}")
    fam[c.split(":")[0]] += loss[c]
L += ["", "BY FAMILY: " + ", ".join(f"{k} {v:.4f}" for k, v in sorted(fam.items(), key=lambda z: -z[1])),
      f"renamed by the scorer in all: {sum(renamed_rows.values()):,} rows, loss {sum(renamed_loss.values()):.4f}", ""]
L.append("TOP PAPERS AND EXAMPLES (paper: run species | run's own trait name -> after the scorer's rename = value "
         "[raw cell] | GT values for this species + trait)")
for c in sorted(loss, key=lambda c: -loss[c]):
    L.append(f"== {c}")
    L.append("   " + ", ".join(f"{p} {k}" for p, k in papers_of[c].most_common(8)))
    seen = Counter()
    for e in exs[c]:
        if seen[e[0]] >= 2 or len(seen) >= 5 and e[0] not in seen:
            continue
        seen[e[0]] += 1
        L.append(f"   e.g. {e[0]}: {e[1][:30]!r} | {e[2][:34]!r} -> {e[3][:30]!r} = {e[4][:36]!r} [{str(e[5])[:20]}]"
                 + (f" | GT {[x[:24] for x in e[6]]}" if e[6] else ""))
open(OUT, "w").write("\n".join(L) + "\n")
json.dump({"loss": loss, "rows": rows, "renamed_loss": renamed_loss, "fp_total": fp_total, "fp_rows": DUMP,
           "type_maps": TYPE_MAPS, "gt_species_per_trait": GT_SPN},
          open(OUT.replace(".txt", ".json"), "w"), ensure_ascii=False)
print("\n".join(L[:40]))
