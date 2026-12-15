"""Scratch: flipped/leaked columns, their sample cells, and the paper's GT trait names (no model)."""
import json, openpyxl
import full_run_v24 as frv, column_tree as ct
want = {("Guariento2020",5):["DN3"],("Russo2017",3):["(no name, column 13)"],("Vidal2023",7):["Feve","abbr","catage","int.dis"],
        ("Cajaiba2022",5):["FS-5","FS-15"],("Vidal2023",1):["Species","Time since fire (years)"],("Gathof2022",4):["Taxon"],
        ("Renoz2020",0):["Gene","Product","Tm"],("Renoz2020",1):["Species","11","5"],("Fontanilla2019",20):["(no name, column 14)"],
        ("Torok2022",8):["(no name, column 1)"],("Braschler2021",3):["Studied group","Native plant richness"]}
head = frv.head_runs()
B="/home/ptrindade/model_tests/e2e_pc3/root_bonsai/full_run/tags/"; N="/home/ptrindade/model_tests/orgfilter/root_orgq/full_run/tags/"
for p in sorted({k[0] for k in want}):
    ws = openpyxl.load_workbook(f"/home/ptrindade/table_extraction_llm/data/un_processed_papers/{p}/{p}.xlsx", read_only=True).active
    it = ws.iter_rows(values_only=True); h = [str(x) for x in next(it)]; i = h.index("measurementType")
    gt = sorted({str(r[i]) for r in it if r[i]})
    print(f"\n### {p}: GT traits ({len(gt)}): {gt[:25]}")
    b, n = json.load(open(B+p+".json")), json.load(open(N+p+".json"))
    for t, ctx in frv.tables_of(p, head):
        for col in want.get((p, t.table_index), []):
            fb = b[str(t.table_index)]["fields"].get(col); fn = n[str(t.table_index)]["fields"].get(col)
            print(f"  t{t.table_index} {col!r}: {fb} -> {fn} | {ct.sample_values(t, col)[:110]}")
