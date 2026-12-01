"""
grit_decoding_test.py — the one-shot unseen test of the decoding candidate on the grit-only papers (2026-12-01). The
procedure is fixed in output/decoding_bench/GRIT_TEST_PLAN_2026-12-01.md before any run; nothing here changes a
frozen component (bundles, readers, checks v3/v4, the A2 gate): it builds the blind gold, calls the frozen code with
that gold, and prints totals only.

Blind: no paper name, code, meaning, quote or per-paper figure is printed. The frozen modules' own printing (which
names papers) is swallowed; their files stay in output_grit on the remote, unread. An error is reported by its kind
only; its traceback goes to a private file on the remote.

    (TREE_PAPERS=<repo>/data/grit_testing, TREE_OUTPUT=<repo>/tree_extraction/output_grit)
    python grit_decoding_test.py gold              -> gold_grit_2026-12-01.json; prints the accounting (counts)
    python grit_decoding_test.py reader <model>    column_reader3 reader-struct base, on the grit gold
    python grit_decoding_test.py a2 <model>        the A2 gate (design A, 'heading+rank') on every (column, passage)
    python grit_decoding_test.py rescore <name>    column_reader4 rescore of that reader's run (check v4)
    python grit_decoding_test.py totals            -> GRIT_TEST_TOTALS_2026-12-01.txt (totals only)
"""
from __future__ import annotations

import collections
import contextlib
import io
import json
import re
import sys
import time
import traceback
import unicodedata

import _paths

if _paths.PAPERS.name != "grit_testing":
    sys.exit("set TREE_PAPERS to data/grit_testing and TREE_OUTPUT to output_grit first")

import column_reader as cr                              # noqa: E402
import column_reader3 as cr3                            # noqa: E402
import decode_bench as db                               # noqa: E402
import decode_key as dk                                 # noqa: E402
import decoder as v1                                    # noqa: E402
import full_run_v24 as fr                               # noqa: E402
import source_structure as ss                           # noqa: E402

GOLD = db.OUT / "gold_grit_2026-12-01.json"
SPLIT = _paths.SUB / "output" / "eval_split" / "split_v15.json"
PRIVATE = db.OUT / "grit_test_errors_private.txt"
V3 = cr3.check_v3
PARTS = re.compile(r"[A-Za-z]+(?:[._-][A-Za-z]+)+")
GAP = 150


def nm(s):
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z0-9]", "", "".join(ch for ch in s if not unicodedata.combining(ch)).casefold())


def quiet(fn, *a):
    """Run fn with its output swallowed; an error reported by kind only (traceback to the private file)."""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*a)
    except BaseException as e:                           # SystemExit included: the frozen code exits on a failed check
        with open(PRIVATE, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M ") + traceback.format_exc() + "\n")
        msg = str(e)
        kind = ("a prompt example is printed in a grit-only paper" if "prompt examples" in msg else
                "a rebuilt bundle differs from the recorded run" if "bundle differs" in msg else type(e).__name__)
        sys.exit(f"stopped: {kind} (details in the private error file on the remote)")


# --- the gold (blind) ------------------------------------------------------------------------------------------------

def compositional(code, legend):
    c = code.strip()
    if PARTS.fullmatch(c):
        return True
    parts = [x for x in re.split(r"\s*[,/+&]\s*|\s+", c) if x]
    return len(parts) >= 2 and all(any(v1.same_form(x, o) for o in legend if o != code) for x in parts)


def established(code, term, items, others):
    """uids of the items (passages or units) where v3's own pairing test shows code -> term."""
    out = []
    for item in items:
        t = item["text"]
        terms = cr._pos_text(term, t)
        if not terms:
            continue
        take, ok = [item], False
        codes_at = cr._pos_code(code, t, others)
        for ts, te in terms:
            for cs, ce in codes_at:
                if max(cs, ts) - min(ce, te) <= GAP:
                    a = {"code": code, "status": "stated", "meaning": t[ts:te], "quote": t[min(cs, ts):max(ce, te)],
                         "passage": "P1"}
                    if V3(a, take, others)[0]:
                        ok = True
                        break
            if ok:
                break
            q = cr3._clause(t, ts, te).strip()
            if q and V3({"code": code, "status": "stated", "meaning": t[ts:te], "quote": q, "passage": "P1"}, take, others)[0]:
                ok = True
                break
        if ok:
            out.append(item["u"]["uid"])
    return out


def grit_papers():
    in109 = {nm(p) for p in json.loads(SPLIT.read_text(encoding="utf-8"))["assign"]}
    return sorted(d.name for d in _paths.PAPERS.iterdir() if d.is_dir() and nm(d.name) not in in109)


def build_gold():
    db.OUT.mkdir(parents=True, exist_ok=True)
    head = fr.head_runs()
    acc = collections.Counter()
    rows = collections.Counter()
    cols = []
    for p in grit_papers():
        if not dk.crb.paper_inputs(_paths.PAPERS / p):
            acc["papers without a GT workbook"] += 1
            continue
        try:
            found, grids = dk.build_key(p)
        except Exception:
            acc["papers whose key failed"] += 1
            continue
        coded = {T: e for T, e in found.items() if e["kind"] == "coded"}
        if not coded:
            continue
        acc["papers with coded columns"] += 1
        n_codes = sum(len(e["coded"]) for e in coded.values())
        acc["inventory coded columns"] += len(coded)
        acc["inventory codes"] += n_codes
        if p not in head:
            acc["codes in papers without a head run (set apart)"] += n_codes
            continue
        P = db.Paper(p, head)
        S = ss.Structure(P, head.get(p, []))
        text, spans = dk.clean(P.raw), dk.table_spans(P.raw)
        units = [{"text": u["flat"], "u": u} for u in P.units]
        seen, built = set(), []
        for T, e in sorted(coded.items()):
            k, c = e["table"], e["col"]
            if (k, c) in seen:                           # a second trait read from the same column: set apart
                acc["codes of a second trait on an already used column (set apart)"] += len(e["coded"])
                continue
            seen.add((k, c))
            legend = list(e["legend"])
            col = {"paper": p, "column": f"t{k}c{c}", "trait": T,
                   "codes": {code: {"status": None, "meaning": term} for code, term in e["coded"].items()}}
            forms = db.column_codes(P, k, c, col)
            take, used = db.bundle(ss.candidates_structured(P, S, k, c, forms, S.header(k, c), cr3.CHANNEL), forms,
                                   *cr.BUDGET)
            for code, term in e["coded"].items():
                n_rows = len(P.cells_with(k, c, code, set(e["coded"])))
                ev = []
                if compositional(code, legend):
                    grp, st = "compositional", "compositional"
                else:
                    w, _pos = dk.where(code, term, text, P.raw, grids, k, spans)
                    if w.startswith("not in the paper"):
                        grp, st = "no printed definition", "not defined"
                    else:
                        ev = established(code, term, take, legend)
                        if ev:
                            grp, st = "definition in the bundle", "defined"
                        elif established(code, term, units, legend):
                            grp, st = "definition missing from the bundle", "defined"
                        else:
                            grp, st = "printed term, pairing not established", "unestablished"
                col["codes"][code].update(status=st, group=grp, evidence_uids=ev, gold_rows=n_rows)
                acc[grp] += 1
                rows[grp] += n_rows
            col["bundle"] = [x["u"]["uid"] for x in take]
            col["_take"] = take
            col["_legend"] = legend
            built.append(col)
        # multi-variable legends: a bundle passage of one column where the pairing of a code of another coded
        # column of the paper is established too
        for col in built:
            for x in col["_take"]:
                for other in built:
                    if other is col:
                        continue
                    if any(established(code, e2["meaning"], [x], other["_legend"]) for code, e2 in other["codes"].items()
                           if e2["group"] not in ("compositional", "no printed definition")):
                        col.setdefault("multi_uids", []).append(x["u"]["uid"])
                        break
            for e2 in col["codes"].values():
                e2["multi"] = bool(set(e2["evidence_uids"]) & set(col.get("multi_uids", [])))
                acc["definition in the bundle, in a multi-variable passage"] += e2["multi"]
        for col in built:                                # every column's own bundle was needed above
            del col["_take"], col["_legend"]
        cols += built
    GOLD.write_text(json.dumps({"version": "grit-only blind gold 2026-12-01", "procedure": "GRIT_TEST_PLAN_2026-12-01.md",
                                "accounting": acc, "rows": rows, "columns": cols}, indent=1, ensure_ascii=False),
                    encoding="utf-8")
    return acc, rows


def cmd_gold():
    acc, rows = quiet(build_gold)
    print("grit-only blind gold (counts only):")
    for k_ in ("papers with coded columns", "inventory coded columns", "inventory codes",
               "papers without a GT workbook", "papers whose key failed",
               "codes in papers without a head run (set apart)",
               "codes of a second trait on an already used column (set apart)"):
        print(f"  {k_}: {acc.get(k_, 0)}")
    print("  groups (codes / rows):")
    for g in ("definition in the bundle", "definition missing from the bundle", "no printed definition",
              "printed term, pairing not established", "compositional"):
        print(f"    {g:40s} {acc.get(g, 0):4d} / {rows.get(g, 0):6d}")
    print(f"  definition in the bundle, in a multi-variable passage: {acc.get('definition in the bundle, in a multi-variable passage', 0)}")


# --- the frozen components, on the grit gold -------------------------------------------------------------------------

def _use_gold():
    db.GOLD = GOLD


def cmd_reader(model):
    _use_gold()
    quiet(cr3.cmd_run, set(), "base", model, True)
    print(f"reader {model}: done")


def cmd_a2(model):
    import identity_decision as idd
    _use_gold()

    def run():
        hits = [(f.parent.name, e) for f in sorted(_paths.PAPERS.glob("*/*_full.md"))
                for e in idd.EXAMPLES if e in f.read_text(encoding="utf-8", errors="replace")]
        if hits:
            sys.exit("prompt examples printed in papers")
        res, n = [], 0
        for P, S, col, cols, k, c, shown, cap, take in idd.bundles():
            cnt = collections.Counter(P.body(k, c))
            values = ", ".join(f"{v[:30]} ({m})" for v, m in cnt.most_common(20))
            for i, x in enumerate(take, 1):
                segs = []
                for a, b in idd.legend_spans(x["text"], list(col["codes"]), **idd.VERSIONS["heading+rank"]):
                    prompt = idd.PROMPT_A.format(header=shown or "(no header printed)",
                                                 caption=f"Table caption: {cap}\n" if cap else "", values=values,
                                                 examples=cr.examples(P, k, c), where=cr.where(x["u"]),
                                                 passage=x["text"], legend=x["text"][a:b].strip())
                    ans, usage = idd.chat(prompt, model)
                    ans = ans if isinstance(ans, dict) else {}
                    segs.append({"span": [a, b], "text": x["text"][a:b], "decision": ans.get("decision") or "not established",
                                 "evidence": db.flat(ans.get("evidence")), "usage": usage})
                    n += 1
                ds = [s["decision"] for s in segs]
                dec = "this column" if "this column" in ds else "another variable" if "another variable" in ds else "not established"
                res.append({"paper": col["paper"], "column": col["column"], "uid": x["u"]["uid"], "position": i,
                            "decision": dec, "passage_text": x["text"], "segments": segs})
        v1.unload(model)
        f = db.OUT / f"identity_runA2grit_{model.split(':')[0]}_{time.strftime('%Y-%m-%d_%H%M')}.json"
        f.write_text(json.dumps({"model": model, "prompt": idd.PROMPT_A, "design": "A corrected (heading+rank)",
                                 "runs": res}, indent=1, ensure_ascii=False), encoding="utf-8")
        return len(res), n
    pairs, calls = quiet(run)
    print(f"A2 {model}: {pairs} (column, passage) pairs, {calls} calls")


def _latest(pattern, v4=False):
    """The newest file of the pattern; reader runs and their v4 rescores kept apart."""
    fs = sorted((f for f in db.OUT.glob(pattern) if f.name.endswith("_v4.json") == v4), key=lambda f: f.stat().st_mtime)
    return fs[-1] if fs else None


def cmd_rescore(name):
    import column_reader4 as cr4
    _use_gold()
    run = _latest(f"reader2_base-{name}-struct_20*.json")
    quiet(cr4.cmd_rescore, run)
    print(f"check v4 rescore of the {name} reader: done")


# --- totals ----------------------------------------------------------------------------------------------------------

def cmd_totals():
    G = json.loads(GOLD.read_text(encoding="utf-8"))
    gold = {(c["paper"], c["column"]): c for c in G["columns"]}
    a2f = _latest("identity_runA2grit_gemma4_*.json")
    A2 = {(r["paper"], r["column"], r["uid"]): r for r in json.loads(a2f.read_text(encoding="utf-8"))["runs"]}
    other_terms = collections.defaultdict(list)          # paper -> [(column, GT term)] of every coded column
    for (p, cname), c in gold.items():
        for e in c["codes"].values():
            other_terms[p].append((cname, e["meaning"]))
    acc, rows = G["accounting"], G["rows"]
    L = ["One-shot grit-only test (GRIT_TEST_PLAN_2026-12-01.md): totals only", "",
         "the inventory and the gold's accounting (codes / rows):",
         f"  inventory: {acc.get('papers with coded columns', 0)} papers with coded columns, "
         f"{acc.get('inventory coded columns', 0)} coded columns, {acc.get('inventory codes', 0)} codes"]
    for k_ in ("codes in papers without a head run (set apart)", "codes of a second trait on an already used column (set apart)"):
        L.append(f"  {k_}: {acc.get(k_, 0)}")
    for g in ("definition in the bundle", "definition missing from the bundle", "no printed definition",
              "printed term, pairing not established", "compositional"):
        L.append(f"  {g:40s} {acc.get(g, 0):4d} / {rows.get(g, 0):6d}")
    L.append(f"  definition in the bundle, in a multi-variable passage: {acc.get('definition in the bundle, in a multi-variable passage', 0)}")
    L.append("")
    mism = 0
    for name in ("gemma4", "granite4.2"):
        f3 = _latest(f"reader2_base-{name}-struct_20*.json")
        f4 = _latest(f"reader2_base-{name}-struct_20*.json", v4=True)
        if not f3 or not f4:
            L.append(f"== {name}: run missing")
            continue
        R = {"v3": {(r["paper"], r["column"]): r for r in json.loads(f3.read_text(encoding="utf-8"))["runs"]},
             "v4": {(r["paper"], r["column"]): r for r in json.loads(f4.read_text(encoding="utf-8"))["runs"]}}
        for cid, r in R["v3"].items():
            mism += {(cid[0], cid[1], u) for u in r["bundle"]} != {k_ for k_ in A2 if k_[:2] == cid}
        L.append(f"== {name} reader")
        raw_right = sum(1 for cid, c in gold.items() for code, e in c["codes"].items()
                        if e["group"] == "definition in the bundle" and R["v3"].get(cid)
                        and R["v3"][cid]["codes"][code]["answer"].get("status") == "stated"
                        and cr.right_meaning(R["v3"][cid]["codes"][code]["answer"].get("meaning") or "", e))
        c1n = acc.get("definition in the bundle", 0)
        L.append(f"  raw readings right (before any check), definitions in the bundle: {raw_right}/{c1n}"
                 + (f" ({raw_right / c1n:.1%})" if c1n else ""))
        right_by = {}
        for chk in ("v3", "v4"):
            for gate in (False, True):
                t = collections.Counter()
                rights = set()
                for cid, c in gold.items():
                    r = R[chk].get(cid)
                    if not r:
                        continue
                    for code, e in c["codes"].items():
                        d = r["codes"][code]
                        g = e["group"]
                        nrow = d["rows"]
                        if g in ("definition in the bundle", "definition missing from the bundle"):
                            t["def"] += 1
                            t["def_rows"] += nrow
                        if not d["check"]:
                            continue
                        a = d["answer"]
                        m_ = re.fullmatch(r"[Pp]?\s*(\d+)", str(a.get("passage") or "").strip())
                        if m_ and 1 <= int(m_.group(1)) <= len(r["bundle"]):
                            cited = [r["bundle"][int(m_.group(1)) - 1]]
                        else:
                            q = db.key(a.get("quote"))
                            cited = [u for u in r["bundle"] if q and q in db.key((A2.get((cid[0], cid[1], u)) or {}).get("passage_text"))]
                        if gate and not any((A2.get((cid[0], cid[1], u)) or {}).get("decision") == "this column" for u in cited):
                            continue
                        ok = cr.right_meaning(a.get("meaning") or "", e)
                        if g == "no printed definition":
                            t["c3"] += 1
                        elif g in ("definition in the bundle", "definition missing from the bundle"):
                            if ok:
                                t["right"] += 1
                                t["right_rows"] += nrow
                                t["c1"] += g == "definition in the bundle"
                                rights.add((cid, code))
                                t["multi_right"] += bool(e.get("multi"))
                            else:
                                t["wrong"] += 1
                                t["wrong_rows"] += nrow
                                if any(oc != cid[1] and cr.right_meaning(a.get("meaning") or "", {"meaning": term})
                                       for oc, term in other_terms[cid[0]]):
                                    t["wrong_variable"] += 1
                                    t["multi_wrong_variable"] += bool(e.get("multi"))
                        elif g == "printed term, pairing not established":
                            t["unest_accepted"] += 1
                            t["unest_right"] += ok
                right_by[(chk, gate)] = rights
                c1d = acc.get("definition in the bundle", 0) or 1
                ok1, ok2 = t["c1"] >= 0.9 * c1d, t["wrong"] <= 0.03 * max(t["def"], 1) and t["wrong_rows"] <= 0.015 * max(t["def_rows"], 1)
                ok3, ok4 = t["c3"] <= 2, t["right_rows"] >= 0.83 * max(t["def_rows"], 1)
                L.append(f"  {chk}{' + A2' if gate else '':5s} C1 {t['c1']}/{c1d} {t['c1'] / c1d:.1%} {'PASS' if ok1 else 'FAIL'} | "
                         f"C2 {t['wrong']}/{t['def']} codes, {t['wrong_rows']}/{t['def_rows']} rows "
                         f"({t['wrong_rows'] / max(t['def_rows'], 1):.2%}) {'PASS' if ok2 else 'FAIL'} | C3 {t['c3']} "
                         f"{'PASS' if ok3 else 'FAIL'} | C4 {t['right_rows']}/{t['def_rows']} "
                         f"{t['right_rows'] / max(t['def_rows'], 1):.1%} {'PASS' if ok4 else 'FAIL'} | wrong-variable "
                         f"{t['wrong_variable']} | multi-variable: right {t['multi_right']}, wrong-variable "
                         f"{t['multi_wrong_variable']} | unestablished accepted {t['unest_accepted']} (right {t['unest_right']})")
        for chk in ("v3", "v4"):
            gone = right_by[(chk, False)] - right_by[(chk, True)]
            nrows = sum(R[chk][cid]["codes"][code]["rows"] for cid, code in gone)
            multi = sum(bool(gold[cid]["codes"][code].get("multi")) for cid, code in gone)
            L.append(f"  right decodes A2 removes ({chk}): {len(gone)} codes, {nrows} rows; of them in multi-variable passages: {multi}")
        L.append("")
    L.append(f"columns whose reader bundle differs from A2's pairs: {mism}")
    out = db.OUT / "GRIT_TEST_TOTALS_2026-12-01.txt"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "gold":
        cmd_gold()
    elif cmd == "reader":
        cmd_reader(sys.argv[2])
    elif cmd == "a2":
        cmd_a2(sys.argv[2])
    elif cmd == "rescore":
        cmd_rescore(sys.argv[2])
    elif cmd == "totals":
        cmd_totals()
    else:
        sys.exit(__doc__)
