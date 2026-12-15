"""miss_trace.py — 2026-12-11 scratch, NO MODEL: at which stage each missed GT row of a run is lost.

1. Re-assembles the run's tables from its saved answers (full_run_v24 stage_assemble, code only) in a COPY of the run
   root, with a hook on assemble_csvs that writes each row's source into externalLink: [table, grid column, grid row,
   raw cell, value written]. The re-assembled rows are compared with the run's own CSV (externalLink aside).
2. Scores them (repeatable scorer, use_llm=False) and keeps the scorer's own missed GT rows and its renamed run rows.
3. For each missed GT row: its source cell in the paper's HTML tables (a cell equal to the GT value in a row, or under a
   column head, that names the GT species), what the run made of that cell, row, column and table, and the first
   stage that lost it.

usage (remote, cwd tree_extraction/src/v24, TREE_OUTPUT=<copy of the run root>):
  python miss_trace.py <original run root> <out.json> [paper,paper,...]
"""
import contextlib
import csv
import io
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import evaluate as ev
from mineru_extract import classify_folder
import full_run_v24 as frv

ev.ASSESS_MISS_SEVERITY = False
ORIG, OUT = Path(sys.argv[1]), Path(sys.argv[2])
PAPERS = sys.argv[3].split(",") if len(sys.argv) > 3 else [
    ln.split(",")[0] for ln in (_paths.SUB / "output_frozen_109" / "tuning_summary.csv").read_text(
        encoding="utf-8").splitlines()[1:] if ln.strip()]
F_ID, F_TYPE, F_VAL = ev.F_ID, ev.F_TYPE, ev.F_VAL
N = lambda v: ev.normalize_value(v, False)
NUM = re.compile(r"-?\d+(?:\.\d+)?")

# ---------------------------------------------------------------- 1. re-assemble with the source of every row
LOG, CUR, PLANS = [], {"r": None}, {}
_assemble, _write = frv.assemble_csvs, frv.write_csv


def _describe(pl):
    out = {}
    for t, fields, _org, _x in pl:
        out[t.table_index] = {
            "cols": {c.index: [c.name, fields.get(c.name)] for c in t.columns},
            "joined": list(getattr(t, "joined", None) or []),
            "rows": sorted({rec.get("_row_index") for rec in t.records if rec.get("_row_index") is not None}),
            "n_records": len(t.records),
            "rotated": bool(t.records) and all(rec.get("_row_index") is None for rec in t.records)}
    return out


def assemble_hook(papers, root, plan_of, species_of, decoded, *a, **kw):
    def plan_of2(p, h):
        pl = list(plan_of(p, h))
        PLANS[p] = _describe(pl)
        return pl

    def species_of2(t, fields, org, rec):
        CUR["r"] = rec.get("_row_index")
        return species_of(t, fields, org, rec)

    def decoded2(dec, k, c, cell):
        out = decoded(dec, k, c, cell)
        LOG.append([k, c, CUR["r"], cell, out])
        return out
    return _assemble(papers, root, plan_of2, species_of2, decoded2, *a, **kw)


def write_hook(f, rows):
    if LOG:
        assert len(LOG) == len(rows), (f, len(LOG), len(rows))
        for row, src in zip(rows, LOG):
            row["externalLink"] = json.dumps(src, ensure_ascii=False)
        LOG.clear()
    _write(f, rows)


frv.assemble_csvs, frv.write_csv = assemble_hook, write_hook
t0 = time.time()
with contextlib.redirect_stdout(io.StringIO()):
    frv.stage_assemble(PAPERS)
print(f"re-assembled {len(PLANS)} papers in {time.time() - t0:.0f}s", flush=True)


def read_rows(f):
    with open(f, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


same = {}
for p in PAPERS:
    a, b = frv.OUT / p / f"{p}.csv", ORIG / "full_run_v24" / p / f"{p}.csv"
    if not a.exists() or not b.exists():
        same[p] = "missing"
        continue
    ra = [tuple(v for k, v in r.items() if k != "externalLink") for r in read_rows(a)]
    rb = [tuple(v for k, v in r.items() if k != "externalLink") for r in read_rows(b)]
    same[p] = "same" if ra == rb else ("same rows, other order" if sorted(ra) == sorted(rb) else f"DIFFER {len(ra)} vs {len(rb)}")
print("re-assembly vs the run's CSV:", dict(Counter(v.split(" ")[0] for v in same.values())), flush=True)

# ---------------------------------------------------------------- 2. score, keeping the scorer's rows
CAP = {}
_match_rows = ev.match_rows


def _cap(gt, pred, kf, decode):
    m, mi, ex = _match_rows(gt, pred, kf, decode)
    if "gt" not in CAP:
        CAP.update(gt=gt, pred=pred, missing=mi, extra=ex)
    return m, mi, ex


ev.match_rows = _cap

# ---------------------------------------------------------------- 3. helpers for the paper's own tables and text
_cell_text = lambda g, r, c: (g.at(r, c).text if g.at(r, c) else "") or ""


def grids_of(p):
    with contextlib.redirect_stdout(io.StringIO()):
        return frv.h2t.grids_of(p)


def paper_text(p):
    f = _paths.PAPERS / p / f"{p}_full.md"
    s = f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""
    return re.sub(r"<table.*?</table>", " ", s, flags=re.S | re.I)


def in_text(text_n, v):
    v = N(v)
    if not v or (len(v) < 4 and not NUM.fullmatch(v)):
        return None                                   # too short to mean anything in running text
    return re.search(r"(?<![a-z0-9])" + re.escape(v) + r"(?![a-z0-9])", text_n) is not None


def sp_match(cell, s):
    if not cell or not s:
        return False
    return N(cell) == N(s) or ev.species_match(cell, s)


def code_like(cell, gtv):
    c, g = N(cell), N(gtv)
    if not c:
        return False
    if NUM.fullmatch(c):
        return not NUM.fullmatch(g or "x")          # a number for a word; a number for a number is no code
    return len(c) <= 4 and len(g) > len(c) + 2


def close_wording(a, b):
    """The same meaning in other words: one inside the other (spaces aside), or most words of the shorter shared."""
    a, b = N(a), N(b)
    if not a or not b:
        return False
    sa, sb = re.sub(r"[^a-z0-9]", "", a), re.sub(r"[^a-z0-9]", "", b)
    if sa and sb and (sa in sb or sb in sa):
        return True
    ta, tb = set(re.findall(r"[a-z0-9]+", a)), set(re.findall(r"[a-z0-9]+", b))
    return bool(ta and tb) and len(ta & tb) / min(len(ta), len(tb)) >= 0.6


def list_part(out, gtv):
    """The GT value is one item of a list the run kept in one cell ('dung, wood')."""
    parts = [x.strip() for x in re.split(r",|;|/|\band\b|\bor\b", N(out)) if x.strip()]
    return len(parts) >= 2 and N(gtv) in parts


def nearest(rows, v):
    """The run's row for this species + trait closest to the GT value (the scorer pairs none in particular)."""
    g = N(v)
    if NUM.fullmatch(g or "x"):
        gv = float(g)

        def key(r):
            x = N(r[F_VAL])
            return abs(float(x) - gv) if NUM.fullmatch(x or "x") else 1e18
        return min(rows, key=key)
    return max(rows, key=lambda r: (close_wording(r[F_VAL], v), -len(r[F_VAL])))


def prov(r):
    try:
        return json.loads(r.get("externalLink") or "null")
    except ValueError:
        return None


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


