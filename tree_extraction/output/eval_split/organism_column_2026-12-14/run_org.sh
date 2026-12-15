#!/bin/bash
# organism-filter test (scratch, 2026-12-14): column_tree counts qualified Latin names ('Genus epithet-type', 'Genus
# cf. epithet') as two-word names and offers columns mixing genera and species (org_nodes.py, E2E_ORG=1). Steps:
#   set    code only: family/genus papers + Cao2024 + papers whose questions change (make_set.py)
#   tags   the column tree's tag stage on the set, fresh root, same settings as the Bonsai run of 2026-12-11 + E2E_ORG
#   merge  12-11 tags + only the changed tables' new tags (merge.py); other differences are noise, listed
#   tables full table run of the papers whose merged tags differ, Bonsai reader, the 12-11 legend inventories
#   score  this root and the 12-11 Bonsai run on the same papers (compare.py)
# Stop with: kill -- -<pgid of this script>.
R=$HOME/table_extraction_llm; PY=$R/.venv/bin/python; T=$R/tree_extraction; O=$HOME/model_tests/orgfilter
E=$HOME/model_tests/e2e_pc3; FROZEN=$T/output_frozen_109; BASE=$E/root_bonsai
echo "=== start $(date) code $(cd $R && git log --oneline -1 | cut -c1-40)"
seed() { mkdir -p $1/eval_split $1/header_tree_bench/experiments $1/column_review $1/full_run/tags $1/decode_key/inventory
  cp $FROZEN/eval_split/split.json $1/eval_split/
  cp $FROZEN/header_tree_bench/experiments/reader2_all.json $1/header_tree_bench/experiments/
  cp -r $T/output/column_review/reviews $1/column_review/; }
unload() { for m in gemma4:e4b-it-qat bonsai2.5:27b-q2 nimble:9b-q4-gpu; do
  curl -s localhost:11434/api/generate -d "{\"model\":\"$m\",\"keep_alive\":0}" > /dev/null; done; }
cd $T/src/v24
echo "=== set $(date +%T)"
TREE_OUTPUT=$HOME/model_tests/habitat/root_tags TREE_TABLES=v24 PYTHONPATH=$PWD $PY -u $O/make_set.py 2>&1 | grep -v Warning
SET=$(python3 -c "import json; print(' '.join(json.load(open('$O/set.json'))['set']))")
echo "=== tags $(date +%T) papers $(echo $SET | wc -w)"
seed $O/root_tags
TREE_OUTPUT=$O/root_tags TREE_TABLES=v24 PYTHONPATH=$O/site E2E_PC=run3 E2E_ORG=1 \
  $PY -u full_run_v24.py base:tag $SET 2>&1 | grep -E "\[tag\]|Traceback|Error|\[e2e\]" | cut -c1-150
unload
echo "=== merge $(date +%T)"
python3 $O/merge.py | tail -40
PAPERS=$(cd $O/root_merged/full_run/tags 2>/dev/null && ls *.json 2>/dev/null | sed 's/\.json$//' | tr '\n' ' ')
if [ -z "$PAPERS" ]; then echo "=== nothing to rerun"; echo "=== done $(date +%T)"; exit 0; fi
ROOT=$O/root_org; seed $ROOT
for p in $PAPERS; do cp $O/root_merged/full_run/tags/$p.json $ROOT/full_run/tags/
  [ -f $BASE/decode_key/inventory/$p.json ] && cp $BASE/decode_key/inventory/$p.json $ROOT/decode_key/inventory/; done
echo "=== tables $(date +%T) papers $(echo $PAPERS | wc -w): $PAPERS"
cd $T/src/prose
TREE_OUTPUT=$ROOT TREE_TABLES=v24 PYTHONPATH=$O/site E2E_PC=run3 E2E_ORG=1 E2E_READER=bonsai2.5:27b-q2 \
  $PY -u two_step.py --step 1 $PAPERS 2>> $O/full.detail.log | grep -E "^step" | cut -c1-160
unload
echo "=== score $(date +%T)"
score() { L=$(mktemp -d); for p in $PAPERS; do [ -d $1/$p ] && ln -s $1/$p $L/$p; done
  (cd $T/src/v24 && $PY -u $HOME/e2e_reader/score_latest.py $L $2 2>&1 | grep -E "^->|Traceback|Error"); rm -rf $L; }
score $ROOT/two_step $O/score_org.json
score $BASE/two_step $O/score_base.json
python3 $O/compare.py
echo "=== done $(date +%T)"
