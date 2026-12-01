"""
grit_key_inventory.py (2026-12-01): a blind inventory of the grit-only papers' GT answer key, to learn whether they
hold a usable unseen sample for the decoding test (CANDIDATE_CONFIG_2026-12-01.md). No model.

grit-only = the folders of data/grit_testing whose name (case, accents and punctuation ignored) is none of the 109
papers of split_v15.json. Each one's key is built by decode_key.build_key, the rules alone: the by-eye exclusions of
decode_key.NOT_LEGENDS name tuning papers only, so none applies here, and some coded columns may not be legends.

Counts only. No paper name, code, meaning or per-paper figure is printed or written; every call's own output is
swallowed; a paper that fails is counted, not named.

    TREE_PAPERS=<repo>/data/grit_testing TREE_OUTPUT=<repo>/tree_extraction/output_grit python grit_key_inventory.py
    -> tree_extraction/output/decoding_bench/GRIT_KEY_INVENTORY_2026-12-01.txt
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import signal
import sys
import unicodedata

import _paths

if _paths.PAPERS.name != "grit_testing":
    sys.exit("set TREE_PAPERS to data/grit_testing (and TREE_OUTPUT to output_grit) first")

import column_role_bench as crb                         # noqa: E402  (after the path check)
import decode_key as dk                                 # noqa: E402

SPLIT = _paths.SUB / "output" / "eval_split" / "split_v15.json"
OUTF = _paths.SUB / "output" / "decoding_bench" / "GRIT_KEY_INVENTORY_2026-12-01.txt"
PER_PAPER = 300                                         # seconds; a paper over it is counted, not named


def nm(s):
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z0-9]", "", "".join(ch for ch in s if not unicodedata.combining(ch)).casefold())


def main():
    in109 = {nm(p) for p in json.loads(SPLIT.read_text(encoding="utf-8"))["assign"]}
    folders = sorted(d for d in _paths.PAPERS.iterdir() if d.is_dir())
    grit_only = [d for d in folders if nm(d.name) not in in109]
    c = dict(folders=len(folders), grit_only=len(grit_only), with_inputs=0, failed=0, with_key=0, with_coded=0,
             coded_cols=0, codes=0, plain_cols=0)
    sink = io.StringIO()
    c["timed_out"] = 0
    prog = OUTF.with_suffix(".progress")

    def _alarm(*_):
        raise TimeoutError

    signal.signal(signal.SIGALRM, _alarm)
    for i, d in enumerate(grit_only, 1):
        prog.write_text(f"{i - 1} of {len(grit_only)} papers done\n", encoding="utf-8")   # a count, never a name
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            try:
                if not crb.paper_inputs(d):
                    continue
                c["with_inputs"] += 1
                signal.alarm(PER_PAPER)
                found, _grids = dk.build_key(d.name)
            except TimeoutError:                         # counted, never named
                c["timed_out"] += 1
                continue
            except Exception:
                c["failed"] += 1
                continue
            finally:
                signal.alarm(0)
        coded = [e for e in found.values() if e["kind"] == "coded"]
        c["with_key"] += bool(found)
        c["with_coded"] += bool(coded)
        c["coded_cols"] += len(coded)
        c["codes"] += sum(len(e["coded"]) for e in coded)
        c["plain_cols"] += sum(e["kind"] == "plain" for e in found.values())
        sink.seek(0)
        sink.truncate()
    prog.unlink(missing_ok=True)
    L = ["grit-only answer-key inventory (blind; decode_key's rules alone; counts only)", "",
         f"grit_testing folders: {c['folders']}; grit-only (not among the 109): {c['grit_only']}",
         f"grit-only papers with a paper text and a GT workbook: {c['with_inputs']} (failed to parse: {c['failed']}; "
         f"over the {PER_PAPER}-second limit per paper: {c['timed_out']})",
         f"papers with any key column: {c['with_key']}",
         f"papers with GT-coded columns: {c['with_coded']}",
         f"GT-coded columns: {c['coded_cols']}",
         f"codes (code -> GT term pairs) in those columns: {c['codes']}",
         f"plain key columns (cells kept as printed), for reference: {c['plain_cols']}",
         "",
         "for comparison, the same rules on the 109 set gave the decoding key of 69 papers; the by-eye exclusions",
         "(decode_key.NOT_LEGENDS) applied there do not apply here, so these counts may include some non-legend columns"]
    OUTF.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
