#!/bin/bash
# habitat test, step 1 (scratch, 2026-12-14): the column tree's tag stage only, with the place split, on the 80 tuning
# papers, in a fresh root. Same reader settings as the Bonsai run of 2026-12-11 (E2E_PC=run3); no decoding here.
R=$HOME/table_extraction_llm; PY=$R/.venv/bin/python; T=$R/tree_extraction; H=$HOME/model_tests/habitat
FROZEN=$T/output_frozen_109; ROOT=$H/root_tags
PAPERS=$(python3 -c "import json; print(' '.join(r['paper'] for r in json.load(open('$HOME/model_tests/e2e_pc3/score_bonsai_two_step.json')) if r['paper'] not in ('Harmon2013','Normandin2017')))")
echo "=== start $(date) code $(cd $R && git log --oneline -1 | cut -c1-40) papers $(echo $PAPERS | wc -w)"
mkdir -p $ROOT/eval_split $ROOT/header_tree_bench/experiments $ROOT/column_review
cp $FROZEN/eval_split/split.json $ROOT/eval_split/
cp $FROZEN/header_tree_bench/experiments/reader2_all.json $ROOT/header_tree_bench/experiments/
cp -r $T/output/column_review/reviews $ROOT/column_review/
cd $T/src/v24
export TREE_OUTPUT=$ROOT TREE_TABLES=v24 PYTHONPATH=$H/site E2E_PC=run3 E2E_HAB=1 HAB_PATHS=$ROOT/paths.jsonl
$PY -c "import column_tree as ct; t = ct.render(); i = t.find('[record_context]'); print(t[i:i+2600])"
$PY -u full_run_v24.py base:tag $PAPERS
curl -s localhost:11434/api/generate -d '{"model":"nimble:9b-q4-gpu","keep_alive":0}' > /dev/null
echo "=== done $(date +%T)"
