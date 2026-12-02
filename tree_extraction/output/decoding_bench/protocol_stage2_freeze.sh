#!/bin/sh
# Stage 2 freeze (DECODING_PROTOCOL_2026-12-02.md): SHA-256 manifests and archives of the grit and tuning baselines.
# Outside the repo; manifests are sealed (they hold grit paper names) and are never printed. Only counts, sizes and
# hashes of the manifest/archive files are written to the log.
set -e
F=$HOME/frozen_baselines/decoding_protocol_2026-12-02
R=$HOME/table_extraction_llm
if [ -e "$F" ]; then echo "exists already: $F"; exit 1; fi
mkdir -p "$F"
cd "$R"
echo "start $(date -u +%FT%TZ)  repo HEAD $(git rev-parse --short HEAD)"
find tree_extraction/output_grit data/grit_testing -type f -print0 | sort -z | xargs -0 sha256sum > "$F/MANIFEST_grit.sha256"
find tree_extraction/output data/un_processed_papers -type f -print0 | sort -z | xargs -0 sha256sum > "$F/MANIFEST_tuning.sha256"
echo "manifests written $(date -u +%FT%TZ)"
tar -czf "$F/grit_baseline.tar.gz" tree_extraction/output_grit data/grit_testing
tar -czf "$F/tuning_baseline.tar.gz" tree_extraction/output data/un_processed_papers
echo "archives written $(date -u +%FT%TZ)"
# nothing may have changed while archiving: re-hash and compare
find tree_extraction/output_grit data/grit_testing -type f -print0 | sort -z | xargs -0 sha256sum | cmp -s - "$F/MANIFEST_grit.sha256" && echo "grit unchanged during freeze" || echo "GRIT CHANGED DURING FREEZE"
find tree_extraction/output data/un_processed_papers -type f -print0 | sort -z | xargs -0 sha256sum | cmp -s - "$F/MANIFEST_tuning.sha256" && echo "tuning unchanged during freeze" || echo "TUNING CHANGED DURING FREEZE"
cd "$F"
sha256sum MANIFEST_grit.sha256 MANIFEST_tuning.sha256 grit_baseline.tar.gz tuning_baseline.tar.gz > SHA256SUMS
echo "files: grit $(wc -l < MANIFEST_grit.sha256), tuning $(wc -l < MANIFEST_tuning.sha256)"
du -h grit_baseline.tar.gz tuning_baseline.tar.gz
cat SHA256SUMS
chmod -R a-w "$F"
echo "done $(date -u +%FT%TZ)"
