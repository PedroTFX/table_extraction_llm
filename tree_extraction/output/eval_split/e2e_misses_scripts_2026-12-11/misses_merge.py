"""2026-12-11 scratch: join the three runs' misses (frozen v24, gemma run, Bonsai run) GT row by GT row, group them
by paper and GT trait, and write the review page's data plus one CSV row per missed GT row.
usage (remote, cwd tree_extraction/src/v24): python misses_merge.py <misses folder>
"""
import csv, json, os, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, os.getcwd())
import _paths  # noqa: F401
import evaluate as ev

M = Path(sys.argv[1])
RUNS = [("F", "frozen"), ("G", "gemma"), ("B", "bonsai")]
D = {k: json.loads((M / f"{name}.json").read_text(encoding="utf-8")) for k, name in RUNS}
KEEP = D["F"]["keep"]
TI = KEEP.index("measurementType")
PROSE_NO_FROZEN = {"Xu2024", "Xia2022", "Ustjuzhanin2024"}    # frozen's two_step has no prose rows for these
CAUSE = {"species": "species not in run", "trait": "trait missing", "value": "value differs",
         "copies": "extra GT copies"}
SIG_CAP = 120

papers_out, csv_rows = [], []
for paper in D["F"]["papers"]:
    P = {k: D[k]["papers"].get(paper, {"absent": True}) for k, _ in RUNS}
    if any(v.get("absent") for v in P.values()):
        print("skip (absent in a run):", paper)
        continue
    rows = {}
    for k, _ in RUNS:
        rows.update(P[k]["rows"])
    miss = {k: P[k]["missed"] for k, _ in RUNS}
    # tag table: union of (table, header) over the runs
    heads = {}
    for k, _ in RUNS:
        for tbl, f in P[k]["tags"].items():
            for h, tg in f.items():
                heads.setdefault((int(tbl), h), {})[k] = tg
    tagchanges = [[t, h, *(v.get(k, "-") for k, _ in RUNS)] for (t, h), v in sorted(heads.items())
                  if len({v.get(k, "-") for k, _ in RUNS}) > 1]

    by_trait = defaultdict(list)
    for i, r in rows.items():
        by_trait[r[TI]].append(i)
    clusters = []
    for trait, idxs in by_trait.items():
        m = {k: [i for i in idxs if i in miss[k]] for k, _ in RUNS}
        ms = {k: set(v) for k, v in m.items()}
        c = {"trait": trait, "n_gt": P["F"]["gt_traits"].get(trait, 0),
             "miss": {k: len(m[k]) for k, _ in RUNS},
             "causes": {k: dict(Counter(miss[k][i][0] for i in m[k])) for k, _ in RUNS},
             "fp": {k: P[k]["fp_trait"].get(trait, 0) for k, _ in RUNS},
             "near": {k: P[k]["near"].get(trait, []) for k, _ in RUNS},
             "lostG": len(ms["G"] - ms["F"]), "gainG": len(ms["F"] - ms["G"]),
             "lostB": len(ms["B"] - ms["F"]), "gainB": len(ms["F"] - ms["B"]),
             "GvB": len(ms["G"] ^ ms["B"]), "all3": len(ms["F"] & ms["G"] & ms["B"])}
        # columns that may hold this trait: header like the trait name, or like one of its GT values (category columns)
        vals = [v for v, _n in Counter(rows[i][2] for i in idxs).most_common(15) if v]
        cols = []
        for (t, h), tg in heads.items():
            st = ev._type_sim(trait, h)
            sv, vbest = max(((ev._type_sim(v, h), v) for v in vals), default=(0, ""))
            if st >= 0.5 or sv >= 0.8:
                why = f"header ~ trait {st:.2f}" if st >= sv else f"header ~ GT value '{vbest}' {sv:.2f}"
                cols.append((max(st, sv), [t, h, *(tg.get(k, "-") for k, _ in RUNS), why]))
        c["cols"] = [x for _s, x in sorted(cols, key=lambda z: -z[0])[:6]]
        # distinct GT rows (all kept fields but the trait), with per-run missed counts and context
        sig = defaultdict(list)
        for i in idxs:
            sig[tuple(x for j, x in enumerate(rows[i]) if j != TI)].append(i)
        sigs = []
        for key, ii in sig.items():
            cnt = {k: sum(1 for i in ii if i in miss[k]) for k, _ in RUNS}
            ctx = {}
            for k, _ in RUNS:
                j = next((i for i in ii if i in miss[k]), None)
                ctx[k] = "" if j is None else f"{CAUSE[miss[k][j][0]]}" + (f": {miss[k][j][1]}" if miss[k][j][1] else "")
            differs = len(set(cnt.values())) > 1
            sigs.append((not differs, -len(ii), [*key, len(ii), *(cnt[k] for k, _ in RUNS), *(ctx[k] for k, _ in RUNS)]))
        sigs.sort(key=lambda z: (z[0], z[1]))
        c["nsigs"] = len(sigs)
        c["sigs"] = [s for _a, _b, s in sigs[:SIG_CAP]]
        clusters.append(c)
        for i in idxs:
            r = rows[i]
            csv_rows.append([paper, *r, *("x" if i in miss[k] else "" for k, _ in RUNS),
                             *((CAUSE[miss[k][i][0]] + (": " + miss[k][i][1] if miss[k][i][1] else "")) if i in miss[k] else ""
                               for k, _ in RUNS)])
    clusters.sort(key=lambda c: -max(c["miss"].values()))
    tot = lambda key: sum(c[key] for c in clusters)
    papers_out.append({"paper": paper, "prose_note": paper in PROSE_NO_FROZEN,
                       "score": {k: [P[k]["tp"], P[k]["fn"], P[k]["fp"]] for k, _ in RUNS},
                       "n_gt": P["F"]["n_gt"], "lostG": tot("lostG"), "gainG": tot("gainG"),
                       "lostB": tot("lostB"), "gainB": tot("gainB"), "GvB": tot("GvB"), "all3": tot("all3"),
                       "tagchanges": tagchanges, "clusters": clusters})
    print(f"{paper:24s} clusters {len(clusters):>4}  tag changes {len(tagchanges):>4}")

data = {"made": "2026-12-11", "keep": [f for f in KEEP if f != "measurementType"], "papers": papers_out}
(M / "review_data.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
with open(M / "E2E_MISSES_2026-12-11.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh)
    w.writerow(["paper", *KEEP, "missed_frozen", "missed_gemma", "missed_bonsai",
                "why_frozen", "why_gemma", "why_bonsai"])
    w.writerows(csv_rows)
print("->", M / "review_data.json", len(papers_out), "papers;", len(csv_rows), "csv rows")
