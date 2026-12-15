"""Compare the new GRIT master GT files against our local GT (fixed 2026-12-01) and the
pre-fix backup. Read-only: writes a JSON + text report next to this script.

usage: python -I gt_compare.py <new master dir> <repo dir> <out dir>
"""
import collections
import csv
import datetime
import json
import os
import re
import sys
import unicodedata

import openpyxl

NEW, REPO, OUT = sys.argv[1:4]
OLDM = os.path.join(REPO, "data", "GRITTesting")
LOC = os.path.join(REPO, "data", "un_processed_papers")
BAK = os.path.join(REPO, "data", "backup", "gt_before_fix_2026-12-01", "un_processed_papers")
FIXES = os.path.join(REPO, "tree_extraction", "output", "gt_fix_rescore", "GT_FIXES_2026-12-01.csv")

EXPLICIT = {"B.Wang2021": "Wang2021", "M.Wang2021": "Wang2021_1", "V.Gomez2022": "Gomez2022",
            "Borges2021": "Borges2024", "McDonald2021": "MacDonald2021", "shi_2022 (1)": "Shi2022",
            "Tonelli2021_Mariana": "Tonelli2021", "Pessoa2017_Mariana": "Pessoa2017",
            "Orr(2024)": "Orr2024", "Wolfling2020": "Wölfling2020"}


def key(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s.lower())


def hnorm(h):
    return re.sub(r"\s+", "", str(h or "").replace("\xa0", " "))


def vnorm(v):
    if v is None:
        return ""
    if isinstance(v, datetime.datetime):
        return f"DATE({v.year}-{v.month:02d}-{v.day:02d})"
    if isinstance(v, (int, float)):
        return f"{float(v):.10g}"
    s = " ".join(str(v).replace("\xa0", " ").split())
    try:
        if re.fullmatch(r"[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?", s):
            return f"{float(s):.10g}"
    except ValueError:
        pass
    return s


def load(path):
    if not path or not os.path.exists(path):
        return None
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = ws.iter_rows(values_only=True)
        for i, r in enumerate(rows):
            hs = [hnorm(x) for x in r]
            if "measurementType" in hs:
                out = []
                for rr in rows:
                    if rr is None or all(x is None or str(x).strip() == "" for x in rr):
                        continue
                    d = {hs[j]: vnorm(rr[j]) for j in range(min(len(hs), len(rr))) if hs[j]}
                    out.append(d)
                wb.close()
                return out
            if i > 6:
                break
    wb.close()
    return []


def sp(d):
    return d.get("verbatimIdentification") or d.get("scientificName") or ""


def core(d):
    return (sp(d), d.get("measurementType", ""), d.get("measurementValue", ""))


def gt_path(base, paper):
    if not os.path.isdir(os.path.join(base, paper)):
        return None
    p = os.path.join(base, paper, paper + ".xlsx")
    if os.path.exists(p):
        return p
    xs = [f for f in os.listdir(os.path.join(base, paper))
          if f.endswith(".xlsx") and "_S" not in f and not f.startswith("~")]
    return os.path.join(base, paper, xs[0]) if xs else None


local_dirs = {key(d): d for d in os.listdir(LOC) if os.path.isdir(os.path.join(LOC, d))}
masters = []
for f in sorted(os.listdir(NEW)):
    if f.endswith(".xlsx"):
        masters.append((f[:-5], os.path.join(NEW, f), False))
up = os.path.join(NEW, "Uploaded")
if os.path.isdir(up):
    for f in sorted(os.listdir(up)):
        if f.endswith(".xlsx"):
            masters.append((f[:-5], os.path.join(up, f), True))

fixes = collections.defaultdict(list)
for r in csv.DictReader(open(FIXES, encoding="utf-8")):
    if r.get("paper") and r.get("species") is not None:
        fixes[r["paper"]].append(r)

report = {}
for name, path, uploaded in masters:
    local = EXPLICIT.get(name) or local_dirs.get(key(name))
    old_path = os.path.join(OLDM, os.path.basename(path))
    same_as_old = os.path.exists(old_path) and open(old_path, "rb").read() == open(path, "rb").read()
    rec = {"master": name, "uploaded_folder": uploaded, "local": local,
           "byte_identical_to_oct_copy": same_as_old, "in_oct_copy": os.path.exists(old_path)}
    report[name] = rec
    if not local:
        continue                                  # grit-only: counts only below
    N = load(path)
    L = load(gt_path(LOC, local))
    B = load(gt_path(BAK, local)) if os.path.isdir(os.path.join(BAK, local)) else None
    rec["rows"] = {"new": len(N or []), "local": len(L or []), "before_fix": len(B) if B is not None else None}
    if N is None or L is None:
        continue
    cn, cl = collections.Counter(map(core, N)), collections.Counter(map(core, L))
    only_n, only_l = cn - cl, cl - cn
    rec["core_only_new"] = sum(only_n.values())
    rec["core_only_local"] = sum(only_l.values())
    rec["types_only_new"] = collections.Counter(k[1] for k in only_n.elements()).most_common(8)
    rec["types_only_local"] = collections.Counter(k[1] for k in only_l.elements()).most_common(8)
    rec["dates_new"] = sum(1 for d in N for v in d.values() if v.startswith("DATE("))
    rec["dates_local"] = sum(1 for d in L for v in d.values() if v.startswith("DATE("))
    rec["species_only_new"] = sorted({sp(d) for d in N} - {sp(d) for d in L})[:12]
    rec["species_only_local"] = sorted({sp(d) for d in L} - {sp(d) for d in N})[:12]
    rec["examples_only_new"] = [list(k) for k in list(only_n.elements())[:6]]
    rec["examples_only_local"] = [list(k) for k in list(only_l.elements())[:6]]
    # the 12-01 fixes: per (species, trait) group, is the new master's value multiset
    # the same as ours (fixed), the same as before the fix (not fixed), or different?
    fx = fixes.get(local, [])
    if fx and B is not None:
        groups = set()
        for r in fx:
            groups.add((r["species"], r["trait"]))
            if r["change"] == "trait":
                groups.add((r["species"], r["new"]))

        def gvals(rows, g):
            return collections.Counter(d.get("measurementValue", "") for d in rows
                                       if sp(d) == g[0] and d.get("measurementType", "") == g[1])
        st = collections.Counter()
        detail = []
        for g in sorted(groups):
            vn, vl, vb = gvals(N, g), gvals(L, g), gvals(B, g)
            if vn == vl:
                s = "as our fix"
            elif vn == vb:
                s = "not fixed"
            else:
                s = "different"
            st[s] += 1
            if s != "as our fix" and len(detail) < 8:
                detail.append({"group": list(g), "status": s,
                               "new_not_local": list((vn - vl).elements())[:5],
                               "local_not_new": list((vl - vn).elements())[:5]})
        n_rows = collections.Counter()
        for r in fx:
            g = (r["species"], r["trait"] if r["change"] != "trait" else r["new"])
            vn, vl, vb = gvals(N, g), gvals(L, g), gvals(B, g)
            n_rows["as our fix" if vn == vl else "not fixed" if vn == vb else "different"] += 1
        rec["fixes"] = {"rows": len(fx), "groups": dict(st), "rows_by_status": dict(n_rows), "detail": detail}

os.makedirs(OUT, exist_ok=True)
json.dump(report, open(os.path.join(OUT, "gt_compare.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("done", len(report))
