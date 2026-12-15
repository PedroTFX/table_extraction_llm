"""habitat test hook (scratch, 2026-12-14), a copy of the e2e_pc3 hook plus the habitat change:
  E2E_PC=<run|run2|run3>    column_tree gets the property_check node after kind = organism_property (pc_nodes.py)
  E2E_HAB=1                 column_tree's record_context 'place' splits into named place / kind of habitat (hab_nodes.py)
  E2E_READER=<ollama tag>   decoder.GEMMA, the text reader, is that model
Each module is patched as soon as it has finished importing. Messages go to stderr only."""
import builtins
import os
import sys

import hab_nodes
import pc_nodes

_WANT = {n for n, v in (("column_tree", os.environ.get("E2E_PC") or os.environ.get("E2E_HAB")),
                        ("decoder", os.environ.get("E2E_READER"))) if v}
_done, _busy, _imp = set(), [False], builtins.__import__


def _ready(name):
    m = sys.modules.get(name)
    spec = getattr(m, "__spec__", None)
    return m if m is not None and not getattr(spec, "_initializing", False) else None


def _patch():
    for name in _WANT - _done:
        m = _ready(name)
        if m is None:
            continue
        if name == "column_tree" and hasattr(m, "NODES") and hasattr(m, "validate"):
            run = os.environ.get("E2E_PC")
            if run:
                m.NODES["property_check"] = pc_nodes.NODES[run]
                m.NODES["kind"]["options"]["organism_property"]["next"] = "property_check"
                m.validate()
                print(f"[e2e] property_check {run} in {m.__file__}", file=sys.stderr, flush=True)
            if os.environ.get("E2E_HAB"):
                hab_nodes.apply(m)
                print(f"[e2e] habitat place split in {m.__file__}", file=sys.stderr, flush=True)
        elif name == "decoder" and hasattr(m, "GEMMA"):
            m.GEMMA = os.environ["E2E_READER"]
            print(f"[e2e] text reader {m.GEMMA} in {m.__file__}", file=sys.stderr, flush=True)
        else:
            continue
        _done.add(name)


def _hook(*a, **k):
    r = _imp(*a, **k)
    if _WANT - _done and not _busy[0]:
        _busy[0] = True
        try:
            _patch()
        finally:
            _busy[0] = False
    return r


if _WANT:
    builtins.__import__ = _hook
