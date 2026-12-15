#!/bin/bash
# Stage A test with controls (scratch, 2026-12-14), tag stage only, nimble only, then compare with the 12-11 Bonsai tags.
#   rep      unchanged tags on 10 papers (run-to-run check; expected identical)
#   noneword the organism question's 'none' reworded, same meaning, 80 papers (prompt-perturbation control)
#   role     Stage A: organism options from the role question, 80 papers
# Each root is compared with compare_orgq.py (both tag sets through v4). Stop with: kill -- -<pgid of this script>.
R=$HOME/table_extraction_llm; PY=$R/.venv/bin/python; T=$R/tree_extraction; O=$HOME/model_tests/orgfilter
E=$HOME/model_tests/e2e_pc3; FROZEN=$T/output_frozen_109; BASE=$E/root_bonsai
echo "=== start $(date) code $(cd $R && git log --oneline -1 | cut -c1-40)"
seed() { mkdir -p $1/eval_split $1/header_tree_bench/experiments $1/column_review $1/full_run/tags
  cp $FROZEN/eval_split/split.json $1/eval_split/
  cp $FROZEN/header_tree_bench/experiments/reader2_all.json $1/header_tree_bench/experiments/
  cp -r $T/output/column_review/reviews $1/column_review/; }
ALL=$(python3 -c "import json; print(' '.join(r['paper'] for r in json.load(open('$E/score_bonsai_two_step.json')) if r['paper'] not in ('Harmon2013','Normandin2017')))")
REP="Cao2024 Russo2017 Renoz2020 Guariento2020 Vidal2023 Gathof2022 Torok2022 Cajaiba2022 Braschler2021 Wallon2024"
cd $T/src/v24
run() {  # name, papers, env...
  local name=$1 papers=$2; shift 2
  echo "=== $name tags $(date +%T) papers $(echo $papers | wc -w)"
  seed $O/root_$name
  env TREE_OUTPUT=$O/root_$name TREE_TABLES=v24 PYTHONPATH=$O/site E2E_PC=run3 "$@" \
    $PY -u full_run_v24.py base:tag $papers 2>&1 | grep -E "Traceback|Error|\[e2e\]" | cut -c1-150
  echo "=== $name compare $(date +%T) ($(ls $O/root_$name/full_run/tags | wc -l) papers tagged)"
  TREE_OUTPUT=$O/root_$name TREE_TABLES=v24 PYTHONPATH=$PWD $PY -u $O/compare_orgq.py $BASE/full_run/tags \
    $O/root_$name/full_run/tags $O/CMP_$name 2>&1 | grep -v Warning > $O/compare_$name.log
  tail -5 $O/compare_$name.log
}
rm -f $O/role_paths.jsonl
run rep "$REP"
run noneword "$ALL" E2E_NONEWORD=1
run role "$ALL" E2E_ROLE=1 E2E_ROLE_LOG=$O/role_paths.jsonl
curl -s localhost:11434/api/generate -d '{"model":"nimble:9b-q4-gpu","keep_alive":0}' > /dev/null
echo "=== done $(date +%T)"
