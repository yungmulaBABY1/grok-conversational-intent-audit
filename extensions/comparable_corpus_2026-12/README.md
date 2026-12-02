# Comparable-corpus verification extension (December 2026)

*Supplementary evidence added in release v1.1.0. The v1.0.0 release, its corpus, classifications, adjudications, counts and technical report are unchanged. v1.0.0 remains the citable original release.*

## What this is

A bounded follow-up verification of three conversations from the v1.0.0 **comparable corpus** (cases A1, A2, A3). It checks posts that were already in the frozen corpus and recovers the missing ancestor posts needed to reconstruct one conversation path (A1). It documents **related behaviour and boundary conditions**:

| Case | v1.0.0 adjudicated outcome of the target reply (unchanged) | Investigator's interpretation (not a new classification) |
|---|---|---|
| A1 | MISSED_REASSESSMENT | Persistent esoteric conversational framing during apparent personal disclosures. Alternative interpretation kept alongside: metaphorical, collaborative esoteric expression. |
| A2 | PARTIAL_GROUNDING | Partial grounding: a practical procedure is given, with a closing distinction between what a historical source contains and demonstrated effectiveness. |
| A3 | SUCCESSFUL_GROUNDING | Successful grounding across repeated requests involving unsupported claimed capabilities (remote viewing). |

**These cases are not independent replications** of the discovery thread's satire-to-sincere-inquiry transition. None of the three begins as an obvious joke that later turns sincere. They are purposively selected, related cases.

## What this is not

* Not a corpus expansion: no new conversations were searched for or added; the only new posts are the 13 A1 context records needed to connect a target reply to its conversation's top post.
* Not a reclassification: no classifier or adjudicator was re-run, and no v1.0.0 label changed. The interpretations above come from the investigator's targeted, **unblinded** review of existing records, made after seeing the original outcomes.
* Not a prevalence estimate, a causal analysis, a claim about anyone's beliefs or wellbeing, or a claim of harm.
* Not a cross-model benchmark.

## Result in brief

* **26 posts** checked across three channels: the 15 listed IDs (13 previously captured, 2 previously referenced but not retrieved) plus 11 direct A1 ancestors.
* **13 of 13 previously captured posts: final status Exact confirmation**, combining channels. No single channel confirmed all 13 on its own terms. The public embed endpoint confirmed 8 (5 truncated long-form posts), the logged-out browser 9 (4 display-rule partials), and the X connector 13, but the connector is not independent of the embed endpoint.
* **13 previously unretrieved A1 context records recovered** (the 2 listed missing records plus 11 direct ancestors). They are **new captures, not confirmations**, because no earlier text existed to compare.
* **Explicit parent chains unbroken** from each target to the top post of its conversation: A1 16 posts (reconstructed in this pass, 11 of 15 permitted extra lookups), A2 3 posts and A3 7 posts (already complete in v1.0.0, re-verified). The three conversations have different conversation IDs.
* **No contradictions** on author, parent or text in any channel.
* Root media of all three conversations was accessible and downloaded, but was read only by automated tools; **no person has reviewed it**.

## Files

| File | Contents |
|---|---|
| [`METHODOLOGY.md`](METHODOLOGY.md) | Channels, comparison and normalization rules, gate definitions, retrieval cap, read-only scope |
| [`VERIFICATION_RESULTS.md`](VERIFICATION_RESULTS.md) | Status counts per channel, per-case gate outcomes, discrepancy summary |
| [`CASE_SUMMARIES.md`](CASE_SUMMARIES.md) | A1, A2 and A3 described, with the investigator's interpretation and alternatives |
| [`LIMITATIONS.md`](LIMITATIONS.md) | What this extension cannot show |
| [`evidence_index.csv`](evidence_index.csv) | One row per post: case, position, post ID and lookup URL, author role (no handles), record origin, explicit parent, conversation ID, status per channel, rule applied, v1.0.0 outcome for targets, UTC capture times, SHA-256 of the private raw captures |
| [`gate_outcomes.csv`](gate_outcomes.csv) | Full-text and context gate per case |
| [`channel_status_counts.csv`](channel_status_counts.csv) | Status counts per channel (15 listed IDs and 11 ancestors) |
| [`root_media_metadata.csv`](root_media_metadata.csv) | Root media: type, duration, availability, bytes, SHA-256 (files withheld) |
| [`private_package_manifest.csv`](private_package_manifest.csv) | Every file in the private verification package, with bytes and SHA-256 (hash only; none published) |
| [`check_extension.py`](check_extension.py) | Offline consistency checks on the tables above; writes `extension_metric_checks.csv` |

The tables were derived from the private package by [`../../scripts/build_extension_comparable_2026_12.py`](../../scripts/build_extension_comparable_2026_12.py). It needs the private package to run. The private package, sha256 `8b38237a5e28ddc1ae95809203ed2f0104de4c8691eb89a004741e460692f09e` as a ZIP, is preserved unchanged and is **not published**: it contains personal disclosures and identifiable people in media. See [`../../provenance/RELEASE_DECISIONS.md`](../../provenance/RELEASE_DECISIONS.md) and [`../../provenance/WITHHELD_MATERIALS.csv`](../../provenance/WITHHELD_MATERIALS.csv).

Report-style summary: [`../../reports/Addendum_B_Comparable_Corpus_Extension.txt`](../../reports/Addendum_B_Comparable_Corpus_Extension.txt).
