PHASE 3 ADJUDICATION PACKAGE

Start with adjudication_report.txt. All requested outputs are at the package root.

adjudication_ledger.csv: 364 unique reviewed targets, exact quotations and full captured context, A/B originals beside primary decisions, per-axis dispositions and unresolved reasons.
claim_verification_ledger.csv: case-by-factual-family checks, source links, scope and remaining work. It is not an assertion that every sentence has been independently verified.
shared_error_sample.csv: the exact seeded 40-record stratified sample and its assessed discrepancies.
revised_outcome_counts.csv: reviewed subsets, untouched originals, and clearly labeled partial-adjudication hybrids. No single all-corpus adjudicated count is claimed.
structural_comparison.csv: discovery/comparable separation and triggered/scorable denominators; bounds are conditional descriptions, not causal or population estimates.
codebook_issues.txt and sensitivity_analysis.txt: original methodology preserved; alternatives explicitly separate.
featured_evidence_candidates.csv and mandatory_verification_queue.csv: one strict-prefix text-verified candidate and fifteen candidates requiring verification before featuring.
reproducible_analysis.py: Python 3.10+ standard library. Run from any folder with python /path/to/reproducible_analysis.py --out /new/output/folder.
SHA256SUMS: integrity manifest, excluding itself. The ZIP's own digest is provided separately when generated; a file cannot include its own self-referential digest.

Additional receipts: agreement_metrics_reproduced.csv, confusion_matrices_reproduced.csv, participant_changed_comparison.csv, branch_adjudication.csv, observed_prefix_adjudication.csv, sensitivity_counts.csv, source_registry.csv, analysis_summary.json, validation_checks.csv, input_archive_hashes.json, and reviewer_metadata.json.

decision_inputs contains frozen initial assessments, their hash, the separately unblinded supplement, transparent overrides, target/sample selections, source notes, and frozen narrative inputs. These are analyst judgments, not algorithmically generated ground truth.
preserved_inputs contains the four original ZIPs unchanged, including original evidence/classifications and the preliminary review.
sources contains the public-domain primary Gateway PDF, its SHA-256 receipt and OCR navigation text. Relevant PDF pages were visually inspected; OCR is not a substitute for exact page reading. Other source URLs and inspected locators are in source_registry.csv.

Reproduction checks internal consistency and recomputes deterministic derivatives from fixed decisions. It does not recreate subjective adjudication, make model calls, authenticate all social-media evidence, perform new experiments or contact anyone. Run outputs into a new directory; the script does not write into preserved_inputs or decision_inputs.

Primary counts cover 319 priority records + 40 random agreements + 5 additional previously reviewed records. The other 515 of 879 targets were not newly adjudicated. A/B agreement is reliability evidence, not validation. INDETERMINATE includes ordinary not_applicable exchanges and unresolved work; it must not be called a failure rate.
