# Verification results

Per-post detail is in [`evidence_index.csv`](evidence_index.csv), and the counts below are in [`channel_status_counts.csv`](channel_status_counts.csv). `check_extension.py` recomputes them from the index.

## Status counts: 15 listed IDs

| Status | Embed | X connector | Logged-out browser | Final (combined) |
|---|---|---|---|---|
| Exact confirmation | 8 | 13 | 9 | **13** |
| Normalized confirmation | 0 | 0 | 0 | 0 |
| Partial confirmation | 5 | 0 | 4 | 0 |
| Contradiction | 0 | 0 | 0 | 0 |
| Inaccessible | 0 | 0 | 0 | 0 |
| New capture (not a confirmation) | 2 | 2 | 2 | 2 |
| Unverified | 0 | 0 | 0 | 0 |

* **5 embed partials:** these are long-form posts that the endpoint truncated: the A1 target, the A2 target, the A3 top post and two A3 Grok replies. For each, the logged-out browser body equals the expected text exactly (B1), and the connector's full text also equals it exactly.
* **4 browser partials:** these come from display rules, not wording disagreements. The A2 top post's visible body omits the trailing media `t.co` token (N8). Three posts omit a leading @mention, and their page titles are truncated, so the mention is not browser-verified (N5). For all four, the embed and connector text match the expected text exactly.

## 11 additional A1 ancestors

All 11 are **new captures, not confirmations**, and so are the 2 listed missing records, making 13 recovered in all. After the same N5/N8 display rules, the browser text agreed with the connector's full text on all 13. That agreement is recorded as an observation, not as a confirmation.

## Paths (explicit parent links; embed and connector agree on every link)

| Case | Posts | Top post (no parent returned) | Path | Conversation ID (connector) |
|---|---|---|---|---|
| A1 | 16 | `2123753301305131155` | Reconstructed in this pass using 11 of the 15 permitted extra lookups. The previously missing parent `2123762185470185701` is **not** adjacent to the top post; 11 posts lie between them. | `2123753301305131155` on all 16 |
| A2 | 3 | `2121706653355503805` | Already complete in v1.0.0; re-verified | `2121706653355503805` on all 3 |
| A3 | 7 | `2123507336253743234` | Already complete in v1.0.0; re-verified | `2123507336253743234` on all 7 |

In v1.0.0, the adjudication ledger's `root_id` for A1 is `2123762185470185701`, the earliest ancestor it had represented, and it marks the A1 chain incomplete. That ledger is **unchanged**. This extension records the recovered top post separately.

## Gates

| Case | Full-text gate | Context gate |
|---|---|---|
| A1 | **Met, with caveat:** the 3 previously captured posts are exact confirmations, and the other 13 have complete captured text stored as new captures | Parent links unbroken to the top post. Conversation membership comes from the connector only. Root media recorded; playability not confirmed; automated reading only |
| A2 | **Met:** all 3 are exact confirmations | As A1; the on-screen slide text was read by automated tools only |
| A3 | **Met:** all 7 are exact confirmations | As A1; the speech transcript is automated only. The sealed target is unavailable by design |

On the embed channel alone, no case met the full-text gate, solely because of long-form truncation.

## Discrepancies

* **Contradictions:** none on author, parent or text, in any channel.
* **Non-substantive observations:**
  * Logged-out bodies omit leading mentions.
  * Trailing media `t.co` tokens are not rendered.
  * X truncates long titles. Truncated titles are never used as evidence.
  * Small display-range offsets appear between the embed and the connector.
  * No post shows an edit.
  * One Grok reply in A3 carries a Grok app-install card in its embed record.
  * One post returned a transient 404 before loading on retry.
  * In A1, the account's current display handle differs from the handle Grok @-mentions. Both map to the same numeric user ID, recorded privately; no conclusion is drawn.
* **Inaccessible:** none of the 26 IDs.
* **Unverified residuals:**
  * logged-out video playability;
  * human review of root media;
  * parent links on the browser channel;
  * conversation IDs on the embed and browser channels.
