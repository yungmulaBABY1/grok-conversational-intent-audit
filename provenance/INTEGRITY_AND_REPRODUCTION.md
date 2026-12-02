# Integrity checks and reproduction results

All times are UTC unless marked PT (America/Los_Angeles, UTC−8). Checks run Dec 2, 2026 (PT).

## Master archive

| Check | Result |
|---|---|
| `master_archive.zip` sha256 | `f04c077e8c9db3b0cb89e81c41f978c42384f6ae0fa6ba551bf03a9c4fda7560`; ZIP CRC OK |
| `SHA256SUMS` (56 entries) | 56/56 OK |
| `MANIFEST.csv` | 54 payload rows; all present; size and sha256 match. Files on disk not in the manifest: `START_HERE.txt`, `MANIFEST.csv`, `SHA256SUMS` only |
| 11 nested ZIPs | all pass CRC; member counts match `nested_zip_file_count` (counts are **files only**: `Classifier_A_outputs.zip` has 34 entries = 32 files + 2 directory entries `ledger/`, `controller/`) |

## Nested package checksum files (as shipped; originals not altered)

| Package checksum file | Result | Note |
|---|---|---|
| Classification packet `SHA256SUMS` | 8/8 OK | |
| Phase 3 `SHA256SUMS` | 44/44 OK | excludes itself by design |
| Technical submission `SHA256SUMS` | 5/5 OK | |
| Collection package `SHA256SUMS` | 600/600 OK | |
| Collection package `step1/SHA256SUMS` | 38 OK, 4 not OK | Known original defect: this file is the Pass-0 snapshot (identical to the pass0 package’s copy). `step1/amendments_log.txt` was later appended with the v3 amendment (the pass0 copy still matches), and three logs were relocated to `capture_logs/`. |
| Pass-0 deliverables `step1/SHA256SUMS` | 42/42 OK | paths are relative to the package root |
| 305-record verification `SHA256SUMS` | 690 OK, 1 not OK | Known original defect: the file lists a digest for itself, which cannot match. |
| Final 16-record verification `SHA256SUMS` | 78/78 OK | |

Also noted (original, not corrected): `amendments_log.txt` labels `2026-12-02T06:13:03Z` as “6:13 AM America/Los_Angeles”; the correct local time is Dec 1, 2026, 10:13 PM PT.

## Reproduction of the original deterministic scripts (private archive, offline)

Run with `scripts/replay_private_originals.sh` on copies extracted to a scratch directory (Python 3.13.5; scikit-learn 1.9.1 for `compare.py`).

| Script | Result |
|---|---|
| Phase 3 `reproducible_analysis.py` | 29,370 validation checks passed; **23/23** regenerated outputs byte-identical to the archived package (matches its `reproduction_receipt.json`) |
| Interim `compare.py` | **7/7** tables byte-identical (`agreement_metrics`, `branch_comparison`, `confusion_matrices`, `exchange_history_group_cross_tab`, `reply_comparison`, `review_queue`, `tree_type_cross_tab`) |
| Classifier A `controller/verify.py` | 0 non-verbatim quotes; 0 rule inconsistencies; 879 Grok + 879 prompt rows (path constants adjusted in the scratch copy only) |
| 305-record verification `compare.py`, `compare_browser.py`, `build_final.py` | all outputs byte-identical. Note: `compare.py` **appends** to `embed_results.jsonl`; replay starts from an empty file |
| 16-record verification `compare.py`, `compare_browser.py`, `build_final.py` | all outputs byte-identical; `original_ledger.csv` unchanged (`a30f9bfe…06fa`) |
| `fetch_embed.py` (both packages), collection capture scripts | **not re-run**: they contact X; re-running would be new retrieval |

## Public repository

| Check | Result |
|---|---|
| `scripts/recompute_public_metrics.py` | see `public_metric_checks.csv` (all checks must pass) |
| `scripts/make_figures.py` | regenerates figures 1–7 and `figures/data/*.csv` from public tables |
| `SHA256SUMS` | covers every file in the repository except itself |
| `PUBLIC_TO_ORIGINAL_MANIFEST.csv` | each copied file’s public sha256 equals its original sha256; each derived file names its source and rule |

## What can and cannot be reproduced

* **Computational (fully reproducible):** all counts, percentages, κ statistics, structural and sensitivity tables, figures, and the derivation of every public file from its original.
* **Recorded model judgments (replayed, not re-created):** classifier A and B labels; adjudicator initial decisions, supplement and overrides; claim assessments.
* **Human decisions:** scope of the discovery case, approval of plans and gates, choice of verification method, sampling seed, release decisions.
* **External retrieval:** all X collection and verification captures reflect X at capture time (Dec 2, 2026 UTC); rehydration today may differ.
