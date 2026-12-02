#!/bin/sh
# Stage 1 name audit (DECODING_PROTOCOL_2026-12-02.md, section 7). Names only, no pipeline code.
# grit-only names are never printed: a paper that also appears in a grit source is only counted.
cd ~/table_extraction_llm || exit 1
T=$(mktemp -d)
ls -d data/un_processed_papers/*/ | xargs -n1 basename | sort > $T/names
find tree_extraction/output > $T/out_paths
find tree_extraction/output_grit data/grit_testing > $T/grit_paths
find data/Jakub_papers > $T/jakub_paths
ls tree_extraction/output/eval_split/*.json tree_extraction/output/decoding_bench/gold*.json 2>/dev/null > $T/content_files
echo "sources checked:"
echo "  run folders and files under tree_extraction/output: $(wc -l < $T/out_paths) paths"
echo "  grit: tree_extraction/output_grit + data/grit_testing: $(wc -l < $T/grit_paths) paths"
echo "  Jakub sets: data/Jakub_papers: $(wc -l < $T/jakub_paths) paths"
echo "  split and gold files (content): $(wc -l < $T/content_files) files:"; sed 's/^/    /' $T/content_files
n_all=0; n_out=0; n_grit=0; n_jak=0; n_con=0; n_ok=0
: > $T/eligible
while read p; do
  n_all=$((n_all+1))
  rx="(^|/)$p([/_.-]|$)"
  o=0; g=0; j=0; c=0
  grep -Eq "$rx" $T/out_paths && o=1
  grep -Eq "$rx" $T/grit_paths && g=1
  grep -Eq "$rx" $T/jakub_paths && j=1
  [ -s $T/content_files ] && xargs grep -lqw -- "$p" < $T/content_files 2>/dev/null && c=1
  n_out=$((n_out+o)); n_grit=$((n_grit+g)); n_jak=$((n_jak+j)); n_con=$((n_con+c))
  if [ $o = 0 ] && [ $g = 0 ] && [ $j = 0 ] && [ $c = 0 ]; then n_ok=$((n_ok+1)); echo "$p" >> $T/eligible; fi
done < $T/names
echo "paper folders: $n_all"
echo "  in a tree_extraction/output run: $n_out"
echo "  in a grit source (count only): $n_grit"
echo "  in the Jakub sets: $n_jak"
echo "  named in a split or gold file: $n_con"
echo "eligible (in none of these): $n_ok"
sed 's/^/  /' $T/eligible
rm -r $T
