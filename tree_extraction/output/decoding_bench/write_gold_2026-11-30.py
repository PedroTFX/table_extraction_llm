"""The decoding benchmark gold, revision 2026-11-30: Vidal2023 with its supplement S2.

The user added Vidal2023_S2.docx on 2026-11-30. Its Table S3 (ants, the paper's t11) and Table S4 (bees, t12) print
the trait states with their numbers, so Vidal's 24 gold codes move from 'not defined' / 'convention' / 'abbreviation'
to 'defined'. Each quote is the table row that prints the code, as the row unit prints it. Continuation rows carry no
trait name ('(2) Group'). Three of them are printed identically for several traits:
  - '(Binary) | (1) Yes' for insects, seeds and sugary liquids;
  - '(2) Medium' for ant polymorphism and bee body size.
So their coverage counts any printing. Every other column is unchanged.

    python write_gold_2026-11-30.py     -> gold_2026-11-30.json (from gold_2026-11-29.json)
"""
import copy
import json
from pathlib import Path

HERE = Path(__file__).parent
S3, S4 = "defined in supplement S2, Table S3 (added 2026-11-30)", "defined in supplement S2, Table S4 (added 2026-11-30)"
REV = {   # column -> (note, {code: (meaning, [quotes])})
    "t11c7": (S3, {"NSD": ("non-strictly diurnal", ["Diurnality | Categorical | (1) Non-strictly diurnal (NSD)"]),
                   "SD": ("strictly diurnal", ["(2) Strictly diurnal (SD)", "diurnality (strictly diurnal)"])}),
    "t11c8": (S3, {"1.0": ("individual", ["Foraging strategy | Categorical | (1) Individual"]),
                   "2.0": ("group", ["(2) Group"]), "3.0": ("collective", ["(3) Collective"])}),
    "t11c9": (S3, {"0.0": ("no", ["Seeds | Categorical | (0) No"]), "1.0": ("yes", ["(Binary) | (1) Yes"])}),
    "t11c10": (S3, {"0.0": ("no", ["Insects | Categorical | (0) No"]), "1.0": ("yes", ["(Binary) | (1) Yes"])}),
    "t11c11": (S3, {"0.0": ("no", ["Sugary liquids | Categorical | (0) No"]), "1.0": ("yes", ["(Binary) | (1) Yes"])}),
    "t11c14": (S3, {"1.0": ("low", ["Degree of worker polymorphism | Categorical | (1) Low"]),
                    "2.0": ("medium", ["(2) Medium"]), "3.0": ("high", ["(3) High"])}),
    "t12c4": (S4, {"0.0": ("ground", ["(0) Ground"]), "1.0": ("wood", ["(1) Wood"]),
                   "2.0": ("snail shells", ["(2) Snail shells"]), "3.0": ("hives", ["(3) Hives"])}),
    "t12c5": (S4, {"0.0": ("very small", ["(0) Very small"]), "1.0": ("small", ["(1) Small"]),
                   "2.0": ("medium", ["(2) Medium"]), "3.0": ("large", ["(3) Large"])}),
    "t12c6": (S4, {"1.0": ("short", ["(1) Short"]), "2.0": ("long", ["(2) Long"])}),
}

G = json.loads((HERE / "gold_2026-11-29.json").read_text(encoding="utf-8"))
out = copy.deepcopy(G)
n = 0
for col in out["columns"]:
    if col["paper"] != "Vidal2023" or col["column"] not in REV:
        continue
    note, codes = REV[col["column"]]
    col["note"] = f"{note}; before: {col.get('note', '')}"
    assert set(codes) == set(col["codes"]), (col["column"], set(codes) ^ set(col["codes"]))
    for code, (meaning, quotes) in codes.items():
        e = col["codes"][code]
        e.update(status="defined", meaning=meaning, quotes=quotes, pairing="enumeration")
        n += 1
assert n == 24, n
out["revision"] = "2026-11-30: Vidal2023 from supplement S2 (Tables S3, S4); 24 codes now defined"
(HERE / "gold_2026-11-30.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"{n} Vidal codes revised -> gold_2026-11-30.json")
