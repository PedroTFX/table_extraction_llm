"""Rows the place split added or removed (scratch, no model): root_hab vs root_bonsai (12-11), per paper and trait.
Rows are compared whole; a trait counts as added when it has rows only in root_hab."""
import collections
import csv
import json
from pathlib import Path

H = Path.home() / "model_tests"
NEW = H / "habitat/root_hab/two_step"
OLD = H / "e2e_pc3/root_bonsai/two_step"
papers = [r["paper"] for r in json.load(open(H / "habitat/score_hab.json"))]


def rows(root, p):
    f = root / p / f"{p}.csv"
    if not f.exists():
        return collections.Counter()
    with open(f, encoding="utf-8") as fh:
        return collections.Counter(tuple(r) for r in csv.reader(fh))


tot_add = tot_rem = 0
for p in papers:
    a, b = rows(NEW, p), rows(OLD, p)
    add, rem = a - b, b - a
    if not add and not rem:
        continue
    na, nr = sum(add.values()), sum(rem.values())
    tot_add += na
    tot_rem += nr
    print(f"== {p}: +{na} rows, -{nr} rows")
    for lab, c in (("+", add), ("-", rem)):
        by = collections.Counter()
        ex = {}
        for r, n in c.items():
            if len(r) < 5 or r[0] == "basisOfRecord":
                continue
            k = (r[2], r[15] if len(r) > 15 else "")      # measurementType, verbatimLocality
            by[k] += n
            ex.setdefault(k, (r[1], r[4]))
        for (t, loc), n in by.most_common(8):
            sp, v = ex[(t, loc)]
            print(f"   {lab}{n:6d}  trait {t[:45]!r} locality {loc[:25]!r}  e.g. {sp[:30]!r} = {v[:40]!r}")
print(f"total +{tot_add} -{tot_rem}")
