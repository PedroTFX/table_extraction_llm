"""Code only (scratch, 2026-12-14): the papers of the organism-filter test = papers whose tables have a family /
genus column (a rank header such as Family, Genus, Subfamily, Tribe, Order with >= 30% single Latin words, or
>= 30% of cells ending in a rank ending such as -idae, -inae, -ini, -aceae), plus Cao2024, plus every paper where
the change alters a question (changed_tables.json from measure_org.py). Writes set.json."""
import json
import re
from pathlib import Path

import full_run_v24 as fr
import column_tree as ct

O = Path.home() / "model_tests/orgfilter"
papers = [r["paper"] for r in json.load(open(Path.home() / "model_tests/e2e_pc3/score_bonsai_two_step.json"))
          if r["paper"] not in ("Harmon2013", "Normandin2017")]
RANK = re.compile(r"famil|\bgenus\b|\bgenera\b|\btribe|\border\b|suborder|subgenus|\bclass\b", re.I)
head = fr.head_runs()
fam = {}
for p in papers:
    if p not in head:
        continue
    for t, _ctx in fr.tables_of(p, head):
        if not t.columns:
            continue
        for h in t.header_names:
            f = ct.cell_facts(t, h)
            if not f["n"]:
                continue
            ends = sum(f["endings"].values()) / f["n"]
            if (RANK.search(str(h)) and f["single_latin"] >= 0.3) or ends >= 0.3:
                fam.setdefault(p, []).append(f"t{t.table_index} {str(h)[:30]}")
changed = json.load(open(O / "changed_tables.json"))["changed"]
S = sorted(set(fam) | {"Cao2024"} | set(changed))
json.dump({"famgen": fam, "set": S, "changed": changed}, open(O / "set.json", "w"), indent=1)
print(f"{len(fam)} papers with family/genus columns; {len(changed)} with changed questions; {len(S)} in the set")
for p in sorted(fam):
    print(f"  {p}: {fam[p]}")
print("outside the family/genus papers:", " ".join(sorted(set(S) - set(fam))))
