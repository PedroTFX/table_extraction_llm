"""Rebuild, without asking the model, the table-level question nimble saw for one table
(table_kind + organism_column), exactly as the tag stage builds it, and print the cell facts
of every candidate column. Usage (cwd src/v24, same env as the tag run): show_org_q.py <paper> <table_index>"""
import json
import sys

import full_run_v24 as fr
import column_tree as ct


class Stop(Exception):
    pass


class ShowClient:
    """Stands in for DecisionClient: prints the first request (the table-level one) and stops."""
    def ask(self, state, qs):
        print("=" * 30, "TABLE DESCRIPTION (largest size, as sent first)")
        print(state(0))
        print("=" * 30, "QUESTIONS")
        for k, q in qs.items():
            print(f"--- {k}: {q['instructions']}")
            for opt, desc in q["criteria"].items():
                print(f"    [{opt}] {desc}")
        raise Stop


paper, idx = sys.argv[1], int(sys.argv[2])
head = fr.head_runs()
text = fr.crb.paper_inputs(fr._paths.PAPERS / paper)[0].read_text(encoding="utf-8", errors="replace")
for t, ctx in fr.tables_of(paper, head):
    if t.table_index != idx:
        continue
    print("headers:", t.header_names)
    for h in t.header_names:
        f = ct.cell_facts(t, h)
        print(f"  {h!r}: n={f['n']} binomial={f['binomial']:.2f} single_latin={f['single_latin']:.2f} "
              f"numeric={f['numeric']:.2f} endings={dict(f['endings'])} -> facts:{ct.facts_text(f)!r}")
    print("organism candidates:", ct.organism_candidates(t))
    try:
        ct.classify_table(t, text, ShowClient(), table_context=True, seed=f"{paper}#{idx}",
                          extra_context=ctx, max_cols=max(ct.MAX_COLS, len(t.header_names)))
    except Stop:
        pass
    break
else:
    print("table not found")
