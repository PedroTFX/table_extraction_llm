"""Organism-column options from a role question (scratch test 2026-12-14, 'Stage A'), and the wording control.

E2E_ROLE=1   Before the table-level questions, nimble answers one role question per eligible text column: what the
             column does in identifying what each row is about. The header and full cells (sampled from the start,
             middle and end of the column) are shown, with neutral counts (non-empty cells, distinct values, the most
             frequent value) and no Latin-name facts. Columns it calls focal_organism, organism_name_component or
             higher_taxonomic_group become the options of the existing organism-column question (header order, at
             most 10); none -> 'none' without a question, as before. No regex filter. The existing organism question,
             the column walk and v4 are unchanged. Answers go to $E2E_ROLE_LOG (jsonl).
             Eligible: non-empty, under NUMERIC_MIN numbers, and some cell with two letters in a row (columns of
             marks such as 'X', '+', '*' are not asked).
E2E_NONEWORD=1  Control: the existing organism question's 'none' option reworded, same meaning; nothing else changes.
"""
import collections
import json
import os
import re

OFFER = ("focal_organism", "organism_name_component", "higher_taxonomic_group")
ROLE_OPTIONS = {
    "focal_organism": "the column names what each row is about, the organism whose characteristics or records the "
                      "row gives: a species, a morphospecies, a numbered or coded taxon, or a group when the rows are "
                      "groups, written in any form",
    "organism_name_component": "the column gives only part of that organism's name, the rest printed in another "
                               "column (for example the genus here and the species epithet beside it)",
    "higher_taxonomic_group": "the column names a larger group (genus, tribe, family, order, class) that the row's "
                              "organism belongs to, printed beside the column that names the organism itself",
    "associated_organism": "the column names another organism linked to the row's organism, such as a host, a prey, "
                           "a food plant, a parasite or a partner",
    "not_organism_identity": "the column holds something else: a trait or category value, a measurement, a place, a "
                             "date, a method, a sample or site label, a statistic, a reference or a note",
    "unsure": "the header and the cells do not show which of these the column is",
}
NONE_REWORDED = ("None of the columns names it: the rows are not organisms (they are sites, samples or results), or "
                 "the entire table describes a single organism that the caption or the text names.")
_LETTERS = re.compile(r"[^\W\d_]{2,}")
_BLANK = {"-", "–", "—", "?", "NA", "na"}


def _cells(table, h):
    cells = [re.sub(r"\s+", " ", str(c or "")).strip() for c in table.column_values(h)]
    return [c for c in cells if c and c not in _BLANK]


def eligible(m, table, h):
    f = m.cell_facts(table, h)
    return bool(f["n"]) and f["numeric"] < m.NUMERIC_MIN and any(_LETTERS.search(c) for c in _cells(table, h))


def evidence(table, h, k=8, width=60):
    cells = _cells(table, h)
    n = len(cells)
    picks, seen = [], set()
    idx = sorted({round(i * (n - 1) / (k - 1)) for i in range(k)}) if n > 1 else [0]
    for i in idx + list(range(n)):                 # spread over the column, then fill in order
        v = cells[i][:width]
        if v.lower() not in seen:
            seen.add(v.lower())
            picks.append(v)
        if len(picks) >= k:
            break
    cnt = collections.Counter(c.lower() for c in cells)
    top, top_n = cnt.most_common(1)[0]
    shown = next(c for c in cells if c.lower() == top)[:width]
    counts = f"{n} non-empty cells, {len(cnt)} distinct values"
    if top_n > 1:
        counts += f"; the most frequent, '{shown}', appears {top_n} times"
    return "; ".join(f"'{v}'" for v in picks), counts


def role_question(table, h):
    vals, counts = evidence(table, h)
    text = (f"The column '{h}' of this table. Some of its cells, taken from the start, middle and end of the column: "
            f"{vals}. Counted in code: {counts}. What does this column do in identifying what each row of the table "
            f"is about? Judge from what the cells hold and how they relate to the rest of the table; the header is "
            f"a label, not the answer.")
    return {"type": "choice", "instructions": text, "criteria": dict(ROLE_OPTIONS)}


def apply_role(m):
    orig_classify, orig_cands = m.classify_table, m.organism_candidates

    def classify_table(table, paper_text, client, table_context=True, explore=m.EXPLORE,
                       max_cols=m.MAX_COLS, seed="", extra_context=()):
        roles = {}
        if table_context:
            cols = [h for h in table.header_names if eligible(m, table, h)]
            if cols:
                base = lambda size: m.table_state(table, paper_text, tuple(extra_context), size)
                ans = client.ask(base, {f"q{i}": role_question(table, h) for i, h in enumerate(cols)})
                for i, h in enumerate(cols):
                    a = ans.get(f"q{i}") or {}
                    ch = a.get("choice")
                    roles[h] = (ch, round(float((a.get("probabilities") or {}).get(ch, 0) or 0), 3))
        offer = [h for h in table.header_names if (roles.get(h) or (None,))[0] in OFFER]
        m.organism_candidates = lambda _t, limit=10: offer[:limit]
        try:
            r = orig_classify(table, paper_text, client, table_context=table_context, explore=explore,
                              max_cols=max_cols, seed=seed, extra_context=extra_context)
        finally:
            m.organism_candidates = orig_cands
        log = os.environ.get("E2E_ROLE_LOG")
        if log:
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"seed": seed, "roles": {str(h): v for h, v in roles.items()},
                                     "evidence": {str(h): evidence(table, h)[1] for h in roles},
                                     "code_options": [str(h) for h in orig_cands(table)],
                                     "role_options": [str(h) for h in offer[:10]],
                                     "organism_column": r.get("organism_column"),
                                     "greedy": {str(h): v for h, v in r["greedy"].items()},
                                     "paths": {str(h): v for h, v in r["paths"].items()}},
                                    ensure_ascii=False) + "\n")
        return r

    m.classify_table = classify_table


def apply_noneword(m):
    m.ORGANISM_COLUMN["none"] = NONE_REWORDED
