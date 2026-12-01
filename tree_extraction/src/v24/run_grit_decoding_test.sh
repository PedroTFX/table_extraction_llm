#!/bin/sh
# The one-shot grit-only decoding test (output/decoding_bench/GRIT_TEST_PLAN_2026-12-01.md), run once, on the remote.
# Blind: only the totals command's output is meant to be read. One model at a time: gemma (reader, then A2), granite.
set -e
cd "$(dirname "$0")"
export TREE_PAPERS="$HOME/table_extraction_llm/data/grit_testing"
export TREE_OUTPUT="$HOME/table_extraction_llm/tree_extraction/output_grit"
export PYTHONPATH=.
PY=../../../.venv/bin/python
$PY grit_decoding_test.py reader gemma4:e4b-it-qat
$PY grit_decoding_test.py a2 gemma4:e4b-it-qat
$PY grit_decoding_test.py reader granite4.2:8b
$PY grit_decoding_test.py rescore gemma4
$PY grit_decoding_test.py rescore granite4.2
$PY grit_decoding_test.py totals
