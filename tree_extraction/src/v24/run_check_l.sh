#!/bin/sh
# check L (output/decoding_bench/CHECK_L_PLAN_2026-12-02.md), on the remote. One model: gemma4:e4b-it-qat, the verifier.
#   sh run_check_l.sh tuning   rescore of both step-3A readers' answers, the pairing self-test, the analysis
#   sh run_check_l.sh grit     the grit-only rescore (blind, second use) and its totals
set -e
cd "$(dirname "$0")"
export PYTHONPATH=.
PY=../../../.venv/bin/python
M=gemma4:e4b-it-qat
case "$1" in
tuning)
  D=../../output/decoding_bench
  $PY column_verifier.py rescore $D/reader2_base-gemma4-struct_2026-12-01_1256.json $M
  $PY column_verifier.py rescore $D/reader2_base-granite4.2-struct_2026-12-01_1258.json $M
  $PY column_verifier.py selftest $M
  $PY column_verifier.py analysis
  ;;
grit)
  export TREE_PAPERS="$HOME/table_extraction_llm/data/grit_testing"
  export TREE_OUTPUT="$HOME/table_extraction_llm/tree_extraction/output_grit"
  $PY grit_check_l.py rescore gemma4
  $PY grit_check_l.py rescore granite4.2
  $PY grit_check_l.py totals
  ;;
*)
  echo "usage: sh run_check_l.sh tuning|grit"; exit 2 ;;
esac
