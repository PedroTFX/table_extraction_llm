#!/bin/bash
# cell_shape probe (scratch, 2026-12-14), nimble only. Stop with: kill -- -<pgid of this script>.
R=$HOME/table_extraction_llm; PY=$R/.venv/bin/python; O=$HOME/model_tests/orgfilter
echo "=== start $(date) code $(cd $R && git log --oneline -1 | cut -c1-40)"
cd $R/tree_extraction/src/v24
TREE_OUTPUT=$HOME/model_tests/habitat/root_tags TREE_TABLES=v24 PYTHONPATH=$PWD $PY -u $O/probe_cell_shape.py 2>&1 | grep -v Warning
curl -s localhost:11434/api/generate -d '{"model":"nimble:9b-q4-gpu","keep_alive":0}' > /dev/null
echo "=== done $(date +%T)"
