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

## v1.1.0 supplementary release checks (staged; run 2 Dec 2026, PT)

| Check | Result |
|---|---|
| v1.0.0 files | Every file present at v1.0.0's successor commit 5572ea3 is byte-identical in v1.1.0, except `README.md`, `CITATION.cff`, `SHA256SUMS` and four appended provenance files (`RELEASE_DECISIONS.md`, `WITHHELD_MATERIALS.csv`, `PUBLIC_TO_ORIGINAL_MANIFEST.csv`, this file; existing rows and text unchanged, additions appended). The technical report is still `7cfe082e…9a87a` |
| `scripts/recompute_public_metrics.py` | 54/54 passed (original numbers unchanged) |
| `scripts/make_figures.py` | Re-run; all figure files still match `SHA256SUMS` |
| `scripts/replay_private_originals.sh` | Re-run against the private master archive: master 56/56 OK; Phase 3 29,370 validation checks, 23/23 outputs byte-identical; interim `compare.py` 7/7 tables identical; classifier A `verify.py` 0 non-verbatim quotes, 0 rule inconsistencies; both verification packages' offline stages byte-identical |
| Private comparable-corpus package | `sha256sum -c SHA256SUMS` 192/192 OK; ZIP sha256 `8b38237a…f09e` unchanged |
| `scripts/build_extension_comparable_2026_12.py` | Rebuilt the three derived extension tables from the private package; byte-identical to the published copies |
| `extensions/comparable_corpus_2026-12/check_extension.py` | 55/55 passed |

## v1.2.0 editorial release checks (staged; run 2 Dec 2026, PT)

| Check | Result |
|---|---|
| v1.1.0 files | Every file at v1.1.0 (26fff01) is byte-identical in v1.2.0 except `README.md`, `CITATION.cff`, `SHA256SUMS`, `reports/Addendum_A_Deployment_Precedent.txt` (revision note and appended §7–8) and three append-only provenance files (`RELEASE_DECISIONS.md`, `PRECEDENT_SOURCES.md`, this file) |
| Technical report | sha256 `7cfe082e5b6669772b1f67870cca9a060b4bea5db44afaa4f6715b4fc9f9a87a` (unchanged) |
| `scripts/recompute_public_metrics.py` | 54/54 passed (original numbers unchanged; `public_metric_checks.csv` byte-identical) |
| `scripts/tabulate_indeterminate_v1_2.py --check` | `adjudication/indeterminate_breakdown_v1.2.csv` matches |
| `extensions/comparable_corpus_2026-12/check_extension.py` | 55/55 passed |
| `scripts/make_figures.py` | Not re-run: no plotted input changed; figure files match `SHA256SUMS` |
| Private replay | **Not re-run** for v1.2.0: no derived file changed |
