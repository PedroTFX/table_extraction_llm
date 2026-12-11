"""
cell_breaks_check.py — what meaning.CELL_BREAKS changes (2026-12-11). NO MODEL CALLS; nothing in the pipeline is
switched: meaning.CELL_BREAKS stays off by default.

The meaning step looks up each abbreviation-like token of a column name in the paper text with the definition finders
(tables._ABBREV_SHAPES). The text keeps its table tags, and the finders read across them, so a term can run over
several cells (Wallon2024: 'Day (ActDay)' in Table 1 gave 'activity td td Multi-choice nominal td td Day').
CELL_BREAKS makes every table tag a clause break in the text the finders read. For every column of every table of the
papers (head reader's tables, the run root's tags), each token's candidates are listed with the tags as they are and
as breaks; every token whose candidate list changes is printed, with:
  - whether the column is a trait column (measurementType) in the run root, the only columns the meaning step asks;
  - the name the run root stored for it (full_run/meaning, full_run_v7/meaning), and whether that name used a
    candidate that goes away (then the name will change; a question whose options change may also answer differently)
Candidates holding a tag name as a word (td, tr, th, ...) are counted before and after.

    python cell_breaks_check.py [paper ...] [--out FILE]      (TREE_OUTPUT = the run root whose tags and names to read)
default papers: the tuning papers of output_frozen_109/tuning_summary.csv
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import _paths
import meaning
import full_run_v24 as frv

TAGWORD = re.compile(r"(?<![A-Za-z])(td|th|tr|tbody|thead|table)(?![A-Za-z])", re.I)


def cands(text, tok, on):
    was = meaning.CELL_BREAKS
    meaning.CELL_BREAKS = on
    try:
        return [c["term"] for c in meaning.token_candidates(text, tok)]
    finally:
        meaning.CELL_BREAKS = was


def stored_names(paper):
    out = {}
    for d in (frv.FULL / "meaning", frv.V7 / "meaning"):
        f = d / f"{paper}.json"
        if f.exists():
            for h, v in json.loads(f.read_text(encoding="utf-8")).items():
                out.setdefault(h, v)
    return out


def main(argv):
    out_path = None
    if "--out" in argv:
        i = argv.index("--out")
        out_path, argv = Path(argv[i + 1]), argv[:i] + argv[i + 2:]
    papers = argv or [ln.split(",")[0] for ln in
                      (_paths.SUB / "output_frozen_109" / "tuning_summary.csv").read_text(encoding="utf-8").splitlines()[1:]
                      if ln.strip()]
    head = frv.head_runs()
    st, changes = Counter(), []
    t0 = time.time()
    for p in papers:
        if p not in head:
            st["papers without head-reader tables"] += 1
            continue
        st["papers"] += 1
        text, used, seen = meaning.paper_text(p), stored_names(p), set()
        for t, fields, _org, _x in frv.base_plan(p, head):
            for col in t.columns:
                name = col.name
                if not name or name in seen:
                    continue
                seen.add(name)
                trait = fields.get(name) == "measurementType"
                for tok in meaning.tokens_of(name):
                    a, b = cands(text, tok, False), cands(text, tok, True)
                    st["tokens"] += 1
                    st["trait-column tokens"] += trait
                    st["old candidates"] += len(a)
                    st["new candidates"] += len(b)
                    st["old candidates with a tag word"] += sum(bool(TAGWORD.search(x)) for x in a)
                    st["new candidates with a tag word"] += sum(bool(TAGWORD.search(x)) for x in b)
                    if a == b:
                        continue
                    gone, new = [x for x in a if x not in b], [x for x in b if x not in a]
                    name_now = used.get(name, "")
                    hit = bool(trait and name_now and any(x in name_now for x in gone))
                    st["tokens changed"] += 1
                    st["tokens changed, trait column"] += trait
                    st["stored names that used a candidate that goes"] += hit
                    changes.append({"paper": p, "table": t.table_index, "name": name, "token": tok, "trait": trait,
                                    "stored": name_now, "name_changes": hit, "gone": gone, "new": new,
                                    "order_only": not gone and not new})
    L = [f"cell_breaks_check ({time.strftime('%Y-%m-%d')}); no model. meaning.CELL_BREAKS (table tags as clause breaks "
         f"in the text the definition finders read) against the text as given. Run root: {_paths.OUTPUT}. "
         f"{time.time() - t0:.0f}s.", ""]
    L += [f"  {k:48s} {v:>7}" for k, v in st.items()]
    L += ["", "CHANGES (trait columns first; 'stored' = the name the run root wrote; '=> NAME CHANGES' when it used a "
          "candidate that goes)", ""]
    for c in sorted(changes, key=lambda c: (not c["trait"], not c["name_changes"], c["paper"], c["table"])):
        L.append(f"{c['paper']} t{c['table']} | {c['name']!r} | token {c['token']!r} | "
                 f"{'trait column' if c['trait'] else 'not a trait column'}"
                 + (f" | stored {c['stored']!r}" if c["stored"] else "") + ("  => NAME CHANGES" if c["name_changes"] else ""))
        if c["order_only"]:
            L.append("      same candidates, another order")
        for x in c["gone"]:
            L.append(f"      - {x!r}")
        for x in c["new"]:
            L.append(f"      + {x!r}")
    rep = "\n".join(L) + "\n"
    if out_path:
        out_path.write_text(rep, encoding="utf-8")
        out_path.with_suffix(".json").write_text(json.dumps({"stats": st, "changes": changes}, ensure_ascii=False,
                                                            indent=1), encoding="utf-8")
    print(rep if len(rep) < 20000 else "\n".join(L[:len(st) + 3]) + f"\n... {len(changes)} changes -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
