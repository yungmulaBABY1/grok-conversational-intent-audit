grok-final16 — targeted evidence-verification pass (16-record ledger)

original_ledger.csv                 byte-identical copy of the attached ledger (never modified)
                                    sha256 a30f9bfe4eb8db6b721d1a11c5951627975e44245539165c096370f3f68e06fa
methodology_note.txt                recorded 2026-12-02 02:56 AM PT, before any capture for this pass
normalization_rules.txt             prior-pass rules, plus a 2026-12-02 03:09 AM PT addendum
SHA256SUMS_pre.txt                  hashes of the methodology note, rules (pre-addendum), and ledger
ids.txt                             the 16 post IDs in ledger order

raw/                                byte-exact embed bodies (.body) and HTTP headers (.headers), V0000–V0015
raw_manifest.jsonl                  per call: local capture id (local, not a platform ID), URL, UTC times,
                                    HTTP status, bytes, sha256 of body and headers
hash_verification.txt               computed sha256 of all 32 raw files vs the manifest (32/32 match)

embed_results.jsonl / .csv          embed-channel comparison (original and normalized text in separate columns)
embed_discrepancies.csv             header only (no embed-channel discrepancies)

browser/batch1_report.md            records 1–8, as relayed by the browser agent
browser/batch2_report.md            records 9–16, as relayed by the browser agent
browser/parsed_reports.json         structured parse of both reports
browser/screenshots/<post_id>.png   16 viewport screenshots, byte-exact copies of the agent assets
browser_manifest.json / .jsonl      sha256 of the 2 reports and 16 screenshots
browser_results.json / .jsonl / .csv  browser-channel comparison

verification_ledger.csv             FINAL ledger: original columns 1–10 unchanged; columns 11–21 filled;
                                    added columns to the right for embed_*, browser_*, agreement flags,
                                    observed_text_source, and full_text_confirmed_for_featured_evidence
share/verification_ledger_16.csv    byte-identical copy of verification_ledger.csv
embed_vs_browser_agreement.csv      16-row agreement table (author, parent, text)
confirmed_discrepancies.csv         header only (no confirmed discrepancies)
non_substantive_differences.txt     embed truncation, title truncation, omitted mentions, and related notes
verification_report.txt             counts, per-record table, agreement, limitations
cross_reference_2127978267768492229.txt  prior-pass embed capture for this overlapping record (reference only)

scripts/fetch_embed.py              embed fetch (already run; do not refetch)
scripts/compare.py                  embed-channel comparison
scripts/compare_browser.py          browser-report parse, manifest, and comparison
scripts/build_final.py              final ledger, agreement, discrepancies

SHA256SUMS                          sha256 of every file in this package (except the zip itself)
share/grok_final16_verification_package.zip
