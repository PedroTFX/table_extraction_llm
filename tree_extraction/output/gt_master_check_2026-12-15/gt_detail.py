"""Detail checks on the new GRIT masters (read-only). usage: python -I gt_detail.py <new dir> <repo dir>"""
import collections
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv += ["", ""]
NEW, REPO = sys.argv[1], sys.argv[2]
import importlib.util
spec = importlib.util.spec_from_file_location("gc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "gt_compare_lib.py"))
gc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gc)

OLDM = os.path.join(REPO, "data", "GRITTesting")
LOC = os.path.join(REPO, "data", "un_processed_papers")


def types(rows):
    return collections.Counter(d.get("measurementType", "") for d in rows)


def dates(rows):
    return [(gc.sp(d), d.get("measurementType", ""), k, v) for d in rows for k, v in d.items() if v.startswith("DATE(")]


# 1. dates and dropped trait types: new vs October copy vs ours
print("=== dates (cells stored as Excel dates): new / Oct copy / ours")
for m, local in [("Fontanilla2019", "Fontanilla2019"), ("Khayati2024", "Khayati2024"), ("M.Wang2021", "Wang2021_1"),
                 ("Leong2023", "Leong2023"), ("Wiescher2012", "Wiescher2012"), ("Wilker2022", "Wilker2022"),
                 ("Orlofsk2014", "Orlofsk2014"), ("Geraghty2007", "Geraghty2007")]:
    N = gc.load(os.path.join(NEW, m + ".xlsx"))
    O = gc.load(os.path.join(OLDM, m + ".xlsx"))
    L = gc.load(gc.gt_path(LOC, local))
    dn = dates(N)
    print(f"{m}: {len(dn)} / {len(dates(O)) if O is not None else 'n/a'} / {len(dates(L))}; e.g. {dn[:3]}")
    # what ours has in the same places
    lk = collections.defaultdict(list)
    for d in L:
        lk[(gc.sp(d), d.get("measurementType", ""))].append(d.get("measurementValue", ""))
    ex = []
    for s, t, k, v in dn[:4]:
        ex.append((s, t, v, lk.get((s, t), [])[:3]))
    print("   new date vs our values:", ex)

print()
print("=== trait types dropped or renamed since the October copy (new vs Oct), for changed papers")
for f in sorted(os.listdir(NEW)):
    if not f.endswith(".xlsx") or not os.path.exists(os.path.join(OLDM, f)):
        continue
    if open(os.path.join(OLDM, f), "rb").read() == open(os.path.join(NEW, f), "rb").read():
        continue
    name = f[:-5]
    local = gc.EXPLICIT.get(name) or gc.local_dirs.get(gc.key(name))
    if not local:
        print(f"{name}: grit-only, changed (not inspected)")
        continue
    N, O = gc.load(os.path.join(NEW, f)), gc.load(os.path.join(OLDM, f))
    tn, to = types(N), types(O)
    gone = {t: c for t, c in to.items() if t not in tn}
    added = {t: c for t, c in tn.items() if t not in to}
    cn, co = collections.Counter(map(gc.core, N)), collections.Counter(map(gc.core, O))
    print(f"{name}: rows Oct {len(O)} -> new {len(N)}; core rows changed {sum((cn - co).values())} new / {sum((co - cn).values())} gone"
          + (f"; types gone {gone}" if gone else "") + (f"; types added {added}" if added else ""))
