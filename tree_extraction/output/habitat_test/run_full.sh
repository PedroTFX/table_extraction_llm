#!/bin/bash
# habitat test, step 3 (scratch, 2026-12-14): full table run of the papers the place split changes, seeded with the
# merged tags (the Bonsai run's tags of 2026-12-11 + only the split's changes) and that run's legend inventories (they
# do not depend on tags), same settings (Bonsai reader, E2E_PC=run3, no wide tables) plus E2E_HAB=1. Scores this root
# and the Bonsai run of 2026-12-11 on the same papers. Stop with: kill -- -<pgid of this script>.
R=$HOME/table_extraction_llm; PY=$R/.venv/bin/python; T=$R/tree_extraction; H=$HOME/model_tests/habitat
E=$HOME/model_tests/e2e_pc3; FROZEN=$T/output_frozen_109; ROOT=$H/root_hab; BASE=$E/root_bonsai
PAPERS=$(cd $H/root_merged/full_run/tags && ls *.json | sed 's/\.json$//' | tr '\n' ' ')
echo "=== start $(date) code $(cd $R && git log --oneline -1 | cut -c1-40) papers $(echo $PAPERS | wc -w)"
mkdir -p $ROOT/eval_split $ROOT/header_tree_bench/experiments $ROOT/column_review $ROOT/full_run/tags $ROOT/decode_key/inventory
cp $FROZEN/eval_split/split.json $ROOT/eval_split/
cp $FROZEN/header_tree_bench/experiments/reader2_all.json $ROOT/header_tree_bench/experiments/
cp -r $T/output/column_review/reviews $ROOT/column_review/
for p in $PAPERS; do
  cp $H/root_merged/full_run/tags/$p.json $ROOT/full_run/tags/
  [ -f $BASE/decode_key/inventory/$p.json ] && cp $BASE/decode_key/inventory/$p.json $ROOT/decode_key/inventory/
done
unload() { for m in gemma4:e4b-it-qat bonsai2.5:27b-q2 nimble:9b-q4-gpu; do curl -s localhost:11434/api/generate -d "{\"model\":\"$m\",\"keep_alive\":0}" > /dev/null; done; }
score() { L=$(mktemp -d); for p in $PAPERS; do [ -d $1/$p ] && ln -s $1/$p $L/$p; done
  (cd $T/src/v24 && $PY -u $HOME/e2e_reader/score_latest.py $L $2 2>&1 | grep -E "^->|Traceback|Error"); rm -rf $L; }
export TREE_OUTPUT=$ROOT TREE_TABLES=v24 PYTHONPATH=$H/site E2E_PC=run3 E2E_HAB=1 E2E_READER=bonsai2.5:27b-q2
cd $T/src/prose
echo "=== tables $(date +%T)"; $PY -u two_step.py --step 1 $PAPERS 2>> $H/full.detail.log | grep -E "^step" | cut -c1-160
unload
unset TREE_OUTPUT TREE_TABLES PYTHONPATH E2E_PC E2E_HAB E2E_READER
echo "=== score $(date +%T)"
score $ROOT/two_step $H/score_hab.json
score $BASE/two_step $H/score_base30.json
echo "=== done $(date +%T)"
