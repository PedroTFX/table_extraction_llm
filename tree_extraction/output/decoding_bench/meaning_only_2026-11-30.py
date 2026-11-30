"""Meaning-only scoring of the 2026-11-30 runs (the user, 2026-11-30): the quote and the pairing check are ignored;
each model's own reading is judged by meaning alone, as if every stated meaning went out.

Codes the paper defines: the raw reading (right / wrong / not stated) of reader2_scored_<run>.json, which applies
the by-eye labels. Corrections by eye, for answers that the word-coverage rule marked right automatically:
  - a legend's whole phrase, holding every code's meaning, is wrong (gemma: Normandin P and O, Wallon t35c14 0 and 1);
  - 'no/yes' for one code is wrong (granite: Gathof '1').
Codes with no printed meaning: a stated meaning is a hallucination unless it is only the code itself. That is
strict: a sentence that only mentions the code ('M3 showed the reverse pattern') or a vague description
('morphological type', Scalercio's 'the numbers ... correspond to the numbers in the haplotype network') counts too,
since it would go out as the value.
The criteria are column_reader's C1–C4, applied to the readings.

    python meaning_only_2026-11-30.py    -> MEANING_ONLY_2026-11-30.txt
"""
import collections
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
RUNS = {"gemma4:e4b": "base-gemma4_2026-11-30_1344", "granite4.2:8b": "base-granite4.2_2026-11-30_1347",
        "granite4.2:8b, Q": "Q-granite4.2_2026-11-30_1513"}
WRONG = {("base-gemma4", "Normandin2017", "t8c4", "P"), ("base-gemma4", "Normandin2017", "t8c4", "O"),
         ("base-gemma4", "Wallon2024", "t35c14", "1"), ("base-gemma4", "Wallon2024", "t35c14", "0"),
         ("base-granite4.2", "Gathof2022", "t6c4", "1")}
DEFINED = ("defined", "abbreviation")


def norm(s):
    return " ".join(re.sub(r"[^\w]+", " ", str(s or "").lower()).split())


def harmless(x):
    a = norm(x["a_meaning"]).replace(" ", "")
    return a in ("", "notstated", norm(x["code"]).replace(" ", ""))


L = []
for name, s in RUNS.items():
    rows = json.loads((HERE / f"reader2_scored_{s}.json").read_text(encoding="utf-8"))
    cond = s.rsplit("_", 2)[0]
    d = [x for x in rows if x["status"] in DEFINED]
    for x in d:
        x["meaning_only"] = "wrong" if (cond, x["paper"], x["column"], x["code"]) in WRONG else x["raw"]
    assert not [x for x in d if x["meaning_only"] not in ("right", "wrong", "not stated")], "unjudged readings"
    nm = [x for x in rows if x["status"] not in DEFINED + ("compound",)]
    hall = [x for x in nm if x["a_status"] == "stated" and not harmless(x)]
    rd = sum(x["rows"] for x in d)
    c, w = collections.Counter(x["meaning_only"] for x in d), collections.Counter()
    for x in d:
        w[x["meaning_only"]] += x["rows"]
    ev = [x for x in d if x["evidence"]]
    r_ev = sum(x["meaning_only"] == "right" for x in ev)
    L += [f"{name} ({s}): defined / abbreviation {len(d)} codes, {rd} rows",
          "  " + ", ".join(f"{k} {c[k]} codes / {w[k]} rows ({w[k] / rd:.1%})" for k in ("right", "wrong", "not stated")),
          f"  {'PASS' if r_ev >= 0.9 * len(ev) else 'FAIL'}  C1 right {r_ev}/{len(ev)} = {r_ev / len(ev):.1%} of codes with evidence in the bundle",
          f"  {'PASS' if c['wrong'] <= 0.03 * len(d) and w['wrong'] <= 0.015 * rd else 'FAIL'}  C2 wrong {c['wrong']} codes "
          f"(limit {0.03 * len(d):.1f}), {w['wrong']} rows = {w['wrong'] / rd:.2%} (limit 1.5%)",
          f"  {'PASS' if len(hall) <= 2 else 'FAIL'}  C3 hallucinations {len(hall)} codes, {sum(x['rows'] for x in hall)} rows: "
          + "; ".join(f"{x['paper']} {x['column']} {x['code']!r} {x['a_meaning'][:30]!r}" for x in hall),
          f"  {'PASS' if w['right'] >= 0.83 * rd else 'FAIL'}  C4 rows right {w['right'] / rd:.1%} (fixed bar 83%; production 79.2% on this gold)",
          "  wrong readings: " + "; ".join(f"{x['paper']} {x['column']} {x['code']!r} ({x['rows']})" for x in d if x["meaning_only"] == "wrong"),
          ""]
(HERE / "MEANING_ONLY_2026-11-30.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
