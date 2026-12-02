grok-verify — independent spot-check verification (embed channel)
original_ledger.csv                 byte-identical copy of the supplied ledger (never modified)
methodology_amendment.txt (+.sha256) recorded before any verification call
capability_test_report.txt          Step B findings
normalization_rules.txt             text comparison/normalization rules
verification_ledger_interim.csv     (superseded interim, embed only)
                                    marked browser-pending where applicable) + embed_* and browser_* columns
embed_results.jsonl                 per-record comparison output
browser_worklist.csv                27 rows for browser verification
random10_selection.json             seeded random selection record
embed_discrepancies.csv             (absent: no substantive discrepancies)
embed_verification_report.txt       counts, discrepancies, limitations
raw/                                byte-exact response bodies (.body) and HTTP headers (.headers), V0000–V0315
raw_manifest.jsonl                  per call: local capture id (local identifier, not a platform ID), URL, request/response UTC
                                    times, HTTP status, bytes, sha256 of body and headers
scripts/fetch_embed.py, scripts/compare.py
bulk_ids.txt, bulk_run.log, bulk_start_utc.txt, bulk_end_utc.txt
SHA256SUMS                          sha256 of every file in this package

--- FINAL PACKAGE ADDITIONS ---
verification_ledger.csv             FINAL: original 16 columns (expected columns/sample unchanged) + verification_method,
                                    verification_capture_time, final_text_basis + embed_* + browser_* columns
embed_vs_browser_agreement.csv      27-row agreement table (author/parent/text)
confirmed_discrepancies.csv         header only (no confirmed discrepancies)
verification_report.txt             final counts, agreement, limitations
browser/                            batch1-3 reports (as relayed), parsed_reports.json, screenshots/<post_id>.png (27)
browser_manifest.json/.jsonl        sha256 of reports and screenshots
scripts/compare_browser.py, scripts/build_final.py
