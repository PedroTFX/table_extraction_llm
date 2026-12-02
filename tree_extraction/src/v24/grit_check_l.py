"""
grit_check_l.py — check L on the grit-only papers (2026-12-02), after its tuning run; the procedure and the pass rule
are fixed in output/decoding_bench/CHECK_L_PLAN_2026-12-02.md (section 3) before any run.

This is grit-only's second use; its one-shot test (GRIT_TEST_PLAN_2026-12-01.md) came first, and only that test's
totals were seen. Blind as before: no paper name, code, meaning, quote or per-paper figure is printed; the frozen
modules' printing is swallowed (grit_decoding_test.quiet); their files stay in output_grit on the remote, unread.
The gold, the recorded reader runs and the recorded A2 decisions are the one-shot test's, unchanged.

    (TREE_PAPERS=<repo>/data/grit_testing, TREE_OUTPUT=<repo>/tree_extraction/output_grit)
    python grit_check_l.py rescore <gemma4|granite4.2> [verifier]   column_verifier rescore of that reader's grit run
    python grit_check_l.py totals [verifier]             -> GRIT_CHECK_L_TOTALS_2026-12-02<tag>.txt (totals only)
"""
from __future__ import annotations

import collections
import json
import re
import sys

import grit_decoding_test as gdt                          # exits unless TREE_PAPERS is data/grit_testing
import column_reader as cr                                # noqa: E402
import column_verifier as cv                              # noqa: E402
import decode_bench as db                                 # noqa: E402


def cmd_rescore(name, model=cv.GEMMA):
    gdt._use_gold()
    run = gdt._latest(f"reader2_base-{name}-struct_20*.json")
    if not run:
        sys.exit(f"no recorded grit run of the {name} reader")
    n = gdt.quiet(cv.cmd_rescore, run, model)
    print(f"check L ({model}) rescore of the {name} reader: done ({n} calls)")


def _latest_l(name, tag):
    fs = sorted(db.OUT.glob(f"checkL_run_base-{name}-struct_20*_{tag}.json"), key=lambda f: f.stat().st_mtime)
    return fs[-1] if fs else None


def cmd_totals(model=cv.GEMMA):
    vt = cv.vtag(model)
    G = json.loads(gdt.GOLD.read_text(encoding="utf-8"))
    gold = {(c["paper"], c["column"]): c for c in G["columns"]}
    A2 = {(r["paper"], r["column"], r["uid"]): r
          for r in json.loads(gdt._latest("identity_runA2grit_gemma4_*.json").read_text(encoding="utf-8"))["runs"]}
    other_terms = collections.defaultdict(list)
    for (p, cname), c in gold.items():
        for e in c["codes"].values():
            other_terms[p].append((cname, e["meaning"]))
    acc, rows = G["accounting"], G["rows"]
    c1d = acc.get("definition in the bundle", 0) or 1
    L = ["check L on grit-only (CHECK_L_PLAN_2026-12-02.md, section 3; second use of the set): totals only", "",
         "the gold's accounting (codes / rows), unchanged from the one-shot test:"]
    for g in ("definition in the bundle", "definition missing from the bundle", "no printed definition",
              "printed term, pairing not established", "compositional"):
        L.append(f"  {g:40s} {acc.get(g, 0):4d} / {rows.get(g, 0):6d}")
    L.append("")
    verdict = []
    for name in ("gemma4", "granite4.2"):
        files = {"v3": gdt._latest(f"reader2_base-{name}-struct_20*.json"), "L": _latest_l(name, f"L{vt}"),
                 "v3 or L": _latest_l(name, f"Lc{vt}")}
        if not all(files.values()):
            L.append(f"== {name}: run missing")
            continue
        R = {k_: {(r["paper"], r["column"]): r for r in json.loads(f.read_text(encoding="utf-8"))["runs"]}
             for k_, f in files.items()}
        L.append(f"== {name} reader (verifier {model})")
        raw_right = sum(1 for cid, c in gold.items() for code, e in c["codes"].items()
                        if e["group"] == "definition in the bundle" and R["v3"].get(cid)
                        and R["v3"][cid]["codes"][code]["answer"].get("status") == "stated"
                        and cr.right_meaning(R["v3"][cid]["codes"][code]["answer"].get("meaning") or "", e))
        L.append(f"  raw readings right (before any check), definitions in the bundle: {raw_right}/{c1d}")
        dec, calls = collections.Counter(), 0
        for r in R["L"].values():
            for d in r["codes"].values():
                rec = d.get("L") or {}
                dec[rec.get("decision") or d["why"]] += 1
                calls += bool(rec.get("usage"))
        L.append(f"  check L's verdicts ({calls} calls): " + ", ".join(f"{k_} {v}" for k_, v in dec.most_common()))
        T, right_by = {}, {}
        for chk in ("v3", "L", "v3 or L"):
            for gate in (False, True):
                t, rights = collections.Counter(), set()
                for cid, c in gold.items():
                    r = R[chk].get(cid)
                    if not r:
                        continue
                    for code, e in c["codes"].items():
                        d, g = r["codes"][code], e["group"]
                        if g in ("definition in the bundle", "definition missing from the bundle"):
                            t["def"] += 1
                            t["def_rows"] += d["rows"]
                        if not d["check"]:
                            continue
                        a = d["answer"]
                        m_ = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
                        if m_ and 1 <= int(m_.group(1)) <= len(r["bundle"]):
                            cited = [r["bundle"][int(m_.group(1)) - 1]]
                        else:
                            q = db.key(a.get("quote"))
                            cited = [u for u in r["bundle"]
                                     if q and q in db.key((A2.get((cid[0], cid[1], u)) or {}).get("passage_text"))]
                        if gate and not any((A2.get((cid[0], cid[1], u)) or {}).get("decision") == "this column" for u in cited):
                            continue
                        ok = cr.right_meaning(a.get("meaning") or "", e)
                        if g == "no printed definition":
                            t["c3"] += 1
                        elif g in ("definition in the bundle", "definition missing from the bundle"):
                            if ok:
                                t["right"] += 1
                                t["right_rows"] += d["rows"]
                                t["c1"] += g == "definition in the bundle"
                                rights.add((cid, code))
                                t["multi_right"] += bool(e.get("multi"))
                            else:
                                t["wrong"] += 1
                                t["wrong_rows"] += d["rows"]
                                if any(oc != cid[1] and cr.right_meaning(a.get("meaning") or "", {"meaning": term})
                                       for oc, term in other_terms[cid[0]]):
                                    t["wrong_variable"] += 1
                        elif g == "printed term, pairing not established":
                            t["unest_accepted"] += 1
                            t["unest_right"] += ok
                T[(chk, gate)], right_by[(chk, gate)] = t, rights
                ok1 = t["c1"] >= 0.9 * c1d
                ok2 = t["wrong"] <= 0.03 * max(t["def"], 1) and t["wrong_rows"] <= 0.015 * max(t["def_rows"], 1)
                ok3, ok4 = t["c3"] <= 2, t["right_rows"] >= 0.83 * max(t["def_rows"], 1)
                L.append(f"  {chk + (' + A2' if gate else ''):12s} C1 {t['c1']}/{c1d} {t['c1'] / c1d:.1%} {'PASS' if ok1 else 'FAIL'} | "
                         f"C2 {t['wrong']}/{t['def']} codes, {t['wrong_rows']}/{t['def_rows']} rows "
                         f"({t['wrong_rows'] / max(t['def_rows'], 1):.2%}) {'PASS' if ok2 else 'FAIL'} | C3 {t['c3']} "
                         f"{'PASS' if ok3 else 'FAIL'} | C4 {t['right_rows']}/{t['def_rows']} "
                         f"{t['right_rows'] / max(t['def_rows'], 1):.1%} {'PASS' if ok4 else 'FAIL'} | wrong-variable "
                         f"{t['wrong_variable']} | multi-variable right {t['multi_right']} | unestablished accepted "
                         f"{t['unest_accepted']} (right by the GT term {t['unest_right']})")
        for chk in ("v3", "L", "v3 or L"):
            gone = right_by[(chk, False)] - right_by[(chk, True)]
            L.append(f"  right decodes A2 removes ({chk}): {len(gone)} codes, "
                     f"{sum(R[chk][cid]['codes'][code]['rows'] for cid, code in gone)} rows; in multi-variable passages: "
                     f"{sum(bool(gold[cid]['codes'][code].get('multi')) for cid, code in gone)}")
        l3, ll = right_by[("v3", False)], right_by[("L", False)]
        L.append(f"  right decodes (ungated): L accepts {len(ll - l3)} that v3 refuses; v3 accepts {len(l3 - ll)} that L refuses")
        if name == "gemma4":
            t3, tl = T[("v3", False)], T[("L", False)]
            parts = [("C1 >= 90%", tl["c1"] >= 0.9 * c1d),
                     ("C2 passes", tl["wrong"] <= 0.03 * max(tl["def"], 1) and tl["wrong_rows"] <= 0.015 * max(tl["def_rows"], 1)),
                     ("wrong codes no more than v3", tl["wrong"] <= t3["wrong"]),
                     ("C3 <= 2", tl["c3"] <= 2), ("C3 no more than v3", tl["c3"] <= t3["c3"])]
            verdict = [f"check L on grit-only (gemma reader, ungated; C4 reported, not in the pass): "
                       f"{'PASS' if all(ok for _, ok in parts) else 'FAIL'}"] + \
                      [f"  {'PASS' if ok else 'FAIL'}  {n_}" for n_, ok in parts]
        L.append("")
    L += verdict
    out = db.OUT / f"GRIT_CHECK_L_TOTALS_2026-12-02{vt}.txt"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "rescore":
        cmd_rescore(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else cv.GEMMA)
    elif cmd == "totals":
        cmd_totals(sys.argv[2] if len(sys.argv) > 2 else cv.GEMMA)
    else:
        sys.exit(__doc__)
