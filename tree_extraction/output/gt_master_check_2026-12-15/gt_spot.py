"""Spot checks on single papers (read-only). usage: python -I gt_spot.py <new dir> <repo dir>"""
import collections
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
import importlib.util
spec = importlib.util.spec_from_file_location("gc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "gt_compare_lib.py"))
gc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gc)
NEW, REPO = sys.argv[1], sys.argv[2]
OLDM = os.path.join(REPO, "data", "GRITTesting")


def nm(m):
    return gc.load(os.path.join(NEW, m + ".xlsx"))


def loc(p):
    return gc.load(gc.gt_path(gc.LOC, p))


def types(rows):
    return collections.Counter(d.get("measurementType", "") for d in rows)


def vals(rows, sp, t=None):
    return [d.get("measurementValue") for d in rows if gc.sp(d).startswith(sp) and (t is None or d.get("measurementType") == t)]


print("== Tonelli2021_Mariana: traits (count) and Acanthobodilus immundus values")
T = nm("Tonelli2021_Mariana")
print(sorted(types(T).items()))
print([(d["measurementType"], d["measurementValue"]) for d in T if gc.sp(d).startswith("Acanthobodilus immundus")])
L = loc("Tonelli2021")
print("ours:", [(d["measurementType"], d["measurementValue"]) for d in L if gc.sp(d).startswith("Acanthobodilus immundus")])
print("Tonelli2021.xlsx (not _Mariana) traits:", sorted(types(nm("Tonelli2021")).items()))

print("\n== Pessoa2017: traits in new / _Mariana / ours")
print("new:", sorted(types(nm("Pessoa2017")).items()))
PM = nm("Pessoa2017_Mariana")
print("_Mariana:", sorted(types(PM).items()))
print("_Mariana stats:", collections.Counter(d.get("measurementStatistic", "") for d in PM).most_common(4),
      "species:", len({gc.sp(d) for d in PM}))
print("ours:", sorted(types(loc("Pessoa2017")).items()))

print("\n== Tsai2020: traits new vs ours, 'Bury or Not' values")
TS, TL = nm("Tsai2020"), loc("Tsai2020")
print("new:", sorted(types(TS).items())); print("ours:", sorted(types(TL).items()))
print("Bury new:", collections.Counter(d["measurementValue"] for d in TS if d.get("measurementType") == "Bury or Not"))
sw = [d["measurementValue"] for d in TS if d.get("measurementType") == "standardized ovary weight"]
print("ovary weight rows new:", len(sw), "count 0.012941176:", sw.count("0.012941176"), "count 0.004296875:", sw.count("0.004296875"))
swl = [d["measurementValue"] for d in TL if d.get("measurementType") == "standardized ovary weight"]
print("ovary weight rows ours:", len(swl), swl.count("0.012941176"), swl.count("0.004296875"))

print("\n== Orr(2024): Mass units; trait names")
O = nm("Orr(2024)")
print(collections.Counter((d.get("measurementType"), d.get("measurementUnit")) for d in O if "ass" in d.get("measurementType", "")))
print(sorted(types(O)))

print("\n== Borges2021: sampleSize values")
B = nm("Borges2021")
print([(d["measurementType"], d["measurementValue"], d.get("sampleSizeValue"), d.get("sampleSizeUnit")) for d in B])

print("\n== names")
for m, frags in [("Fontanilla2019", ["pisarski", "sauteri"]), ("Oliveira2022", ["goeldii"]), ("Wilker2022", ["jelski"]),
                 ("Fondjo2024", ["zenkeri"]), ("McCravy2019", ["cresson", "robertson"]), ("Cecala2021", ["melliventri"])]:
    rows = nm(m)
    print(m, sorted({gc.sp(d) for d in rows if any(f in gc.sp(d) for f in frags)}))
print("McCravy ours:", sorted({gc.sp(d) for d in loc("McCravy2019") if "ii" in gc.sp(d)[-3:] or "Lasioglossumii" in gc.sp(d)})[:8])

print("\n== Keller1998: Mastotermes and queen number rows")
K, KL = nm("Keller1998"), loc("Keller1998")
print("Mastotermes new:", [(d["measurementType"], d["measurementValue"]) for d in K if gc.sp(d).startswith("Mastotermes")])
print("queen number new vs ours:", len([d for d in K if d.get("measurementType") == "queen number"]),
      len([d for d in KL if d.get("measurementType") == "queen number"]))
qn = collections.Counter(gc.sp(d) for d in K if d.get("measurementType") == "queen number")
print("species with >1 queen-number rows (new):", [s for s, c in qn.items() if c > 1][:6])

print("\n== Fiedler2021 'Associated ants' sample, Oct vs new")
F, FO = nm("Fiedler2021"), gc.load(os.path.join(OLDM, "Fiedler2021.xlsx"))
fa = [d for d in F if d.get("measurementType") == "Associated ants"]
fo = [d for d in FO if d.get("measurementType") == "Associated ants"]
print(len(fo), "->", len(fa))
s0 = gc.sp(fo[0])
print("Oct", s0, [d["measurementValue"] for d in fo if gc.sp(d) == s0][:6])
print("new", s0, [d["measurementValue"] for d in fa if gc.sp(d) == s0][:12])

print("\n== Vidal2023 Colony foundation / Diurnality: new vs ours")
V, VL = nm("Vidal2023"), loc("Vidal2023")
for t in ("Colony foundation type", "Diurnality"):
    print(t, "new", collections.Counter(d["measurementValue"] for d in V if d.get("measurementType") == t).most_common(5),
          "ours", collections.Counter(d["measurementValue"] for d in VL if d.get("measurementType") == t).most_common(5))

print("\n== Korosi2022 Larval diet: new vs ours")
KO, KOL = nm("Korosi2022"), loc("Korosi2022")
a = collections.Counter((gc.sp(d), d["measurementValue"]) for d in KO if d.get("measurementType") == "Larval diet")
b = collections.Counter((gc.sp(d), d["measurementValue"]) for d in KOL if d.get("measurementType") == "Larval diet")
print("new not ours:", list((a - b).elements())[:5]); print("ours not new:", list((b - a).elements())[:5])

print("\n== empty-type rows in ours (Torok, Zhang2022, Khayati)")
for p in ("Torok2022", "Zhang2022", "Khayati2024"):
    e = [d for d in loc(p) if not d.get("measurementType")]
    print(p, len(e), {k: v for k, v in e[0].items() if v} if e else None)

print("\n== V.Gomez2022 vs our Gomez2022: species")
print("master:", sorted({gc.sp(d) for d in nm("V.Gomez2022")})[:5])
print("ours:", sorted({gc.sp(d) for d in loc("Gomez2022")})[:5])
print("refs master:", {d.get("associatedReferences", "")[:90] for d in nm("V.Gomez2022")})
print("refs ours:", {d.get("associatedReferences", "")[:90] for d in loc("Gomez2022")})
