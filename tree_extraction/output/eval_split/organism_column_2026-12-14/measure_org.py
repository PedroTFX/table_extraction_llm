"""Code only, no model (scratch, 2026-12-14): on every table of the 80 tuning papers, compare the column tree's
organism-column options and cell facts with and without org_nodes, and list the papers with family / genus columns.
A table whose options and facts texts are all the same asks nimble exactly the same questions, so only the
changed tables can get other tags. Writes MEASURE.txt and changed_tables.json next to this file.
Run from src/v24 with the tag run's environment but no E2E_* flags (column_tree unpatched)."""
import json
import re
import sys
from pathlib import Path

import full_run_v24 as fr
import column_tree as ct

sys.path.insert(0, str(Path(__file__).parent))
import org_nodes  # noqa: E402

HERE = Path(__file__).parent
papers = [r["paper"] for r in json.load(open(Path.home() / "model_tests/e2e_pc3/score_bonsai_two_step.json"))
          if r["paper"] not in ("Harmon2013", "Normandin2017")]
new_facts = org_nodes.make_cell_facts(ct, ct.cell_facts)
new_cands = org_nodes.make_candidates(ct, new_facts)
RANK_HEAD = re.compile(r"famil|genus|genera|subfamil|tribe|subgenus|\border\b", re.I)

head = fr.head_runs()
out, changed, famgen = [], {}, {}
for p in papers:
    if p not in head:
        out.append(f"{p}: no head reader output")
        continue
    for t, _ctx in fr.tables_of(p, head):
        if not t.columns:
            continue
        hs = list(t.header_names)
        oc, nc = ct.organism_candidates(t), new_cands(t)
        fdiff, fg = [], []
        for h in hs:
            fo, fn = ct.cell_facts(t, h), new_facts(t, h)
            to, tn = ct.facts_text(fo), ct.facts_text(fn)
            if to != tn:
                fdiff.append((h, to.strip(), tn.strip()))
            if fo["n"] and (fo["single_latin"] >= 0.5 or (RANK_HEAD.search(str(h)) and fo["single_latin"] >= 0.3)):
                fg.append(h)
        if fg:
            famgen.setdefault(p, []).append((t.table_index, fg))
        if oc != nc or fdiff:
            changed.setdefault(p, []).append(t.table_index)
            out.append(f"{p} t{t.table_index}: options {oc} -> {nc}")
            for h, a, b in fdiff:
                out.append(f"     facts {h[:40]!r}: {a or '(none)'}  ->  {b}")

summary = [f"papers {len(papers)}; with family/genus columns {len(famgen)}; with changed tables {len(changed)} "
           f"({sum(len(v) for v in changed.values())} tables)",
           "changed papers outside the family/genus set: "
           + (", ".join(sorted(set(changed) - set(famgen))) or "none"),
           "", "FAMILY / GENUS COLUMNS (single Latin words >= 50%, or a rank header with >= 30%)"]
for p, v in sorted(famgen.items()):
    summary.append(f"  {p}: " + "; ".join(f"t{i} {[h[:25] for h in hs]}" for i, hs in v))
text = "\n".join(summary + ["", "CHANGED TABLES"] + out)
(HERE / "MEASURE.txt").write_text(text, encoding="utf-8")
(HERE / "changed_tables.json").write_text(json.dumps({"changed": changed, "famgen": sorted(famgen)}, indent=1))
print(text)
