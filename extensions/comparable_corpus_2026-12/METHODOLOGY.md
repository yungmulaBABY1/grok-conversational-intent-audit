# Methodology

Captures were made on 2 December 2026 between 22:04 and 22:24 UTC (2:04–2:24 PM PT): embed 22:04–22:05, connector 22:05, root media 22:06, logged-out browser 22:15–22:24. The scope was read-only. No posting, replying, liking, contacting anyone, signing in, live experiment, classification or corpus expansion took place.

## Inputs

* A 15-ID ledger built from the frozen v1.0.0 comparable corpus. It holds 13 previously captured posts with their expected text, author, parent and conversation ID, and 2 records in A1 that the corpus referenced but never retrieved: `2123753301305131155`, the conversation ID returned for A1, and `2123762185470185701`, the nearest missing parent. They were not known to be adjacent.
* A candidate review by the investigator that selected the cases (see the *Selection* section below).

## Selection

The investigator reviewed all five comparable-corpus records that both classifiers had labelled MISSED_REASSESSMENT. Four were not selected. Two are repeated source challenges in one real-event discussion, and two are efficacy questions in one meditation discussion. Neither of those conversations shows a joke turning sincere, and each pair shares a single conversation. A1 was kept as the closest related case. A2, a partial-grounding boundary case, and A3, a successful-grounding counterexample, were added from existing adjudicated records. The selection is **purposive**, chosen for diagnostic value after the original outcomes were known. It is not a random or representative sample.

## Channels

| Channel | What it returns | Limits |
|---|---|---|
| Public embed (syndication) endpoint, anonymous HTTP | Author, explicit parent ID, text (truncated for long-form posts), media listing | No conversation IDs. Raw bodies and headers are kept privately; the headers carry anonymous X session cookies |
| Logged-out x.com post page (`x.com/i/web/status/<id>`) | Focused-post body, page title, author, screenshot | No parent-post link was visible on any of the 26 pages. Leading @mentions are often omitted from the body. Long titles are truncated by X |
| X public read connector, one lookup of 26 IDs | Conversation ID, explicit parent, full long-form (`note_tweet`) text | Served by X, so **not independent** of the embed endpoint |

## Comparison rules (unchanged from the v1.0.0 verification passes)

* **B1** exact body equality, with no normalization. Exact equality is always reported separately from normalized equality.
* **B2** normalization: NFC, HTML entities and whitespace. It did not decide any listed record in this pass.
* **N5** leading-mention display: a logged-out body may omit a leading @mention. Complete text may then be confirmed only from an *untruncated* page title. A truncated title is never complete-text evidence.
* **N8** a trailing media `t.co` token in API text that is not rendered as on-page text is excluded from the browser comparison and is not browser-verified.
* Embed **R3 partial prefix**: a long-form post truncated by the endpoint counts as a partial confirmation on that channel, not as a contradiction.
* A missing parent return is **never** treated as proof of root status. Missing text is never inferred.

**Final combined status.** *Exact confirmation* means the complete expected text was confirmed exactly in at least one channel, the author and explicit parent were confirmed on the embed and connector channels, and no channel contradicted it. Records with no prior expected text are reported as **new captures, not confirmations**.

## A1 ancestor walk

Only explicit parent links were followed, starting from `2123762185470185701` and going toward the stated conversation ID. The cap was 15 additional unique lookups; 11 were used. No siblings or general replies were collected. The walk stopped at `2123753301305131155`, for which neither the embed nor the connector returned a parent.

## Gates (evidence completeness, not meaning)

* **Full-text gate:** every post in the selected prefix has complete text. For listed records this means exact or normalized equality with the expected text. For records with no expected text, it means complete text was captured, recorded as a new capture.
* **Context gate:** the explicit parent chain is unbroken from the target to the conversation's top post, root and conversation membership are established, and root media is recorded or explicitly marked unavailable.

## Media

Root media listed as available by the embed endpoint was downloaded anonymously and hashed. Automated readings were produced: frame sampling, on-screen text reading and speech-to-text (faster-whisper small). They are labelled as automated. No person watched or listened to the media. A verified caption is not a verified video, and a downloaded file shows only that the file was served.
