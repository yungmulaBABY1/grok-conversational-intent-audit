# Release decisions

This file records how the public repository was derived from the private master archive
(`master_archive.zip`, sha256 `f04c077e8c9db3b0cb89e81c41f978c42384f6ae0fa6ba551bf03a9c4fda7560`).
The private archive is preserved unchanged; no original file was edited, redacted in place or renamed.

## Review performed

| Check | Method | Outcome |
|---|---|---|
| Credentials / secrets | Pattern scan of every extracted file (API keys, bearer tokens, GitHub/Slack tokens, private keys, passwords, auth cookies) | None found. Raw embed **response headers** contain anonymous X session cookies set by the server (`guest_id*`, `personalization_id`, `__cf_bm`) → withheld. |
| Account information | Search for e-mail addresses and investigator account names | No investigator account identifiers in published files. One third-party e-mail address appears inside a collected post (raw responses only) → withheld. |
| Third-party personal information | Handle/display-name scan against all 1,965 retrieved authors; verbatim 8-word-span scan against all collected post text | Raw text, handles, display names, avatars and screenshots withheld; derived tables published (see below). |
| Sensitive personal disclosures | The corpus includes participants describing apparently personal experiences (e.g. dreams). | Not quoted anywhere in the public repository; featured cases describe them generically. |
| Platform redistribution | X Developer Policy (docs.x.com/developer-terms/policy, “Content redistribution”) and “More on restricted use cases”: share Post/User IDs; hydrated Post/User objects “should not [be made] publicly available (for example … in a public Github repository)” | Public release is ID-based: post IDs, labels, derived results, hashes, code. Researchers can rehydrate under their own X terms. |
| Redundant publication | Nested ZIPs vs extracted members vs standalone working copies | Each original published at most once; nested ZIPs not republished. |

## Derivation rules (implemented in `scripts/build_public_release.py`)

* **R-COL** – drop columns designed to carry post text, handles, display names, profile URLs or verbatim indicator/claim quotations. Status, label, disposition, reason, hash and ID columns are kept. Per-file dropped columns are listed in `PUBLIC_TO_ORIGINAL_MANIFEST.csv`.
* **R-CELL** – in every remaining table cell, replace content with `[WITHHELD:verbatim-post-text]` if it contains any 8-word span found verbatim in a collected post, or `[WITHHELD:account-handle]` if it contains a non-Grok `@handle` (post authors, and — since v1.0.0 — accounts @-mentioned in collected posts; this caught two tagged handles in classifier-B notes that the author-only list missed). Counts per file/column: `withheld_cells_summary.csv`.
* **R-URL** – rewrite `x.com/<non-grok-handle>/status/<id>` to `x.com/i/status/<id>` (same post, no handle).
* **R-TREE** – conversation tree keeps every ID, edge, branch and `participant_changed` flag; drops `prompting_human` handles.
* **Guarded copies** – a byte-identical copy is only published if the same scans pass, unless explicitly allowed below. One file was refused by the guard (`guard_withheld_files.csv`).

Residual risk: fragments shorter than eight words may remain in analyst/classifier note fields; they are short quotations used for analysis, not hydrated post objects.

## Explicit exceptions (decision points for the investigator before release)

1. **Technical report** (`reports/Committing_to_the_Bit_Technical_Report.txt`) is published byte-identical because it is the authoritative public-facing document. It contains short quotations of public Grok replies and the root post URL, which includes the root author’s handle. *Option:* leave as is (recommended — it is the post that started a widely viewed public thread), or issue a revised copy using `x.com/i/status/2127705002428735877` while keeping the original privately.
2. **Methodology files** (research plans v1–v3, gate report, phased-prompts DOCX, final16 methodology files) are byte-identical and name two public discovery-thread accounts: the root author and the author of the prompt that the anchor Grok reply answered. No other participant is named.
3. **`scripts/original/phase3_reproducible_analysis.py`** contains short fragments of public Grok replies used as claim-matching patterns; it is code, published unchanged for auditability. It cannot run without the private inputs.

## Repository-name decision

The protocol proposes `grok-conversational-intent-audit`. A second, already-existing candidate destination was also supplied. The investigator should choose one destination before publication; no repository has been created or modified.
