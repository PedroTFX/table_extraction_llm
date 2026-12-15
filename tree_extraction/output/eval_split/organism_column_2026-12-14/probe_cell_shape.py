"""Probe (scratch, 2026-12-14): can nimble tell scientific names from ordinary words better than the code filter?
For every column the code filter offers today as an organism-column option (>= 30% two-word Latin names, or >= 50%
single capitalised words), plus Cao2024 t7 'Species' (a control the filter leaves out), ask the column tree's existing
cell_shape question, unchanged, as it would be asked BEFORE the organism-column decision (table description with the
table's own context lines only). Two variants per column: with the code's cell-facts hint (as in production) and
without it. Writes probe_cell_shape.json / .txt next to this file. Same table dedup as the tag stage."""
import json
import time
from pathlib import Path

import full_run_v24 as fr
import column_tree as ct

O = Path.home() / "model_tests/orgfilter"
papers = [r["paper"] for r in json.load(open(Path.home() / "model_tests/e2e_pc3/score_bonsai_two_step.json"))
          if r["paper"] not in ("Harmon2013", "Normandin2017")]
head = fr.head_runs()
client = ct.DecisionClient("nimble:9b-q4-gpu", 6)


def ask(state, qs):
    for attempt in range(3):
        try:
            return client.ask(state, qs)
        except RuntimeError as err:
            if attempt == 2 or "llama-server" not in str(err):
                raise
            time.sleep(30)


rows, t0 = [], time.time()
for p in papers:
    if p not in head:
        continue
    text = fr.crb.paper_inputs(fr._paths.PAPERS / p)[0].read_text(encoding="utf-8", errors="replace")
    seen = set()
    for t, ctx in fr.tables_of(p, head):
        if not t.columns or tuple(t.header_names) in seen:
            continue
        seen.add(tuple(t.header_names))
        cols = []
        for h in t.header_names:
            f = ct.cell_facts(t, h)
            if not f["n"] or f["numeric"] >= ct.NUMERIC_MIN:
                continue
            rule = ("binomial" if f["binomial"] >= 0.3 else "single" if f["single_latin"] >= 0.5 else
                    "control" if (p, t.table_index, h) == ("Cao2024", 7, "Species") else None)
            if rule:
                cols.append((h, f, rule))
        if not cols:
            continue
        state = lambda size, t=t, ctx=ctx: ct.table_state(t, text, tuple(ctx), size)
        out = {}
        for variant in ("facts", "nofacts"):
            qs = {f"q{i}": ct._question("cell_shape", h, ct.sample_values(t, h),
                                        (ct.facts_text(f) + ct.header_text(h)) if variant == "facts" else "")
                  for i, (h, f, rule) in enumerate(cols)}
            out[variant] = ask(state, qs)
        for i, (h, f, rule) in enumerate(cols):
            r = {"paper": p, "table": t.table_index, "header": str(h), "values": ct.sample_values(t, h),
                 "rule": rule, "binomial": round(f["binomial"], 2), "single": round(f["single_latin"], 2)}
            for variant in ("facts", "nofacts"):
                a = out[variant].get(f"q{i}") or {}
                pr = a.get("probabilities") or {}
                r[variant] = a.get("choice")
                r[variant + "_p"] = round(float(pr.get(a.get("choice"), 0) or 0), 2)
            rows.append(r)
    print(f"  {p:22s} {len(rows)} columns so far ({time.time() - t0:.0f}s)", flush=True)

(O / "probe_cell_shape.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
lines = [f"{r['rule']:8s} {r['paper']:20s} t{r['table']:<3} {r['header'][:32]:32s} "
         f"facts={r['facts']}({r['facts_p']}) nofacts={r['nofacts']}({r['nofacts_p']}) | {r['values'][:90]}"
         for r in sorted(rows, key=lambda r: (r["rule"], r["paper"], r["table"]))]
(O / "probe_cell_shape.txt").write_text("\n".join(lines), encoding="utf-8")
print(f"done: {len(rows)} columns in {time.time() - t0:.0f}s")
