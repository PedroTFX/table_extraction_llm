"""inventory_table_test.py — 2026-12-12 scratch, READ-ONLY: what the legend inventory's reader writes when a wide table is
cut into inventory passages, for tables that define value codes (real) and tables that define nothing (empty, the false
finds of the two nimble questions). Same units as legend_inventory.units() makes for small tables (10-row pieces,
cells joined by ' | '), same batches, same pass A (decoder.ORGANISE) and pass C (decoder_v2.UNCODED), same boundary
check (an entry is kept only if its code and term are printed in one unit). Pass B (labels) is not run.
usage (cwd tree_extraction/src/v24): python inventory_table_test.py <reader tag> <out json>
"""
import contextlib
import io
import json
import re
import sys
import time
import os

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import decoder as v1
import decoder_v2 as v2
import legend_inventory as li
import head_to_table as h2t

v1.GEMMA = sys.argv[1]
OUT = sys.argv[2]
MAX_ROWS = 200
REAL = ["Cajaiba2022:4", "Cajaiba2023:7", "Cao2024:2", "Gathof2022:0", "Kratschmer2019:1", "Kratschmer2019:8",
        "Kratschmer2019:9", "Uemori2022:1", "Vidal2023:16", "Viza2023:6", "Wallon2024:0", "Wallon2024:1",
        "Eckert2023:4", "Eckert2023:6", "Ibarra2021:2", "Tonelli2021:5", "CamargoVanegas2024:1", "Vidal2023:17",
        "Guareschi2015:2", "Pessoa2017:1", "Schirmel2012:0", "Forrest2015:0"]
EMPTY = ["Arnan2012:5", "CamargoVanegas2024:19", "CamargoVanegas2024:29", "Cappellari2022:3", "Cappellari2022:4",
         "Cecala2021:2", "Espinosa2023:7", "Fontanilla2019:4", "GibbParr2013:2", "Graf2021:8", "Graf2021:9",
         "Keller1998:0", "Laha2020:3", "Laha2020:4", "Leong2023:4", "Oliveira2022:14", "Tonelli2021:0", "Tonelli2021:7",
         "Vidal2023:21", "Vidal2023:23", "Wijas2021:11", "AmbspergTraun1991:2", "AmbspergTraun1991:3", "Araujo2021:0",
         "Cajaiba2022:0", "Cajaiba2023:0", "Cao2024:3", "Dejean2019:0", "Derhe2016:5", "Fiedler2021:4",
         "Guareschi2015:9", "Heiva2013:1", "Korosi2022:2", "Kratschmer2019:7", "Noriega2023:1", "Torok2022:0",
         "Torok2022:2", "Tsai2020:0", "Wijas2021:4"]


def table_units(g, j):
    lines = []
    for r in range(min(g.nrows, MAX_ROWS)):
        cells = [" ".join(str(g.at(r, c).text).split()) for c in range(g.ncols)
                 if g.at(r, c) and (g.at(r, c).r, g.at(r, c).c) == (r, c) and str(g.at(r, c).text or "").strip()]
        if cells:
            lines.append(" | ".join(cells))
    return [{"id": f"u{i // li.TABLE_LINES}", "kind": f"table {j}", "text": "\n".join(lines[i:i + li.TABLE_LINES])}
            for i in range(0, len(lines), li.TABLE_LINES)]


out, grids, t0 = [], {}, time.time()
for group, items in (("real", REAL), ("empty", EMPTY)):
    for it in items:
        p, j = it.split(":")[0], int(it.split(":")[1])
        if p not in grids:
            with contextlib.redirect_stdout(io.StringIO()):
                grids[p] = h2t.grids_of(p)
        g = grids[p][j]
        us = table_units(g, j)
        kept, dropped, named = [], [], []
        for b in li.batches(us):
            text = li.render(b)
            for e in v1.gemma(v1.ORGANISE.format(passages=text)):
                e = {k: " ".join(str(e.get(k) or "").split()) for k in ("variable", "code", "term")}
                v2.strip_own_code(e)
                uid = li.grounded(e, b) if e["code"] and e["term"] else None
                (kept if uid else dropped).append(e)
            for e in v2._chat(v2.UNCODED.format(passages=text), v2.UNCODED_SCHEMA, "categories"):
                lab = " ".join(str(e.get("label") or "").split())
                c = {"variable": " ".join(str(e.get("variable") or "").split()), "code": "", "label": lab}
                if lab and re.search(r"[^\W\d_]{3,}", lab) and li.grounded(c, b, uncoded=True):
                    named.append(c)
        rec = {"group": group, "paper": p, "table": j, "nrows": g.nrows, "ncols": g.ncols, "units": len(us),
               "chars": sum(len(u["text"]) for u in us), "coded": kept, "dropped": dropped, "named": named}
        out.append(rec)
        print(f"{group:5s} {p:20s} t{j:<3} {g.nrows:>4}x{g.ncols:<3} units {len(us):3d}  coded kept {len(kept):3d} "
              f"dropped {len(dropped):3d}  named {len(named):3d}  e.g. "
              + "; ".join(f"{e['code']}={e['term'][:30]}" for e in kept[:3]), flush=True)
        json.dump(out, open(OUT, "w"), ensure_ascii=False)
v1.unload(v1.GEMMA)
for group in ("real", "empty"):
    rs = [r for r in out if r["group"] == group]
    print(f"{v1.GEMMA} {group}: {len(rs)} tables, {sum(r['chars'] for r in rs)} chars, coded kept "
          f"{sum(len(r['coded']) for r in rs)} (tables with any: {sum(bool(r['coded']) for r in rs)}), dropped "
          f"{sum(len(r['dropped']) for r in rs)}, named kept {sum(len(r['named']) for r in rs)}")
print(f"{time.time() - t0:.0f}s")
