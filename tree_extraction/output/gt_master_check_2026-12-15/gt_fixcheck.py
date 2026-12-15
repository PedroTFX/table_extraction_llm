"""Per-fix check, tolerant of renamed traits and author-stripped names (read-only).
usage: python -I gt_fixcheck.py <new dir> <repo dir> <out json>"""
import collections
import csv
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
import importlib.util
spec = importlib.util.spec_from_file_location("gc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "gt_compare_lib.py"))
gc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gc)

NEW, REPO, OUTJ = sys.argv[1], sys.argv[2], sys.argv[3]
FIXES = os.path.join(REPO, "tree_extraction", "output", "gt_fix_rescore", "GT_FIXES_2026-12-01.csv")
MASTER = {"Wang2021": "B.Wang2021", "Wang2021_1": "M.Wang2021", "Borges2024": "Borges2021",
          "Orr2024": "Orr(2024)", "OsorioCanadas2018": "Osorio-Canadas2018", "Sultaire2021": "Sultaire_2021",
          "GarciaAtencia2024": "GarcíaAtencia2024", "Tonelli2021": "Tonelli2021_Mariana"}


def short(s):
    w = re.sub(r"[^A-Za-z0-9. ]", " ", s).split()
    return " ".join(w[:2]).lower()


def master_path(local):
    m = MASTER.get(local, local)
    for d in (NEW, os.path.join(NEW, "Uploaded")):
        p = os.path.join(d, m + ".xlsx")
        if os.path.exists(p):
            return p
    return None


by_paper = collections.defaultdict(list)
for r in csv.DictReader(open(FIXES, encoding="utf-8")):
    if r.get("paper") and r.get("change"):
        by_paper[r["paper"]].append(r)

out = {}
for paper, fx in sorted(by_paper.items()):
    mp = master_path(paper)
    if not mp:
        out[paper] = {"master": None, "fixes": len(fx)}
        continue
    N = gc.load(mp)
    L = gc.load(gc.gt_path(gc.LOC, paper))
    idx_n, idx_l = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for rows, idx in ((N, idx_n), (L, idx_l)):
        for d in rows:
            idx[short(gc.sp(d))][d.get("measurementValue", "")] += 1
    st = collections.Counter()
    bad = []
    for r in fx:
        if r["change"] != "value":
            continue
        s = short(r["species"])
        old, new = gc.vnorm(r["old"]), gc.vnorm(r["new"])
        cn, cl = idx_n.get(s, collections.Counter()), idx_l.get(s, collections.Counter())
        if not cn:
            res = "species not found in master"
        elif cn[new] >= cl[new] and cn[old] <= cl[old]:
            res = "fixed"
        elif cn[old] > cl[old]:
            res = "old value still there"
        else:
            res = "new value missing"
        st[res] += 1
        if res != "fixed" and len(bad) < 12:
            dates = [v for v in cn if v.startswith("DATE(")]
            bad.append({"species": r["species"], "trait": r["trait"], "old": r["old"], "paper_value": r["new"],
                        "result": res, "master_dates_for_species": dates[:3]})
    out[paper] = {"master": os.path.relpath(mp, NEW), "value_fixes": sum(st.values()),
                  "other_fixes": collections.Counter(r["change"] for r in fx if r["change"] != "value"),
                  "status": dict(st), "not_fixed": bad}
    print(f"{paper:20s} {out[paper]['master']:28s} value fixes {sum(st.values()):4d} {dict(st)}"
          + (f"  other: {dict(out[paper]['other_fixes'])}" if out[paper]['other_fixes'] else ""))
json.dump(out, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=dict)
