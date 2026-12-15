"""Scratch 2026-12-14: cell_shape on every text column with the header hidden and no code hint (cells only), compared
with the answers the reorder used (orgq_paths.jsonl). Writes probe_hidden.json."""
import json, time
import full_run_v24 as fr, column_tree as ct
O = "/home/ptrindade/model_tests/orgfilter/"
LATIN = ("latin_binomials", "single_latin_words")
prev = {}
for l in open(O + "orgq_paths.jsonl"):
    d = json.loads(l); p, t = d["seed"].rsplit("#", 1)
    for h, v in d["shapes"].items(): prev[(p, int(t), h)] = v
papers = sorted({k[0] for k in prev}); head = fr.head_runs(); client = ct.DecisionClient("nimble:9b-q4-gpu", 6)
out, t0 = [], time.time()
for p in papers:
    text = fr.crb.paper_inputs(fr._paths.PAPERS / p)[0].read_text(encoding="utf-8", errors="replace")
    for t, ctx in fr.tables_of(p, head):
        cols = [h for h in t.header_names if (p, t.table_index, str(h)) in prev]
        if not cols: continue
        st = lambda size, t=t, ctx=ctx: ct.table_state(t, text, tuple(ctx), size)
        qs = {f"q{i}": ct._question("cell_shape", "(header not shown)", ct.sample_values(t, h), "") for i, h in enumerate(cols)}
        a = client.ask(st, qs)
        for i, h in enumerate(cols):
            x = a.get(f"q{i}") or {}; ch = x.get("choice")
            out.append({"paper": p, "table": t.table_index, "header": str(h), "values": ct.sample_values(t, h)[:90],
                        "before": prev[(p, t.table_index, str(h))], "hidden": [ch, round(float((x.get("probabilities") or {}).get(ch, 0) or 0), 3)]})
    print(f"  {p} {len(out)} ({time.time()-t0:.0f}s)", flush=True)
json.dump(out, open(O + "probe_hidden.json", "w"), indent=1, ensure_ascii=False)
print("done", len(out))
