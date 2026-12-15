"""A follow-up question after kind = organism_property (test, 2026-12-10). Scratch: nothing in src changes; the node is
added to column_tree.NODES in memory only.

  python property_check_test.py run     role bench, nimble, 6 a call   -> ~/model_tests/property_check/run/results.json
  python property_check_test.py score   against ~/model_tests/role_bench/nimble (today's baseline)
                                        -> property_check/SCORE.txt, ROWS.json
"""
import collections, json, os, sys
from pathlib import Path

SRC = Path.home() / "table_extraction_llm" / "tree_extraction" / "src" / "v24"
os.chdir(SRC)
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(Path.home() / "model_tests"))
import column_tree as ct   # noqa: E402
import prompt_ab as pa     # noqa: E402

BASE = Path.home() / "model_tests" / "property_check"
BASE.mkdir(exist_ok=True)
RUN = os.environ.get("PC_RUN", "run")   # run = first wording (2026-12-11 00:06), run2 = the corrected options
WORDING = os.environ.get("PC_NODE", RUN)                          # which node text: run / run2 / run3
MODEL = os.environ.get("PC_MODEL", "nimble:9b-q4-gpu")
BASELINE = os.environ.get("PC_BASE", "nimble")                     # ~/model_tests/role_bench/<tag>, same model, frozen tree
PAPERS = sorted(p for p, g in pa.SPLIT.items() if g in ("dev", "held_a"))

NODE = {
    "question": "Column '{h}' (values: {values}).{facts} Is it about the organism itself, or about the study's "
                "sampling or analysis?",
    "options": {
        "organism": {
            "description": "A characteristic of the organism, colony or species itself: what it is like, how it "
                           "functions or behaves, its ecological relationships or its life history, as measured in "
                           "the study or reported in the literature. It includes numbers that belong to the "
                           "organism (also counts, when they hold for the individual, colony or species wherever it "
                           "lives), measures of how strongly the species is tied to a kind of habitat, food or "
                           "condition, and summaries (mean, range, spread) of such characteristics. A value "
                           "measured on one sampled individual still belongs to that individual. It must describe "
                           "the organism, not the site, plot, trap, date or sample where it was found.",
            "next": "organism_property"},
        "found_in_sampling": {
            "description": "How many individuals the study itself found, or whether it found them, at one of its "
                           "own sites, plots, traps, habitats, elevations or dates: the values belong to that place "
                           "or time of the study, not to the organism. Also a relative abundance or a frequency of "
                           "capture.",
            "field": None},
        "record_or_sampling_detail": {
            "description": "Where, when, how or by whom the records were taken: a site or plot code, a habitat "
                           "sampled, a date, a trap type, a collector or observer, the sex or role of the measured "
                           "individual.",
            "next": "record_context"},
        "analysis_result": {
            "description": "A number the study derived for its analysis rather than a characteristic: a score on "
                           "an ordination or principal-component axis, a loading, a model term, coefficient or test "
                           "result, a genetic marker, or a genetic diversity or differentiation index.",
            "field": None},
        "code_or_reference": {
            "description": "A code or abbreviation standing for the organism's name; a record, specimen, colony, "
                           "lineage or row number; a reference to a publication; a remark.",
            "next": "other"},
    },
}


NODE2 = {"question": NODE["question"], "options": dict(NODE["options"])}
NODE2["options"].update({
    "found_in_sampling": {
        "description": "How many organisms the study found, or whether it found them, at a particular place, sampling "
                       "unit or time. The value describes the result of sampling at that place or time, not a "
                       "characteristic of the organism itself. It includes counts, percentages, relative abundance and "
                       "frequency of capture. A habitat in this category is the habitat where the study sampled, not a "
                       "habitat preference of the species.",
        "field": None},
    "record_or_sampling_detail": {
        "description": "Information about the record or how it was collected: where, when, how or by whom the "
                       "organism was sampled, or details identifying the sampled individual or record. It includes "
                       "site, plot or sample identifiers, the habitat sampled, dates, traps, collection methods, "
                       "collectors, observers, and the sex or role of the sampled individual when these describe the "
                       "record rather than a characteristic being studied.",
        "next": "record_context"},
    "analysis_result": {
        "description": "A value produced by analysing the study's data, rather than a characteristic of the organism "
                       "or the result of sampling. It describes what an analysis calculated or found, such as a "
                       "position or score on an analysis axis, a contribution or loading, a model term, coefficient or "
                       "test result, or a genetic analysis measure.",
        "field": None},
    "code_or_reference": {
        "description": "An identifier or note that points to something or provides information about a record, rather "
                       "than describing a characteristic of the organism, a sampling result or an analysis result. It "
                       "includes codes or abbreviations identifying an organism, specimen, colony or lineage, record or "
                       "row numbers, publication references, and remarks. A code that represents a biological category "
                       "or characteristic is not an identifier.",
        "next": "other"},
})


NODE3 = {"question": NODE["question"], "options": dict(NODE2["options"])}   # run 2 without the habitat sentence,
NODE3["options"]["found_in_sampling"] = {                                    # with the study's own sites, plots...
    "description": "How many organisms the study found, or whether it found them, at one of the study's own sites, "
                   "plots, traps or dates. The value describes the result of sampling at that place or time, not a "
                   "characteristic of the organism itself. It includes counts, percentages, relative abundance and "
                   "frequency of capture.",
    "field": None}


def install():
    ct.NODES["property_check"] = {"run2": NODE2, "run3": NODE3}.get(WORDING, NODE)
    ct.NODES["kind"]["options"]["organism_property"]["next"] = "property_check"
    ct.validate()


def run():
    import role_bench  # noqa: F401  (patches DecisionClient._ask_part for long prompts)
    install()
    pa.OUT = BASE / RUN
    pa.MODEL = (MODEL, 6)
    (BASE / f"TREE_{RUN}.txt").write_text(ct.render(), encoding="utf-8")
    pa.run([], PAPERS, "old")


def score():
    base = json.loads((Path.home() / f"model_tests/role_bench/{BASELINE}/results.json").read_text(encoding="utf-8"))
    new = json.loads((BASE / RUN / "results.json").read_text(encoding="utf-8"))
    c, flips, rows = collections.Counter(), [], []
    for p, r in new.items():
        bt = {e["table"]: e for e in base.get(p, {}).get("tables", [])}
        for e in r["tables"]:
            b = bt.get(e["table"])
            if not b:
                continue
            for h, (lab, _ev) in e["labels"].items():
                if lab == "unsure":
                    continue
                g0 = (b["pred"].get("old", {}).get(h) or [None])[0]
                g1 = (e["pred"].get("old", {}).get(h) or [None])[0]
                if g0 is None or g1 is None:
                    continue
                side = "used" if lab != "none" else "none"
                path = " > ".join(e["paths"].get("old", {}).get(h, []) or []) if isinstance(
                    e["paths"].get("old", {}).get(h), list) else str(e["paths"].get("old", {}).get(h, ""))
                c[(side, "n")] += 1
                c[(side, "r0")] += pa.right(g0, lab)
                c[(side, "r1")] += pa.right(g1, lab)
                c[(side, "chg")] += g0 != g1
                rows.append({"table": e["table"], "header": h, "label": lab, "side": side, "base": g0, "new": g1,
                             "path": path})
                if g0 != g1:
                    flips.append(f"  {side:4s} {e['table']:24s} {h[:30]:30s} {lab:22s} {g0:22s} -> {g1:22s}  {path[-90:]}")
    L = [f"Follow-up question after kind = organism_property (property_check, wording {WORDING}), {MODEL}, frozen wording otherwise.",
         f"Baseline: {BASELINE} on the frozen tree (role_bench, 2026-12-10). 'used' = GT columns; 'none' = columns the GT doesn't use.", ""]
    for side in ("used", "none"):
        L.append(f"{side:4s} n={c[(side, 'n')]:5d}  right {c[(side, 'r0')]:5d} -> {c[(side, 'r1')]:5d}   "
                 f"tag changed {c[(side, 'chg')]}")
    L += ["", "Changed tags (side, table, column, GT label, before -> after, end of the new path):"] + sorted(flips)
    (BASE / f"SCORE_{RUN}.txt").write_text("\n".join(L), encoding="utf-8")
    (BASE / f"ROWS_{RUN}.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    print("\n".join(L[:6]))


if __name__ == "__main__":
    {"run": run, "score": score}[sys.argv[1]]()
