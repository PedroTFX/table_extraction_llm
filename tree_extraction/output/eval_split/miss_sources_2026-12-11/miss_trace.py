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




# ---------------------------------------------------------------- 4. trace every missed GT row, trait by trait
PRESENT = {"1", "x", "yes", "+", "present", "p", "✓", "√", "•", "y"}
ABSENT = {"0", "", "no", "-", "absent", "—", "–", "n"}


def value_label(cell, out, v):
    """What the run wrote for a value that differs from the GT's: from the raw cell and the value written."""
    vN = N(v)
    if N(out) in ("yes", "no") and vN not in ("yes", "no", "1", "0"):
        return "written Yes / No by the yes-no layer, the GT has a meaning"
    if N(cell) == vN:
        return "right in the cell, changed when written (decode / ending)"
    if list_part(out, v):
        return "list kept in one value, the GT has one row per item"
    if N(out) != N(cell):
        return "decoded, wording differs from the GT" if close_wording(out, v) else "decoded to another meaning"
    if code_like(cell, v):
        return "code left undecoded"
    if NUM.fullmatch(N(cell) or "x") and NUM.fullmatch(vN or "x"):
        return "another number"
    if close_wording(cell, v):
        return "same words, other form (marks, wording)"
    return "other text"


head = frv.head_runs()
result, t1 = {}, time.time()
for p in PAPERS:
    pred_f = frv.OUT / p / f"{p}.csv"
    if not pred_f.exists() or p not in head:
        result[p] = {"skipped": "no prediction or no head-reader tables"}
        continue
    _, gt_path, _ = classify_folder(_paths.PAPERS / p)
    CAP.clear()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ev.evaluate(str(pred_f), str(gt_path), ev.DEFAULT_KEY, False, semantic=True, use_llm=False)
    G, P, MI = CAP["gt"], CAP["pred"], CAP["missing"]
    tp = int((re.search(r"matched \(TP\)\s*:\s*(\d+)", buf.getvalue()) or [0, 0])[1])
    plan = PLANS.get(p, {})
    built = {e["table"] for e in head[p]}
    host = {}
    for k, d in plan.items():
        host[k] = k
        for j in d["joined"]:
            host[j] = k
    kind = load(frv.V24 / "kind" / f"{p}.json")
    rel = load(frv.V24 / "relevance" / f"{p}.json")
    base_tags = {int(k): {h: (v or ["none"])[0] for h, v in (e.get("fields") or {}).items()}
                 for k, e in frv.known_tags(p, frv.FULL).items()}

    # the run's rows: by source cell, row, table; by species and trait
    by_cell, by_row, by_tab = defaultdict(list), defaultdict(list), Counter()
    sp_rows = defaultdict(list)
    sp_traits = defaultdict(dict)                     # species -> trait -> [raw name, {values}, [rows]]
    for r in P:
        pv = prov(r)
        if pv:
            by_cell[(pv[0], pv[1], pv[2])].append(r)
            by_row[(pv[0], pv[2])].append(r)
            by_tab[pv[0]] += 1
        sN, TN = N(r[F_ID]), N(r[F_TYPE])
        sp_rows[sN].append(r)
        e = sp_traits[sN].setdefault(TN, [r[F_TYPE], set(), []])
        e[1].add(N(r[F_VAL]))
        e[2].append(r)

    # the paper's tables and text
    grids = grids_of(p)
    low = {(k, rr, cc): _cell_text(g, rr, cc) for k, g in grids.items()
           for rr in range(g.nrows) for cc in range(g.ncols)}
    cells_by_val = defaultdict(list)
    for key, tx in low.items():
        v = N(tx)
        if v:
            cells_by_val[v].append(key)
    heads = set()
    for k, d in plan.items():
        for _ci, (name, _f) in d["cols"].items():
            heads.add(N(name))
            heads.add(N(re.split(r"\s+", name)[-1]))
    md = (_paths.PAPERS / p / f"{p}_full.md")
    full_n = N(md.read_text(encoding="utf-8", errors="replace")) if md.exists() else ""
    text_n = N(paper_text(p))
    sp_cache, row_cache = {}, {}

    def species_cells(s):
        """Every cell naming the species. Pre-filter on the name's longest word, so an abbreviated genus
        ('A. gossypii') is still found."""
        if s not in sp_cache:
            words = sorted(re.findall(r"[A-Za-z]{3,}", re.sub(r"\([^)]*\)", " ", s)), key=len, reverse=True)
            key_w = words[0].lower() if words else ""
            sp_cache[s] = [key for key, tx in low.items() if key_w and key_w in tx.lower() and sp_match(tx, s)] \
                if key_w else []
        return sp_cache[s]

    def rows_by_table(s):
        """{table: first grid row naming the species} (cached)."""
        if s not in row_cache:
            d = {}
            for k, rr, _cc in species_cells(s):
                d.setdefault(k, rr)
            row_cache[s] = d
        return row_cache[s]

    def table_reason(k):
        """None when grid k is in the plan; else why it is not."""
        if k not in built and k not in host:
            return "table: not read by the head reader", ""
        if host.get(k) is None:
            kd = kind.get(str(k)) or {}
            org = (rel.get("organism") or {}).get(str(k)) or {}
            det = f"kind {((kd.get('kind') or {}).get('choice'))}/{kd.get('action')}" if kd else "no kind answer"
            if org.get("drop"):
                det += "; relevance: other organism"
            return "table: built, left out of the plan (kind / relevance / structure)", det
        if plan[host[k]].get("rotated"):
            return "table: rotated (species across the head), cell not traced", ""
        return None

    def has_species_col(h):
        return any(f == "verbatimIdentification" for _n, f in plan[h]["cols"].values())

    def species_col_tag(k, rr, s):
        """The tag of the column that names the species in grid k's row rr (None if no cell names it)."""
        if not s:
            return None, None
        ccs = [cc for (kk, r2, cc) in species_cells(s) if kk == k and r2 == rr]
        if not ccs:
            return None, None
        col = plan[host[k]]["cols"].get(ccs[0])
        return (col[0], col[1]) if col else (None, None)

    def why_no_row(k, cc, rr, s=None):
        """The run has no row from grid k's cell (rr, cc): the first stage that lost it."""
        tr = table_reason(k)
        if tr:
            return tr
        h = host[k]
        d = plan[h]
        sc_name, sc_tag = species_col_tag(k, rr, s)
        sc_wrong = sc_name is not None and sc_tag != "verbatimIdentification"
        col = d["cols"].get(cc)
        if col is None:
            return "column: not in the plan's table (reshaped table)", ""
        name, final = col
        kd = kind.get(str(h)) or {}
        kdet = f"; kind {((kd.get('kind') or {}).get('choice'))}/{kd.get('action')}" if kd else ""
        if final not in frv.TRAITS:
            base = (base_tags.get(h) or {}).get(name)
            rc = (rel.get("columns") or {}).get(f"{h}|{name}") or {}
            det = f"t{h} '{name}': final tag {final}, base tag {base}" + kdet
            if rc and not rc.get("keep", True):
                return "column: dropped by relevance (Q-COL)", det + f"; Q-COL {rc.get('choice')}"
            if base in frv.TRAITS:
                return "column: tagged a trait, untagged by a later layer", det
            return "column: not tagged a trait (column tree)", det
        if by_tab.get(h, 0) == 0:
            sp_cols = [n_ for n_, f_ in d["cols"].values() if f_ == "verbatimIdentification"]
            n_tr = sum(f_ in frv.TRAITS for _n, f_ in d["cols"].values())
            info = f"t{h}, {d['n_records']} records, species columns {sp_cols}, {n_tr} trait columns" + kdet
            if sc_wrong:
                return ("table: the species' column not tagged species, no row at all",
                        info + f"; the species' column '{sc_name}' tagged {sc_tag}")
            if not sp_cols:
                return "table: no column tagged species, no row at all", info
            return "table: in the plan, no row at all", info
        if rr not in d["rows"]:
            return "row: not a record (head reader: section, note, header)", f"t{h} '{name}'"
        if (h, rr) not in by_row:
            if sc_wrong:
                return "row: the species' column not tagged species", f"t{h} '{sc_name}' tagged {sc_tag}"
            return "row: record without species (species step)", f"t{h} '{name}'"
        return "row: record read, this cell gave no row (blank / once / long table)", f"t{h} '{name}'"

    def why_no_species(k, rr, cc):
        tr = table_reason(k)
        if tr:
            return tr
        h = host[k]
        d = plan[h]
        col = d["cols"].get(cc)
        sp_cols = [n_ for n_, f_ in d["cols"].values() if f_ == "verbatimIdentification"]
        info = (f"t{h}: the species' column '{col[0] if col else '?'}' tagged {col[1] if col else '?'}; "
                f"species columns {sp_cols}")
        wrong = col is not None and col[1] != "verbatimIdentification"
        if by_tab.get(h, 0) == 0:
            if wrong:
                return "table: the species' column not tagged species, no row at all", info
            if not sp_cols:
                return "table: no column tagged species, no row at all", info
            return "table: in the plan, no row at all", info
        if rr not in d["rows"]:
            return "row: not a record (head reader: section, note, header)", f"t{h}"
        if wrong:
            return "row: the species' column not tagged species", info
        return "row: record without species (species step)", f"t{h}"

    def agree(n_by, hit_by, pairs):
        """Agreement that beats chance. balanced: the exact hit rate averaged over the GT values (a mostly-'No' column
        does not agree with a mostly-'No' trait by luck); purity_ok: the values map one-to-one onto the GT's (codes),
        better than always guessing the GT's commonest value."""
        groups = [gv for gv, n in n_by.items() if n >= 2]
        n, hit = sum(n_by.values()), sum(hit_by.values())
        exact = hit / n if n else 0
        if len(n_by) > 10:
            balanced = exact
        elif len(groups) >= 2:
            balanced = sum(hit_by[gv] / n_by[gv] for gv in groups) / len(groups)
        else:
            balanced = exact if exact >= 0.9 and len(n_by) >= 1 and n >= 5 else 0
        by_x, gt_counts = defaultdict(Counter), Counter()
        for (x, gv), c in pairs.items():
            by_x[x][gv] += c
            gt_counts[gv] += c
        tot = sum(gt_counts.values())
        purity = sum(max(c.values()) for c in by_x.values()) / tot if tot else 0
        maj = max(gt_counts.values()) / tot if tot else 1
        # a mapping is a code: about one code per GT value, each shared by several species (unique names map onto
        # anything, and a correlated column such as a family name maps many values onto few)
        informative = (len(by_x) >= 2 and len(gt_counts) >= 2 and len(by_x) <= len(gt_counts) + 1
                       and len(by_x) <= 0.5 * tot)
        purity_ok = informative and purity >= 0.85 and purity >= maj + 0.5 * (1 - maj)
        return exact, balanced, purity, purity_ok

    def run_trait_match(gsv):
        """The run trait whose values agree with this GT trait's, species by species."""
        stats = {}
        for s, vs in gsv.items():
            for T, (raw, rv, _rows) in sp_traits.get(s, {}).items():
                st = stats.setdefault(T, {"raw": raw, "n": 0, "pairs": Counter(), "n_by": Counter(),
                                          "hit_by": Counter(), "multi_n": 0, "multi_hit": 0})
                st["n"] += 1
                h = bool(vs & rv)
                if len(vs) == 1:
                    gv = next(iter(vs))
                    st["n_by"][gv] += 1
                    st["hit_by"][gv] += h
                    if len(rv) == 1:
                        st["pairs"][(next(iter(rv)), gv)] += 1
                else:                                 # several values (specimens): the share of them the run has
                    st["multi_n"] += len(vs)
                    st["multi_hit"] += len(vs & rv)
        best = None
        for T, st in stats.items():
            cov = st["n"] / len(gsv)
            exact, balanced, purity, purity_ok = agree(st["n_by"], st["hit_by"], st["pairs"])
            if not st["n_by"] and st["multi_n"]:          # every species has several values (specimens)
                exact = balanced = st["multi_hit"] / st["multi_n"]
            key = max(balanced * cov, purity * cov * 0.99 if purity_ok else 0)
            cand = {"T": T, "raw": st["raw"], "cov": round(cov, 3), "exact": round(exact, 3),
                    "balanced": round(balanced, 3), "purity": round(purity, 3), "purity_ok": purity_ok,
                    "pairs": [[rv, gv, c] for (rv, gv), c in st["pairs"].most_common(5)]}
            if best is None or key > best[0]:
                best = (key, cand)
        return best[1] if best else None

    # a table and the continuation pages joined to it are searched as one table
    groups = {h: [h] + [j for j in d["joined"] if j in grids] for h, d in plan.items() if h in grids}
    grouped = {j for gl in groups.values() for j in gl}
    groups.update({k: [k] for k in grids if k not in grouped})

    def group_rows(raw_s, members):
        rb = rows_by_table(raw_s)
        for m in members:
            if rb.get(m) is not None:
                return (m, rb[m])
        return None

    def category_group(gsv, raw_of):
        values = sorted({v for vs in gsv.values() for v in vs})
        if not 2 <= len(values) <= 20:
            return None
        best = None
        for gk, members in groups.items():
            ncols = grids[gk].ncols
            srow = {s: group_rows(raw_of[s], members) for s in gsv}
            srow = {s: x for s, x in srow.items() if x is not None}
            if len(srow) < max(5, 0.5 * len(gsv)):
                continue
            found = {}
            for cc in range(ncols):
                cells = {s: N(_cell_text(grids[k], rr, cc)) for s, (k, rr) in srow.items()}
                vals = list(cells.values())
                # presence: a mark, or any score above zero (fuzzy-coded affinities 0 / 0.33 / 0.5 / 1)
                is_p = lambda x: x in PRESENT or (bool(NUM.fullmatch(x or "x")) and float(x) > 0)
                is_a = lambda x: x in ABSENT or (bool(NUM.fullmatch(x or "x")) and float(x) == 0)
                if sum(is_p(x) or is_a(x) for x in vals) < 0.9 * len(vals) or \
                        not any(is_p(x) for x in vals) or not any(is_a(x) for x in vals):
                    continue
                pres = {s for s, x in cells.items() if is_p(x)}
                for v in values:
                    has = {s for s in srow if v in gsv[s]}
                    tpc = len(has & pres)
                    if tpc < 3:
                        continue
                    f1 = 2 * tpc / (len(has) + len(pres))
                    if f1 >= 0.75 and f1 > found.get(v, (0, None))[0]:
                        found[v] = (f1, cc)
            if len({cc for _f, cc in found.values()}) >= 2 and (best is None or len(found) > len(best["cols"])):
                best = {"table": gk, "species": len(srow),
                        "cols": {v: [cc, round(f, 3)] for v, (f, cc) in found.items()}}
        return best

    def source_column(gsv, raw_of):
        best = None
        for gk, members in groups.items():
            ncols = grids[gk].ncols
            srow = {s: group_rows(raw_of[s], members) for s in gsv}
            srow = {s: x for s, x in srow.items() if x is not None}
            if len(srow) < max(3, 0.3 * len(gsv)):
                continue
            for cc in range(ncols):
                pairs, n_by, hit_by, n, multi_hit, multi_n = Counter(), Counter(), Counter(), 0, 0, 0
                for s, (k, rr) in srow.items():
                    cell = N(_cell_text(grids[k], rr, cc))
                    if not cell:
                        continue
                    n += 1
                    if len(gsv[s]) == 1:
                        gv = next(iter(gsv[s]))
                        n_by[gv] += 1
                        hit_by[gv] += cell == gv
                        pairs[(cell, gv)] += 1
                    else:
                        multi_n += 1
                        multi_hit += cell in gsv[s]
                if n < 3:
                    continue
                exact, balanced, purity, purity_ok = agree(n_by, hit_by, pairs)
                if not n_by and multi_n:
                    balanced = multi_hit / multi_n
                cov = n / len(gsv)
                score = max(balanced if balanced >= 0.6 else 0, purity * 0.98 if purity_ok else 0) * cov
                if score > (best["score"] if best else 0.25):
                    best = {"table": gk, "col": cc, "balanced": round(balanced, 3), "purity": round(purity, 3),
                            "cov": round(cov, 3), "score": round(score, 3), "rows": srow,
                            "pairs": [[c_, gv, m] for (c_, gv), m in pairs.most_common(5)]}
        return best

    def matrix_cell(s, vN):
        """Species across a table's head, categories down its rows: a row labelled with the GT value and a mark (or a
        score above zero) under the species."""
        for (k, rr, cc) in species_cells(s):
            if rr >= 4:
                continue
            g = grids[k]
            for r2 in range(rr + 1, g.nrows):
                if vN in [N(_cell_text(g, r2, c)) for c in range(min(2, g.ncols))]:
                    x = N(_cell_text(g, r2, cc))
                    if x in PRESENT or (NUM.fullmatch(x or "x") and float(x) > 0):
                        return (k, r2, cc)
        return None

    def value_source(trows):
        """For species the tables do not name (one-species papers): the column holding most of the GT values."""
        vals = Counter(N(g[F_VAL]) for g in trows if N(g[F_VAL]))
        if not vals:
            return None
        best = None
        for gk, members in groups.items():
            for cc in range(grids[gk].ncols):
                colvals = Counter()
                for m in members:
                    g = grids[m]
                    for rr in range(g.nrows):
                        x = N(_cell_text(g, rr, cc))
                        if x:
                            colvals[x] += 1
                rec_ = sum(min(c, colvals[v]) for v, c in vals.items()) / sum(vals.values())
                if rec_ >= 0.5 and (best is None or rec_ > best["recall"]):
                    best = {"table": gk, "col": cc, "recall": round(rec_, 3)}
        return best

    gt_by_trait, miss_by_trait = defaultdict(list), defaultdict(list)
    for g in G:
        gt_by_trait[g[F_TYPE]].append(g)
    for g in MI:
        miss_by_trait[g[F_TYPE]].append(g)
    traced, clusters = [], {}
    for t, mrows in miss_by_trait.items():
        trows = gt_by_trait[t]
        gsv, raw_of = defaultdict(set), {}
        for g in trows:
            gsv[N(g[F_ID])].add(N(g[F_VAL]))
            raw_of.setdefault(N(g[F_ID]), g[F_ID])
        rt = run_trait_match(gsv)
        src = source_column(gsv, raw_of)
        located = sum(1 for s_ in gsv if rows_by_table(raw_of[s_]))
        vsrc = value_source(trows) if located < 0.5 * len(gsv) else None
        rt_ok = bool(rt and rt["cov"] >= 0.5 and (rt["balanced"] >= 0.6 or rt["purity_ok"]))
        multi = sum(len(vs) >= 2 for vs in gsv.values()) / len(gsv)
        cat = category_group(gsv, raw_of)
        # category columns explain a trait when species carry several of its values (one column cannot), or when no
        # single column (the run's or the paper's) explains it
        use_cat = bool(cat) and (multi >= 0.15 or not (rt_ok or (src and src["score"] >= 0.5)))
        rt_src = None                                  # where the run's matching trait comes from
        if rt_ok:
            cols = Counter(tuple((prov(r) or [None, None])[0:2]) for s_ in gsv
                           for r in sp_traits.get(s_, {}).get(rt["T"], [None, set(), []])[2])
            if cols:
                kk, cc_ = cols.most_common(1)[0][0]
                if kk is not None:
                    rt_src = (kk, cc_)
        tN = N(t)
        name_printed = bool(tN) and tN in full_n
        ci = {"n_gt": len(trows), "n_missed": len(mrows), "name_printed": name_printed, "run_trait": rt, "category": cat,
              "use_category": use_cat, "multi": round(multi, 3), "run_source": list(rt_src) if rt_src else None,
              "value_source": vsrc, "species_located": located,
              "source": ({kk: vv for kk, vv in src.items() if kk != "rows"} | {
                  "header": ((plan.get(host.get(src["table"], -1)) or {}).get("cols") or {}).get(src["col"], ["?"])[0]})
                  if src else None}
        clusters[t] = ci
        for g in mrows:
            s, v = g[F_ID], g[F_VAL]
            sN, vN = N(s), N(v)
            rec = {"species": s, "trait": t, "value": v}
            if sN not in sp_rows:
                cause = "species"
            elif tN not in sp_traits[sN]:
                cause = "trait"
            elif vN in sp_traits[sN][tN][1]:
                cause = "copies"
            else:
                cause = "value"
            rec["cause"] = cause
            label, det = "", ""
            if cause == "species":
                cells = species_cells(s)
                from_rows = [r for (k, rr, _cc) in cells for r in by_row.get((host.get(k, k), rr), [])][:3]
                if from_rows:
                    rec["pred"] = [from_rows[0][F_ID], from_rows[0][F_TYPE], prov(from_rows[0])]
                    label = "species: its row was read, the name written differs"
                elif cells:
                    k, rr, cc = cells[0]
                    lab, det = why_no_species(k, rr, cc)
                    label = "species: " + lab
                else:
                    label = ("reach: species only in the text" if in_text(text_n, s)
                             else "reach: species not printed as the GT writes it")
            elif cause == "copies":
                label = "copies: the run wrote fewer copies of this value than the GT"
            elif use_cat:
                label = "shape: category columns (one 0/1 or score column per category) the GT folds into one trait"
                det = f"t{cat['table']} {cat['cols']}; species with several values {multi:.0%}"
            elif rt and rt["T"] != tN and rt["balanced"] >= 0.6 and rt["cov"] >= 0.5 and rt["T"] not in sp_traits[sN] \
                    and rt_src:
                k, cc = rt_src
                rr = rows_by_table(s).get(k)
                if rr is None:
                    joined = [j for j, h in host.items() if h == k]
                    rr_j = [(j, rows_by_table(s).get(j)) for j in joined if rows_by_table(s).get(j) is not None]
                    k, rr = rr_j[0] if rr_j else (k, None)
                if rr is None:
                    label = "row: the run's trait comes from a table that does not name this species"
                else:
                    label, det = why_no_row(k, cc, rr, s)
                det = (det + "; " if det else "") + f"the run has this trait as '{rt['raw']}' for other species"
            elif rt and rt["T"] != tN and rt["balanced"] >= 0.6 and rt["cov"] >= 0.5:
                label = ("name: right values under the run's own name (GT name printed)" if name_printed
                         else "name: right values under the run's own name (GT name not printed)")
                det = f"run trait '{rt['raw']}' agrees {rt['balanced']:.0%} (balanced) on {rt['cov']:.0%} of species"
                rows = sp_traits[sN].get(rt["T"], [None, set(), []])[2]
                if rows:
                    rec["pred"] = [rows[0][F_TYPE], rows[0][F_VAL], prov(rows[0])]
            elif rt and rt["purity_ok"] and rt["cov"] >= 0.5 and rt["T"] in sp_traits[sN]:
                r = nearest(sp_traits[sN][rt["T"]][2], v)
                pv = prov(r) or [None, None, None, r[F_VAL], r[F_VAL]]
                rec["pred"] = [r[F_TYPE], r[F_VAL], pv]
                pre = "value: " if rt["T"] == tN else "name+value: "
                label = pre + value_label(pv[3], pv[4], v)
                det = f"run trait '{rt['raw']}' maps one-to-one onto the GT values ({rt['purity']:.0%})"
            elif rt_ok and rt_src and rt["T"] not in sp_traits[sN]:
                k, cc = rt_src
                rr = rows_by_table(s).get(k)
                if rr is None:
                    rr_j = [(j, rows_by_table(s).get(j)) for j, h in host.items()
                            if h == k and rows_by_table(s).get(j) is not None]
                    k, rr = rr_j[0] if rr_j else (k, None)
                if rr is None:
                    label = "row: the run's trait comes from a table that does not name this species"
                else:
                    label, det = why_no_row(k, cc, rr, s)
                det = (det + "; " if det else "") + f"the run has this trait as '{rt['raw']}' for other species"
            elif cause == "value":
                r = nearest(sp_traits[sN][tN][2], v)
                pv = prov(r) or [None, None, None, r[F_VAL], r[F_VAL]]
                rec["pred"] = [r[F_TYPE], r[F_VAL], pv]
                label = "value: " + value_label(pv[3], pv[4], v)
            elif src and sN in src["rows"]:
                (k, rr), cc = src["rows"][sN], src["col"]
                at = by_cell.get((host.get(k, k), cc, rr), [])
                rec["src"] = [k, rr, cc]
                if at:
                    r = at[0]
                    rec["pred"] = [r[F_TYPE], r[F_VAL], prov(r)]
                    label = ("name: source cell read, written under another trait name" if N(r[F_VAL]) == vN
                             else "name+value: source cell read, other name, " + value_label(prov(r)[3], prov(r)[4], v))
                else:
                    label, det = why_no_row(k, cc, rr, s)
            else:
                exact_cells = [x for x in cells_by_val.get(vN, []) if rows_by_table(s).get(x[0]) == x[1]]
                mat = None if exact_cells else matrix_cell(s, vN)
                vcell = None
                if not exact_cells and not mat and vsrc:
                    vcell = next(((m, rr) for m in groups[vsrc["table"]] for rr in range(grids[m].nrows)
                                  if N(_cell_text(grids[m], rr, vsrc["col"])) == vN), None)
                if exact_cells:
                    k, rr, cc = exact_cells[0]
                    rec["src"] = [k, rr, cc]
                    at = by_cell.get((host.get(k, k), cc, rr), [])
                    if at:
                        r = at[0]
                        rec["pred"] = [r[F_TYPE], r[F_VAL], prov(r)]
                        label = "name: source cell read, written under another trait name"
                    else:
                        label, det = why_no_row(k, cc, rr, s)
                elif mat:
                    label = "shape: species across the head, the GT value a row label (a mark in the cell)"
                    det = f"t{mat[0]} row {mat[1]} column {mat[2]}"
                elif vcell:
                    (m, rr), cc = vcell, vsrc["col"]
                    rec["src"] = [m, rr, cc]
                    at = by_cell.get((host.get(m, m), cc, rr), [])
                    if at:
                        r = at[0]
                        rec["pred"] = [r[F_TYPE], r[F_VAL], prov(r)]
                        label = ("name: source cell read, written under another trait name" if N(r[F_VAL]) == vN
                                 else "name+value: source cell read, other name, " + value_label(prov(r)[3], prov(r)[4], v))
                    else:
                        label, det = why_no_row(m, cc, rr, s)
                    det = (det + "; " if det else "") + "species not printed in the table's rows (one-species table)"
                elif vN in heads:
                    label = "shape: GT value is a column name"
                elif cells_by_val.get(vN):
                    label = "reach: value in a table, not in a row naming the species"
                else:
                    it = in_text(text_n, v)
                    label = {True: "reach: value only in the text", False: "reach: value not printed",
                             None: "reach: short value, no table cell holds it"}[it]
            rec["label"], rec["detail"] = label, det
            traced.append(rec)
    result[p] = {"tp": tp, "fn": len(MI), "n_gt": len(G), "reassembly": same.get(p), "clusters": clusters,
                 "rows": traced}
    print(f"{p:24s} TP {tp:>6} FN {len(MI):>6}  {Counter(x['label'].split(':')[0] for x in traced).most_common(5)}",
          flush=True)

OUT.write_text(json.dumps({"made": time.strftime("%Y-%m-%d %H:%M"), "root": str(_paths.OUTPUT), "papers": result},
                          ensure_ascii=False, default=list), encoding="utf-8")
print(f"-> {OUT} ({time.time() - t1:.0f}s)")
