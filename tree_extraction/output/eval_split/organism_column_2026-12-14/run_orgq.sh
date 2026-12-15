#!/bin/bash
# organism options picked by nimble (scratch, 2026-12-14), tag stage only, then compare with the 12-11 Bonsai tags.
#   tags     column tree tag stage on the 80 tuning papers, fresh root, same settings as 12-11 (E2E_PC=run3) + E2E_ORGQ
#   compare  every table whose tags differ, both tag sets through v4's organism decision (compare_orgq.py)
# No table run, no scoring. Nimble only. Stop with: kill -- -<pgid of this script>.
R=$HOME/table_extraction_llm; PY=$R/.venv/bin/python; T=$R/tree_extraction; O=$HOME/model_tests/orgfilter
E=$HOME/model_tests/e2e_pc3; FROZEN=$T/output_frozen_109; BASE=$E/root_bonsai; ROOT=$O/root_orgq
echo "=== start $(date) code $(cd $R && git log --oneline -1 | cut -c1-40)"
mkdir -p $ROOT/eval_split $ROOT/header_tree_bench/experiments $ROOT/column_review $ROOT/full_run/tags
cp $FROZEN/eval_split/split.json $ROOT/eval_split/
cp $FROZEN/header_tree_bench/experiments/reader2_all.json $ROOT/header_tree_bench/experiments/
cp -r $T/output/column_review/reviews $ROOT/column_review/
PAPERS=$(python3 -c "import json; print(' '.join(r['paper'] for r in json.load(open('$E/score_bonsai_two_step.json')) if r['paper'] not in ('Harmon2013','Normandin2017')))")
echo "=== tags $(date +%T) papers $(echo $PAPERS | wc -w)"
cd $T/src/v24
TREE_OUTPUT=$ROOT TREE_TABLES=v24 PYTHONPATH=$O/site E2E_PC=run3 E2E_ORGQ=1 E2E_ORGQ_LOG=$O/orgq_paths.jsonl \
  $PY -u full_run_v24.py base:tag $PAPERS 2>&1 | grep -E "\[tag\]|Traceback|Error|\[e2e\]" | cut -c1-150
echo "=== compare $(date +%T)"
TREE_OUTPUT=$ROOT TREE_TABLES=v24 PYTHONPATH=$PWD $PY -u $O/compare_orgq.py $BASE/full_run/tags $ROOT/full_run/tags \
  $O/ORGQ_COMPARE 2>&1 | grep -v Warning > $O/compare.log
tail -6 $O/compare.log
curl -s localhost:11434/api/generate -d '{"model":"nimble:9b-q4-gpu","keep_alive":0}' > /dev/null
echo "=== done $(date +%T)"
