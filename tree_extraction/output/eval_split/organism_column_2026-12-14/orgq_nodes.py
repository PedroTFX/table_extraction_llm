"""Organism-column options picked by nimble (scratch test, 2026-12-14; user: the single-word test must mean Latin,
and testing Latin in code is hard, so nimble judges).

Before the table-level questions, nimble answers the column tree's own cell_shape question, unchanged (code's cell
facts included), for every text column (non-empty, under NUMERIC_MIN numbers), with the table description and the
head reader's context only - no organism-column line yet. The organism-column options are the columns it calls
latin_binomials or single_latin_words, in header order; none called Latin -> 'none' without a question, as before.
Everything else in classify_table is unchanged: the column walk re-asks cell_shape with the organism context, so the
only change is which columns are offered as the organism column.

apply(m) patches column_tree.classify_table. Each table's answers go to $E2E_ORGQ_LOG (jsonl) when set."""
import json
import os

LATIN = ("latin_binomials", "single_latin_words")


def apply(m):
    orig_classify, orig_cands = m.classify_table, m.organism_candidates

    def classify_table(table, paper_text, client, table_context=True, explore=m.EXPLORE,
                       max_cols=m.MAX_COLS, seed="", extra_context=()):
        shapes = {}
        if table_context:
            cols = []
            for h in table.header_names:
                f = m.cell_facts(table, h)
                if f["n"] and f["numeric"] < m.NUMERIC_MIN:
                    cols.append((h, f))
            if cols:
                base = lambda size: m.table_state(table, paper_text, tuple(extra_context), size)
                qs = {f"q{i}": m._question("cell_shape", h, m.sample_values(table, h),
                                           m.facts_text(f) + m.header_text(h))
                      for i, (h, f) in enumerate(cols)}
                ans = client.ask(base, qs)
                for i, (h, f) in enumerate(cols):
                    a = ans.get(f"q{i}") or {}
                    ch = a.get("choice")
                    shapes[h] = (ch, round(float((a.get("probabilities") or {}).get(ch, 0) or 0), 3))
        latin = [h for h in table.header_names if (shapes.get(h) or (None,))[0] in LATIN]
        m.organism_candidates = lambda _t, limit=10: latin[:limit]
        try:
            r = orig_classify(table, paper_text, client, table_context=table_context, explore=explore,
                              max_cols=max_cols, seed=seed, extra_context=extra_context)
        finally:
            m.organism_candidates = orig_cands
        log = os.environ.get("E2E_ORGQ_LOG")
        if log:
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"seed": seed, "shapes": {str(h): v for h, v in shapes.items()},
                                     "code_options": [str(h) for h in orig_cands(table)],
                                     "nimble_options": [str(h) for h in latin[:10]],
                                     "organism_column": r.get("organism_column"),
                                     "greedy": {str(h): v for h, v in r["greedy"].items()},
                                     "paths": {str(h): v for h, v in r["paths"].items()}},
                                    ensure_ascii=False) + "\n")
        return r

    m.classify_table = classify_table
