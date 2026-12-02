# Decoding protocol, stage 2: the frozen baseline (2026-12-02)

**Protocol:** `tree_extraction/DECODING_PROTOCOL_2026-12-02.md` (f20cc374), section 7, stage 2. Stage 1
(`PROTOCOL_STAGE1_AUDIT_2026-12-02.md`) made grit-only the final test.

**How this was gathered:** read-only checks on the remote: git reflog, file dates and counts, `ollama list`, and the
code at the run's commit. No pipeline code was run. No grit-only paper name, value or per-case output was read or
printed.

## 1. The production baseline on grit-only: `tree_extraction/output_grit/full_run_v24`

| Item | Record |
|---|---|
| **Code** | Commit **4dfa8f90**: remote HEAD from 2026-11-17 13:29. The previous pull (d31324a6, 12:04) differs from it in one GT file only (no `src` change), so the code is the same whichever of the two the run started under. |
| **Layers** | `V24_LAYERS` unset, so the four layers `units, account, relevance, rowlabel` are on and the output goes to `full_run_v24/<paper>` (`OUT = V24`). `BASE` also turns on `decisions, structure, kind, sections, parts, subjects, listed, dups, yesno`. The legend layer doesn't exist at this commit; it was added off-by-default later (510c02cb, then 148bce8d). |
| **Environment** | `TREE_PAPERS=data/grit_testing`, `TREE_OUTPUT=tree_extraction/output_grit` |
| **Output** | 147 paper folders, 538 files, all written 2026-11-17 between 13:38 and 13:47. `summary.csv` was written at 13:44. Nothing in the folder has changed since. |
| **Decision folders** | account, decode, dup_rows, kind, legend_names, listed_tags, meaning, name_parts, one_species, organism, relevance, row_label, sections, species, structure, tags, units, yes_no. Written 7–17 Nov; none later than 17 Nov 11:22. |
| **Decode records** | `full_run_v24/decode/<paper>.json`: 148 files, written 2026-11-09 17:34. Assembly reads them (`full_run_v24.py:372` at 4dfa8f90). There is one key per column handed to the decoder (`table:column`). These keys are the column set the candidate gets (protocol section 2). |
| **Not the baseline** | `full_run_v24_units`, `full_run_v24_relevance` and `full_run_v24_account+rowlabel`, which apply single layers or a subset, and `full_run_v18` (historical) |

## 2. The production comparison on tuning: `tree_extraction/output/full_run_v24`

**Its files come from two code states:**
- **13:37 on 17 Nov:** `summary.csv`, written under the same code as grit's run.
- **16:21 on 17 Nov:** 82 paper CSVs reassembled under 148bce8d ("legend layer off by default").
  - That reassembly used relevance and units answers rewritten at 15:43 under 510c02cb (Q-STAT follow-up, units pass
    5): 91 decision files changed after 15:00.
  - The other paper files date from 11:22 to 13:xx.
- **The decoding answers are the same in both runs:** decode, meaning, tags and kind all date from 9 Nov.
- **The tuning tables differ from grit's code state only in the relevance and units layers, for those 82 papers.**

**It can't be restored to one code state.** The inputs of the 13:37 assembly were overwritten at 15:43.
- So tuning is frozen as it is, and this is recorded as a limitation for stages 4–5.
- It doesn't bias the comparisons there: on tuning, as on grit, both systems decode the same frozen tables.

## 3. Models (`ollama list` on the remote, 2026-12-02)

| Tag | ID | Modified | Role |
|---|---|---|---|
| nimble:9b-q4-gpu | 733425b4ab27 | 5 weeks ago | production's model |
| tev1:4b | 7954dce22bc6 | 5 weeks ago | the head reader's model |
| gemma4:e4b-it-qat | ee6656371218 | 5 weeks ago | the reader |
| nimble:9b-q4_K_M | d99f22c363ce | 5 weeks ago | the source of the nimble GPU tag |
| gemma4:e2b | b37049369adf | 5 weeks ago | – |
| granite4.2:8b | f586c02fdecd | 2 days ago | not used by v24 or the reader |

Every model the baseline and the reader use was last modified before 17 Nov, so they are the ones the runs used.

## 4. The freeze

**Location:** on the remote, outside the repo: `~/frozen_baselines/decoding_protocol_2026-12-02/`.
- It is read-only, written by `protocol_stage2_freeze.sh`.
- The log is `~/frozen_baselines/decoding_protocol_2026-12-02.log`.
- The remote repo's HEAD at the freeze was dbdd629f.

| File | Contents | Size or count | SHA-256 |
|---|---|---|---|
| `MANIFEST_grit.sha256` | every file in `tree_extraction/output_grit` and `data/grit_testing` (sealed: it holds grit-only names) | 35,648 files | `bbcd2ac04900f5b8fa4173ac71e43d43724044400bc6c2e3f2af887937b0c076` |
| `MANIFEST_tuning.sha256` | every file in `tree_extraction/output` and `data/un_processed_papers` | 43,593 files | `82edf65c64186e7f48a7a93ad3de319c7ef04fdcb5b64c6c50383dccf4b94877` |
| `grit_baseline.tar.gz` | the same files as `MANIFEST_grit` | 454 MB | `62057cf9a783562aeacd7da70f1f183d2492dd5088d352756e98bb026369a390` |
| `tuning_baseline.tar.gz` | the same files as `MANIFEST_tuning` | 442 MB | `5550c664ef715d6ae0547c14bf5e2af0b198e1566fdc42bbcd64579ea1193370` |

**Nothing changed while the archives were written.** Both trees were re-hashed afterwards and matched their
manifests.

**What the archives include:**
- the one-shot's stored grit-only bundles and reader answers (`output_grit/decoding_bench`), which stay sealed until
  the final report;
- the tuning decode bench (`output/decoding_bench`).

**Checking later that the live folders still match** (prints nothing if unchanged, and no names either way):

```sh
cd ~/table_extraction_llm
find tree_extraction/output_grit data/grit_testing -type f -print0 | sort -z | xargs -0 sha256sum \
  | cmp -s - ~/frozen_baselines/decoding_protocol_2026-12-02/MANIFEST_grit.sha256 || echo changed
```

**Stage 7** runs on these files. If the live grit-only folders no longer match, it runs on the archive unpacked to a
scratch folder.

## 5. Open items the protocol fixed here

The protocol's section 9 item for stage 2 ("v24's exact commit, configuration and model tags") is closed:
- **commit:** 4dfa8f90;
- **layers:** as in section 1;
- **models:** as in section 3.

## Next: stage 3

**Stage 3 builds the inventory, the extraction mapping and the human gold.**

**Which papers it covers:**
- every grit-only paper with a column in v24's decode records;
- plus the 21 papers with GT-coded columns.

The discussion said "21 papers", but under the scope rule (protocol section 2) the candidate decodes v24's whole
decoder column set. A paper outside the 21 with decoder columns must be annotated too, or its wrong values go
unmeasured. The first step of stage 3 counts these papers and columns. That count is the size of the job, not a
result.
- The annotation sheet is built by a script on the remote from the frozen tables and the extracted text. It shows no
  decoding output and no GT terms.
- The user annotates. The assistant doesn't read the sheet or the labels.
