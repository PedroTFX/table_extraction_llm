# usage (on the remote, from tree_extraction/output): python3 decoding_bench/decoder_miss_mechanism_2026-12-03.py decoding_bench full_run_v24/decode > decoding_bench/decoder_miss_mechanism_2026-12-03.jsonl
"""Per printed code: was the paper's meaning among the labels production offered, and what did the model pick? Read-only."""
import csv, json, re, sys
from difflib import SequenceMatcher
from pathlib import Path
DB = Path(sys.argv[1]); DEC = Path(sys.argv[2])
PRINTED = ("defined", "abbreviation", "compound", "set aside")
B = json.load(open(DB / "baseline_2026-11-30.json", encoding="utf-8"))
LAB = {(r["paper"], r["column"], r["code"]): r for r in csv.DictReader(open(DB / "baseline_review_labels_2026-11-30.csv", encoding="utf-8"))}
def outcome(r):
    if r["class"] in ("right", "kept right"): return "right"
    if r["class"] == "no record": return "never decoded"
    if r["class"] == "coded": return "left as the code"
    lab = (LAB.get((r["paper"], r["column"], r["code"])) or {}).get("label", "").strip()
    return "right" if lab == "right" else "wrong meaning" if lab == "wrong" else "unlabelled"
n = lambda s: re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()
def match(a, b):
    a, b = n(a), n(b)
    return bool(a and b) and (a in b or b in a or SequenceMatcher(None, a, b).ratio() >= 0.8)
dec = {}
for r in B:
    if r["status"] not in PRINTED: continue
    p = r["paper"]
    if p not in dec:
        f = DEC / f"{p}.json"; dec[p] = json.load(open(f, encoding="utf-8")) if f.exists() else {}
    m = re.fullmatch(r"t(\d+)c(\d+)", r["column"]); key = f"{m[1]}:{m[2]}"
    col = dec[p].get(key); cell = None
    if col:
        cells = col.get("cells", {}); cell = cells.get(str(r["cell"])) or cells.get(r["code"])
    labels = []
    if cell:
        for o in (cell.get("options") or {}).values(): labels += o.get("labels", [])
    gold = r.get("gt") or []
    meaning = r.get("meaning") or ""
    offered = any(match(l, g) for l in labels for g in ([meaning] + list(gold)) if g)
    probs = (cell or {}).get("probs", {})
    qk = probs.get(f"{r['cell']} | QK") or probs.get(f"{r['code']} | QK") or {}
    print(json.dumps({"paper": p, "column": r["column"], "code": r["code"], "rows": r["rows"], "out": outcome(r),
                      "status": r["status"], "meaning": meaning, "has_col": bool(col), "has_cell": bool(cell),
                      "n_labels": len(labels), "offered": offered, "labels": labels[:8], "term": (cell or {}).get("term"),
                      "qk_code": qk.get("code"), "value": r.get("value")}, ensure_ascii=False))
