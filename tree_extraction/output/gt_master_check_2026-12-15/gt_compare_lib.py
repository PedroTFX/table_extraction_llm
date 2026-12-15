"""Helpers shared by the GT checks (read-only)."""
import datetime
import os
import re
import sys
import unicodedata

import openpyxl

REPO = sys.argv[2]
LOC = os.path.join(REPO, "data", "un_processed_papers")
EXPLICIT = {"B.Wang2021": "Wang2021", "M.Wang2021": "Wang2021_1", "V.Gomez2022": "Gomez2022",
            "Borges2021": "Borges2024", "McDonald2021": "MacDonald2021", "shi_2022 (1)": "Shi2022",
            "Tonelli2021_Mariana": "Tonelli2021", "Pessoa2017_Mariana": "Pessoa2017",
            "Orr(2024)": "Orr2024", "Wolfling2020": "Wölfling2020"}


def key(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", s.lower())


local_dirs = {key(d): d for d in os.listdir(LOC) if os.path.isdir(os.path.join(LOC, d))}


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
    if re.fullmatch(r"[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?", s):
        return f"{float(s):.10g}"
    return s


def load(path, raw=False):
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
                    out.append({hs[j]: (rr[j] if raw else vnorm(rr[j]))
                                for j in range(min(len(hs), len(rr))) if hs[j]})
                wb.close()
                return out
            if i > 6:
                break
    wb.close()
    return []


def sp(d):
    return str(d.get("verbatimIdentification") or d.get("scientificName") or "")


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
