#!/bin/bash
# 2026-12-11 scratch: misses of frozen v24, the gemma run and the Bonsai run (two_step output, 82 tuning papers).
# No model; the repeatable scorer only. Output ~/model_tests/e2e_pc3/misses/<run>.json
R=$HOME/table_extraction_llm
PY=$R/.venv/bin/python
T=$R/tree_extraction
E=$HOME/model_tests/e2e_pc3
M=$E/misses
PAPERS=$(tail -n +2 $T/output_frozen_109/tuning_summary.csv | cut -d, -f1 | paste -sd,)
cd $T/src/v24
for pair in "frozen $T/output_frozen_109" "gemma $E/root_gemma" "bonsai $E/root_bonsai"; do
  set -- $pair
  echo "=== $1 $(date +%T)"
  TREE_OUTPUT=$2 $PY -u $M/misses_extract.py $1 $2/two_step $M/$1.json "$PAPERS" 2>&1 | grep -vE "^\s*$" | tail -n 90
done
echo "=== done $(date +%T)"
