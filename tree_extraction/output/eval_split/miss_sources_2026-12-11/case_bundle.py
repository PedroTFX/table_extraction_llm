"""case_bundle.py — 2026-12-11 scratch, NO MODEL: one audit case, source cell to scorer, from a traced run root.

For one paper and the GT traits / tables of the case it writes, into <out dir>:
  source_t<k>.html / .txt   the table as MinerU wrote it; the grid with row / column numbers (head rows, sample rows)
  head_reader.json          what the head reader returned for those tables (start, head rows, column names, body rows)
  decisions.json            per column: base tag (column tree), final tag (plan, all layers), meaning name; per table:
                            kind, relevance (organism, also, columns, level), structure, joined pages
  decode.json               the decoder's record of the case's columns: legend passages offered (with their text),
                            QL choice, per cell the entries offered, QK code-or-word, the choice, the term written
  rows_written.csv          the run's rows from those tables (or for those traits), with their source cell
  gt_rows.csv               the GT rows of the case, the scorer's key, matched or missed, the run row it matched,
                            the trace's stage label
  spurious.csv              the run's in-scope spurious rows of the case (FP), with their source cell, and the GT rows
                            of the same species + trait
  scorer.md                 the scorer's path: species and trait renames, unpaired names and why, the counts
usage (remote, cwd tree_extraction/src/v24, TREE_OUTPUT=<copy of the run root with provenance in externalLink>):
  python case_bundle.py <out dir> <paper> <trace.json> '<json spec>'
  spec: {"traits": [...] or null (all GT traits), "tables": [...] or null (from the trace), "species": [...] or null,
         "fp": true/false, "max_rows": 60}
"""
import contextlib
import csv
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
import full_run_v24 as frv
import header_tree_bench as hb
import decode_units as du

ev.ASSESS_MISS_SEVERITY = False
OUT, P, TRACE = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
SPEC = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
MAXR = SPEC.get("max_rows", 60)
OUT.mkdir(parents=True, exist_ok=True)
N = lambda v: ev.normalize_value(v, False)
F_ID, F_TYPE, F_VAL = ev.F_ID, ev.F_TYPE, ev.F_VAL


def load(f):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def prov(r):
    try:
        return json.loads(r.get("externalLink") or "null")
    except ValueError:
        return None


def cut(s, n=60):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[:n - 1] + "…"


def write_csv(f, rows, fields):
    with open(OUT / f, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------- the scorer, with every step captured
CAP = {}
_rs, _rt, _mr, _pe = ev.remap_pred_species, ev.remap_pred_types, ev.match_rows, ev.partition_extra


def rs(gt, pred):
    out = _rs(gt, pred)
    CAP.setdefault("species_map", out[1])
    CAP.setdefault("species_unmapped", out[2])
    return out


def rt(gt, pred, use_llm=True):
    out = _rt(gt, pred, use_llm=use_llm)
    CAP.setdefault("type_map", out[1])
    return out


def mr(gt, pred, kf, decode):
    m, mi, ex = _mr(gt, pred, kf, decode)
    if "matched" not in CAP:
        CAP.update(gt=gt, pred=pred, matched=m, missing=mi, extra=ex)
    return m, mi, ex


def pe(extra, scope, *a):
    ins, outs = _pe(extra, scope, *a)
    CAP.setdefault("in_scope", ins)
    CAP.setdefault("out_scope", outs)
    return ins, outs


ev.remap_pred_species, ev.remap_pred_types, ev.match_rows, ev.partition_extra = rs, rt, mr, pe
pred_f = frv.OUT / P / f"{P}.csv"
_, gt_path, _ = classify_folder(_paths.PAPERS / P)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    ev.evaluate(str(pred_f), str(gt_path), ev.DEFAULT_KEY, False, semantic=True, use_llm=False)
report = buf.getvalue()
G, PR, MATCHED, MISSING, EXTRA = CAP["gt"], CAP["pred"], CAP["matched"], CAP["missing"], CAP["extra"]
IN_SCOPE = [r for r, _why in CAP.get("in_scope", [])] if CAP.get("in_scope") and isinstance(CAP["in_scope"][0], tuple) \
    else list(CAP.get("in_scope", []))
in_ids = {id(r) for r in IN_SCOPE}
match_of = {id(g): p for g, p in MATCHED}
missing_ids = {id(g) for g in MISSING}

# trace labels for the missed GT rows
tr = (load(TRACE).get("papers") or {}).get(P, {})
label_of = defaultdict(list)
for r in tr.get("rows", []):
    label_of[(r["species"], r["trait"], r["value"])].append((r["label"], r.get("detail", "")))

# ---------------------------------------------------------------- the case's GT traits, tables, species
gt_traits = Counter(g[F_TYPE] for g in G)
TRAITS = SPEC.get("traits") or [t for t, _n in gt_traits.most_common()]
case_gt = [g for g in G if g[F_TYPE] in TRAITS]
spec_sp = SPEC.get("species")
if spec_sp:
    SAMPLE = spec_sp
else:
    miss_sp = Counter(g[F_ID] for g in case_gt if id(g) in missing_ids)
    SAMPLE = [s for s, _n in (miss_sp or Counter(g[F_ID] for g in case_gt)).most_common(5)]
head = frv.head_runs()
with contextlib.redirect_stdout(io.StringIO()):
    grids = frv.h2t.grids_of(P)
htmls = hb.html_tables(P)
cell = lambda k, r, c: re.sub(r"\s+", " ", (grids[k].at(r, c).text if grids[k].at(r, c) else "") or "").strip()


def sp_rows_in(k, s):
    g = grids[k]
    return [r for r in range(g.nrows) for c in range(g.ncols) if cell(k, r, c) and
            (N(cell(k, r, c)) == N(s) or ev.species_match(cell(k, r, c), s))]


tables = SPEC.get("tables")
if tables is None:
    ks = Counter()
    for r in tr.get("rows", []):
        if r["trait"] not in TRAITS:
            continue
        pv = (r.get("pred") or [None, None, None])[2]
        if pv and pv[0] is not None:
            ks[pv[0]] += 1
        if r.get("src"):
            ks[r["src"][0]] += 1
    if SPEC.get("fp"):
        for p_ in IN_SCOPE:
            pv = prov(p_)
            if pv:
                ks[pv[0]] += 1
    if not ks:                                       # nothing traced: the tables that print the sample species
        for k in grids:
            n_ = sum(1 for s in SAMPLE if sp_rows_in(k, s))
            if n_:
                ks[k] = n_
    tables = [k for k, _n in ks.most_common(3)]

# ---------------------------------------------------------------- the plan (all layers), as stage_assemble makes it
frv.v24_setup()
frv.install(frv.V24, **frv.BASE)
plan_on = {k: v for k, v in frv.ON.items() if k != "legend"}
with contextlib.redirect_stdout(io.StringIO()):
    plan = {t.table_index: (t, fields, org) for t, fields, org, _x in
            frv.plan(P, head, frv.V24, tags=frv.V24, **frv.BASE, species=True, **plan_on)}
host = {}
for k, (t, _f, _o) in plan.items():
    host[k] = k
    for j in getattr(t, "joined", None) or []:
        host[j] = k
base_tags = {int(k): e for k, e in frv.known_tags(P, frv.FULL).items()}
kind = load(frv.V24 / "kind" / f"{P}.json")
rel = load(frv.V24 / "relevance" / f"{P}.json")
struct = load(frv.V24 / "structure" / f"{P}.json")
meaning = load(frv.V24 / "meaning" / f"{P}.json")
dec = load(frv.V24 / "decode" / f"{P}.json")
try:
    units = du.unit_texts(P)
except Exception:
    units = {}
head_entries = {e["table"]: e for e in head.get(P, [])}

# ---------------------------------------------------------------- source tables
for k in tables:
    if k not in grids:
        continue
    (OUT / f"source_t{k}.html").write_text(htmls[k], encoding="utf-8")
    g = grids[k]
    he = head_entries.get(k, {}).get("full") or {}
    start = he.get("start", 2)
    rows_show = list(range(min(g.nrows, max(start, 1) + 1)))
    for s in SAMPLE:
        rows_show += sp_rows_in(k, s)[:2]
    if len(rows_show) < 8:
        rows_show += list(range(min(g.nrows, 8)))
    if SPEC.get("fp"):
        rows_show += [prov(p_)[2] for p_ in IN_SCOPE if prov(p_) and prov(p_)[0] == host.get(k, k)
                      and prov(p_)[2] is not None][:12]
    rows_show = sorted(set(r for r in rows_show if r is not None and r < g.nrows))
    lines = [f"table {k} of {P}: {g.nrows} grid rows x {g.ncols} columns"
             + (f"; read into table {host[k]}" if k in host and host[k] != k else "")
             + ("" if k in head_entries or k in host else "; NOT read by the head reader"), ""]
    lines.append("      " + " | ".join(f"c{c}" for c in range(g.ncols)))
    for r in rows_show:
        lines.append(f"r{r:<4} " + " | ".join(cut(cell(k, r, c), 28) for c in range(g.ncols)))
    (OUT / f"source_t{k}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- head reader, decisions, decode
hr = {}
for k in tables:
    e = head_entries.get(k)
    if not e:
        hr[str(k)] = ("joined to table %s" % host[k]) if k in host and host[k] != k else "no head-reader entry (not read)"
        continue
    f_ = e.get("full") or {}
    hr[str(k)] = {"start": f_.get("start"), "head_end": f_.get("head_end"),
                  "columns": [{"col": c.get("col"), "name": c.get("name"), "groups": c.get("groups"),
                               "details": c.get("details")} for c in f_.get("columns", [])],
                  "body_not_records": {r: v for r, v in (f_.get("body") or {}).items()
                                       if (v or [""])[0] in ("section", "repeated_header", "note")}}
(OUT / "head_reader.json").write_text(json.dumps(hr, indent=1, ensure_ascii=False), encoding="utf-8")

decisions, decode_out = {}, {}
for k in tables:
    h = host.get(k)
    entry = {"in_plan": h is not None, "read_into_table": h}
    if h is not None:
        t, fields, org = plan[h]
        bt = (base_tags.get(h) or {}).get("fields") or {}
        entry["organism_column"] = org
        entry["columns"] = [{"col": c.index, "name": c.name, "base_tag": (bt.get(c.name) or ["?"])[0],
                             "base_p": (bt.get(c.name) or [None, None])[1], "final_tag": fields.get(c.name),
                             "meaning_name": meaning.get(c.name),
                             "relevance": (rel.get("columns") or {}).get(f"{h}|{c.name}")} for c in t.columns]
        entry["records"] = len(t.records)
        entry["joined_pages"] = list(getattr(t, "joined", None) or [])
    kk = str(h if h is not None else k)
    entry["kind"] = kind.get(kk)
    entry["relevance_table"] = {"organism": (rel.get("organism") or {}).get(kk), "also": (rel.get("also") or {}).get(kk)}
    entry["structure"] = struct.get(kk)
    decisions[str(k)] = entry
    if h is not None:
        for c in plan[h][0].columns:
            d = dec.get(f"{h}:{c.index}")
            if not d or plan[h][1].get(c.name) not in frv.TRAITS:
                continue
            offered = (d.get("units") or {}).get("offered") or []
            decode_out[f"t{h} c{c.index} {c.name}"] = {
                "passages_offered": {u: cut((units.get(u) or {}).get("text") or units.get(u), 500) for u in offered},
                "QL": {x: y for x, y in (d.get("units") or {}).items() if x != "offered"},
                "cells": {v: {"term": cr.get("term"),
                              "entries_offered": [lab for o in (cr.get("options") or {}).values()
                                                  for lab in (o.get("labels") or [])][:30],
                              "evidence": [o.get("evidence") for o in (cr.get("options") or {}).values()],
                              "probs": cr.get("probs")}
                          for v, cr in (d.get("cells") or {}).items()},
                "endings": d.get("endings")}
(OUT / "decisions.json").write_text(json.dumps(decisions, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
(OUT / "decode.json").write_text(json.dumps(decode_out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")

# ---------------------------------------------------------------- rows written, GT rows, spurious rows
hosts = {host.get(k, k) for k in tables}
matched_pred = {id(p_) for _g, p_ in MATCHED}
colname = {k: {c.index: c.name for c in t.columns} for k, (t, _f, _o) in plan.items()}
written = []
for r in PR:
    pv = prov(r)
    if (pv and pv[0] in hosts) or r[F_TYPE] in TRAITS:
        written.append({"verbatimIdentification": r[F_ID], "measurementType (after scorer rename)": r[F_TYPE],
                        "measurementValue": r[F_VAL], "measurementStatistic": r.get("measurementStatistic", ""),
                        "source table": pv[0] if pv else "", "source column": pv[1] if pv else "",
                        "column name": colname.get(pv[0], {}).get(pv[1], "") if pv else "",
                        "source grid row": pv[2] if pv else "", "raw cell": pv[3] if pv else "",
                        "scorer": "matched" if id(r) in matched_pred else
                                  ("spurious, in scope" if id(r) in in_ids else "outside the GT's traits")})
sample_written = [w for w in written if w["verbatimIdentification"] in SAMPLE or
                  any(ev.species_match(w["verbatimIdentification"], s) for s in SAMPLE)][:MAXR] or written[:MAXR]
write_csv("rows_written.csv", sample_written, list(written[0].keys()) if written else ["none"])

gt_out = []
for g in case_gt:
    if SAMPLE and g[F_ID] not in SAMPLE and len(case_gt) > MAXR:
        continue
    m = match_of.get(id(g))
    pv = prov(m) if m else None
    labs = label_of.get((g[F_ID], g[F_TYPE], g[F_VAL])) or [("", "")]
    gt_out.append({"verbatimIdentification": g[F_ID], "measurementType": g[F_TYPE], "measurementValue": g[F_VAL],
                   "measurementStatistic": g.get("measurementStatistic", ""),
                   "scorer key": f"{N(g[F_ID])} | {N(g[F_TYPE])} | {N(g[F_VAL])}",
                   "scorer": "matched" if m else "missed",
                   "matched run row": f"{m[F_TYPE]} = {m[F_VAL]}" if m else "",
                   "matched row source": json.dumps(pv, ensure_ascii=False) if pv else "",
                   "trace stage": labs[0][0], "trace detail": labs[0][1]})
write_csv("gt_rows.csv", gt_out[:MAXR * 2], list(gt_out[0].keys()) if gt_out else ["none"])

gt_by_st = defaultdict(list)
for g in G:
    gt_by_st[(N(g[F_ID]), N(g[F_TYPE]))].append(g[F_VAL])
spur = []
for r in IN_SCOPE:
    pv = prov(r)
    if not SPEC.get("fp") and r[F_TYPE] not in TRAITS and not (pv and pv[0] in hosts):
        continue
    gv = gt_by_st.get((N(r[F_ID]), N(r[F_TYPE])), [])
    why = ("value differs from the GT's for this species + trait" if gv else
           ("the GT has this trait, not for this species" if any(N(g[F_TYPE]) == N(r[F_TYPE]) for g in G)
            else "trait name in scope by another route"))
    if gv and N(r[F_VAL]) in {N(x) for x in gv}:
        why = "an extra copy: the GT has fewer rows with this value"
    spur.append({"verbatimIdentification": r[F_ID], "measurementType (after scorer rename)": r[F_TYPE],
                 "measurementValue": r[F_VAL], "source table": pv[0] if pv else "", "source column": pv[1] if pv else "",
                 "source grid row": pv[2] if pv else "", "raw cell": pv[3] if pv else "",
                 "column name": colname.get(pv[0], {}).get(pv[1], "") if pv else "",
                 "why spurious": why, "GT values for this species + trait": " ; ".join(cut(x, 40) for x in gv[:6])})
write_csv("spurious.csv", spur[:max(MAXR, 200)], list(spur[0].keys()) if spur else ["none"])

# ---------------------------------------------------------------- scorer path
sm = {p_: g for p_, g in (CAP.get("species_map") or {}).items()}
tm = CAP.get("type_map") or {}
case_types_n = {N(t) for t in TRAITS}
shared = defaultdict(set)
for g in case_gt:
    shared[g[F_TYPE]].add(N(g[F_ID]))
lines = [f"# Scorer path — {P}", "",
         "Repeatable scorer: source/evaluate.py evaluate(..., semantic=True, use_llm=False). Steps:",
         "1. remap_pred_species: a run species name becomes a GT name it matches (species_match: same words; "
         "one-word names must be equal).",
         "2. remap_pred_types (trait_name_matcher.build_type_map, deterministic passes only): a run trait name becomes a GT "
         "name by name similarity, or by values (match_types_by_values: >= 5 shared species, >= 80% of them sharing a "
         "value, a 0.2 margin over the runner-up).",
         "3. match_rows: a GT row is matched by a run row with the same normalized species | trait | value "
         "(normalize_value: lower case, spaces, a closing full stop, numbers folded), then numbers at the shorter "
         "precision.",
         "4. partition_extra: an unmatched run row is spurious in scope when the GT has its trait name, else outside.", "",
         f"Paper totals: TP {len(MATCHED)}, FN {len(MISSING)}, spurious in scope {len(IN_SCOPE)}, "
         f"outside the GT's traits {len(EXTRA) - len(IN_SCOPE)}.", "",
         "## Species renames (run -> GT) touching the case"]
lines += [f"- {cut(p_, 50)!r} -> {cut(g, 50)!r}" for p_, g in sm.items()
          if g in SAMPLE or any(ev.species_match(g, s) for s in SAMPLE)][:20] or ["- none"]
un = [(a, b) for a, b in (CAP.get("species_unmapped") or []) if any(ev.species_match(a, s) for s in SAMPLE)]
if un:
    lines += ["", "Run species names left unmapped (sample species):"] + [f"- {cut(a, 50)!r}: {b}" for a, b in un[:10]]
lines += ["", "## Trait renames (run -> GT)"] + ([f"- {cut(a, 60)!r} -> {cut(b, 60)!r}" + (
    "  (case trait)" if N(b) in case_types_n else "") for a, b in tm.items()] or ["- none"])
left = [ln.strip() for ln in report.splitlines() if "left unmatched" in ln or "matched by values" in ln]
if left:
    lines += ["", "Matcher notes:"] + [f"- {cut(x, 200)}" for x in left[:20]]
lines += ["", "## Case traits"]
for t in TRAITS:
    n_gt = gt_traits.get(t, 0)
    n_m = sum(1 for g in G if g[F_TYPE] == t and id(g) in match_of)
    run_names = Counter(r[F_TYPE] for r in PR if N(r[F_TYPE]) == N(t))
    lines.append(f"- {t!r}: GT rows {n_gt}, matched {n_m}, missed {n_gt - n_m}; GT species {len(shared[t])} "
                 f"(value pairing needs >= 5); run rows under this exact name after renames: {sum(run_names.values())}")
cov = report[report.find("measurementType COVERAGE"):][:2500]
lines += ["", "## The scorer's coverage table (excerpt)", "", "```", cov.strip(), "```"]
(OUT / "scorer.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

summary = {"paper": P, "tables": tables, "traits": TRAITS[:20], "sample_species": SAMPLE, "TP": len(MATCHED),
           "FN": len(MISSING), "FP_in_scope": len(IN_SCOPE), "rows_written_case": len(written),
           "spurious_case": len(spur), "gt_rows_case": len(case_gt),
           "trace_stages_case": Counter(r["label"] for r in tr.get("rows", []) if r["trait"] in TRAITS).most_common(),
           "spurious_why": Counter(x["why spurious"] for x in spur).most_common()}
(OUT / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False, default=str)[:1500])
