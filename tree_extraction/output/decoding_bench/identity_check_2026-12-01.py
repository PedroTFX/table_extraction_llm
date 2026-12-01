"""Checks that every 'identity.words' of gold_2026-12-01.json is printed in its paper's units (whitespace and case
forgiven, as the gold quotes are checked), and says in which unit. No model.

    PYTHONPATH=. ../../../.venv/bin/python ../../output/decoding_bench/identity_check_2026-12-01.py
-> IDENTITY_CHECK_2026-12-01.txt
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import column_reader as cr
import decode_bench as db
import full_run_v24 as fr

HERE = Path(__file__).resolve().parent
G = json.loads((HERE / "gold_2026-12-01.json").read_text(encoding="utf-8"))["columns"]
head = fr.head_runs()
cache, L, bad = {}, [], 0
for col in G:
    idn = col.get("identity")
    if not idn:
        continue
    p = col["paper"]
    if p not in cache:
        cache[p] = db.Paper(p, head)
    hits = [u for u in cache[p].units if db.key(idn["words"]) in u["key"]]
    bad += not hits
    L.append(f"  {'ok ' if hits else 'NOT PRINTED'} {p} {col['column']} [{idn['kind']}] {idn['words'][:70]!r} -> "
             + (", ".join(f"{u['uid']} ({cr.where(u)})" for u in hits[:3]) or "-"))
L.insert(0, f"identity words printed: {len(L) - bad} of {len(L)}")
(HERE / "IDENTITY_CHECK_2026-12-01.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L if bad else L[:1]))
