#!/bin/bash
# 2026-12-11 scratch: the audit cases (no model). Each case reads a COPY of a run root (re-assembled with provenance).
PY=$HOME/table_extraction_llm/.venv/bin/python
M=$HOME/model_tests/miss_trace
B=$M/bundle
cd $HOME/table_extraction_llm/tree_extraction/src/v24
run() {   # $1 root dir name, $2 case dir, $3 paper, $4 trace, $5 spec
  echo "=== $2 ($1) $(date +%T)"
  TREE_OUTPUT=$M/$1 $PY $M/case_bundle.py $B/$2 $3 $4 "$5" 2>&1 | grep -v RuntimeWarning | tail -3
}
run root_gemma 1_Schirmel2012_spurious_rows Schirmel2012 $M/trace_gemma.json '{"traits": null, "fp": true, "max_rows": 80}'
run root_gemma 2_Cao2024_column_role/gemma Cao2024 $M/trace_gemma.json '{"traits": ["Functional feeding guild", "Body size", "Locomotion"], "tables": [7, 5]}'
run root_frozen 2_Cao2024_column_role/frozen Cao2024 /dev/null '{"traits": ["Functional feeding guild", "Body size", "Locomotion"], "tables": [7, 5]}'
run root_gemma 3_Chichorro2022_unread_table Chichorro2022 $M/trace_gemma.json '{"traits": null, "max_rows": 60}'
run root_gemma 4_Viza2023_representation Viza2023 $M/trace_gemma.json '{"traits": ["Flight Season", "Body Length", "Dispersion Behaviour"], "tables": [7]}'
run root_gemma 5_Eckert2023_decoder Eckert2023 $M/trace_gemma.json '{"traits": ["Forage strategy", "Habitat position"]}'
run root_gemma 6_Brant2021_trait_remapping Brant2021 $M/trace_gemma.json '{"traits": ["head width", "intertegular distance"]}'
run root_gemma 7_Noriega2023_gemma_vs_bonsai/gemma Noriega2023 $M/trace_gemma.json '{"traits": ["Biomass", "Body Mass", "Head Width", "Elytra Length", "Relocation Size"], "max_rows": 80}'
run root_bonsai 7_Noriega2023_gemma_vs_bonsai/bonsai Noriega2023 $M/trace_bonsai_noriega.json '{"traits": ["Biomass", "Body Mass", "Head Width", "Elytra Length", "Relocation Size"], "max_rows": 80}'
echo "=== done $(date +%T)"
