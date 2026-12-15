"""Scratch 2026-12-14: cell facts of columns nimble calls Latin that the code filter does not offer (no model)."""
import full_run_v24 as fr
import column_tree as ct

want = {("Ji2024", 2, "Species"), ("Xu2024", 0, "Species"), ("Noriega2023", 8, "Species"), ("Araujo2021", 3, "Bee species"),
        ("CamargoVanegas2024", 4, "Species"), ("Zhao2024", 11, "Species"), ("Scalercio2020", 1, "Species"),
        ("Torok2022", 4, "Taxa"), ("Fontanilla2019", 19, "800"), ("Renoz2020", 1, "20"),
        ("Eckert2023", 1, "Collembola Zululand"), ("Gibb2005", 1, "Species")}
head = fr.head_runs()
for p in sorted({w[0] for w in want}):
    seen = set()
    for t, ctx in fr.tables_of(p, head):
        dup = tuple(t.header_names) in seen
        seen.add(tuple(t.header_names))
        for h in t.header_names:
            if (p, t.table_index, str(h)) in want:
                f = ct.cell_facts(t, h)
                print(f"{p:18s} t{t.table_index:<3} {str(h)[:20]:20s} dup={dup} n={f['n']} num={f['numeric']:.2f} "
                      f"bin={f['binomial']:.2f} single={f['single_latin']:.2f} | {ct.sample_values(t, h)[:95]}")
