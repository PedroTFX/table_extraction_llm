"""decode_diag.py — 2026-12-11 scratch, no model: for the traced misses whose value is a code left undecoded or a
wrong / other-worded meaning, the decoder's own record of that cell (root/full_run_v24/decode, legend_check):
was a legend passage offered, did it hold an entry for the code, what did nimble answer (QK code-or-word, the choice
among the entries), was the right meaning among the options.
usage: python3 decode_diag.py <trace.json> <run root> <out.txt> [papers to leave out]
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

trace = json.load(open(sys.argv[1]))["papers"]
root = Path(sys.argv[2]) / "full_run_v24"
out = sys.argv[3]
leave = set(sys.argv[4].split(",")) if len(sys.argv) > 4 and sys.argv[4] else set()
score = {r["paper"]: r for r in json.load(open(sys.argv[5]))} if len(sys.argv) > 5 else {}
n_pap = len([p for p in trace if p not in leave and "rows" in trace[p]])
wt = {p: 1 / (2 * s["tp"] + s["fn"] + s["fp"]) / n_pap for p, s in score.items() if 2 * s["tp"] + s["fn"] + s["fp"]}
loss = defaultdict(Counter)
norm = lambda s: re.sub(r"\s+", " ", str(s or "")).strip().lower().rstrip(".")
squash = lambda s: re.sub(r"[^a-z0-9]", "", norm(s))


def load(f):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


GROUPS = [("J", r"code left undecoded"), ("J-yesno", r"written Yes / No"), ("K", r"decoded to another meaning"),
          ("L", r"decoded, wording differs")]
res = {g: Counter() for g, _ in GROUPS}
pap = {g: defaultdict(Counter) for g, _ in GROUPS}
exs = {g: defaultdict(list) for g, _ in GROUPS}
for p, v in trace.items():
    if p in leave or "rows" not in v:
        continue
    dec, lc = load(root / "decode" / f"{p}.json"), load(root / "legend_check" / f"{p}.json")
    for r in v["rows"]:
        grp = next((g for g, pat in GROUPS if re.search(pat, r["label"])), None)
        if not grp:
            continue
        pred = r.get("pred")
        pv = pred[2] if pred and len(pred) > 2 else None
        if not pv or pv[0] is None:
            why = "no source cell recorded"
        else:
            k, c, _rr, cell, outv = pv
            key = f"{k}:{c}"
            d = dec.get(key)
            lcr = lc.get(key) or {}
            cr = ((d or {}).get("cells") or {}).get(cell)
            opts = (cr or {}).get("options") or {}
            labels = [lab for o in opts.values() for lab in (o.get("labels") or [])]
            qk = next((x for kk, x in ((cr or {}).get("probs") or {}).items() if kk.endswith("| QK")), None)
            gt = r["value"]
            right_offered = any(squash(gt) and (squash(gt) in squash(lab) or squash(lab) in squash(gt)) for lab in labels)
            if grp == "J-yesno":
                why = "the yes-no layer (v18, nimble) called it a has-property column and wrote Yes / No"
            elif d is None or (not d.get("cells") and not ((d.get("units") or {}).get("offered"))):
                why = "no legend passage reached the decoder (legend list / selector)"
            elif cr is None:
                why = "the decoder has no record of this cell (not among the cells sent)"
            elif not labels:
                why = "the passage offered has no entry for this code"
            elif grp == "J" and qk and qk.get("code", 0) < qk.get("word", 0):
                why = "nimble QK answered 'a word, not a code' (an entry was offered" + \
                      (", the right one)" if right_offered else ", not the right one)")
            elif grp == "J" and not cr.get("term"):
                why = "nimble kept the code over the entries offered" + (" (the right one among them)" if right_offered
                                                                          else " (the right one not among them)")
            elif grp == "J":
                why = "decoded in the record, but not written (ending / later layer)"
            elif grp == "K":
                why = ("the right meaning was offered, nimble chose another" if right_offered
                       else "the right meaning was not among the entries offered (another key / passage)")
            else:
                why = ("the entry offered words it differently from the GT" if labels else "no entry")
        res[grp][why] += 1
        pap[grp][why][p] += 1
        loss[grp][why] += wt.get(p, 0)
        if len(exs[grp][why]) < 3:
            exs[grp][why].append((p, r["trait"], r["value"], (pred or [""])[0], (pred or ["", ""])[1],
                                  (pv or [None, None, None, ""])[3]))

L = ["Decoder records behind the traced value misses (gemma end-to-end run, tables only, 2026-12-11).",
     "J = code left undecoded, J-yesno = 0/1 written Yes / No, K = decoded to another meaning, L = decoded, other words.", ""]
for g, _ in GROUPS:
    tot = sum(res[g].values())
    L.append(f"== {g}: {tot:,} rows")
    for why, n in res[g].most_common():
        top = ", ".join(f"{p} {k}" for p, k in pap[g][why].most_common(6))
        L.append(f"   {n:>6,} ({n / tot:.0%}) loss {loss[g][why]:.4f}  {why}")
        L.append(f"            {top}")
        for e in exs[g][why]:
            L.append(f"            e.g. {e[0]}: {e[1][:34]!r} GT {e[2][:40]!r} | cell {str(e[5])[:20]!r} -> {str(e[4])[:50]!r}")
    L.append("")
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
