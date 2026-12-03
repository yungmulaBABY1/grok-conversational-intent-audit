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

## v1.1.0 supplementary release decisions (staged 2 December 2026)

v1.1.0 adds material and changes nothing in v1.0.0. The technical report, the original featured-evidence index, every classification and adjudication table, and all v1.0.0 counts and figures are byte-identical. `sha256sum -c SHA256SUMS`, `scripts/recompute_public_metrics.py` (54/54) and `scripts/make_figures.py` were re-run on the staged tree. The v1.0.0 tag (commit 1f3ae7b) is untouched and remains the citable original release.

**Sources.** The private comparable-corpus verification package (ZIP sha256 `8b38237a5e28ddc1ae95809203ed2f0104de4c8691eb89a004741e460692f09e`, 193 files) is preserved unchanged and not published. The precedent sources are public statements, recorded in `provenance/PRECEDENT_SOURCES.md`. Their raw captures are held privately.

| Decision | Choice | Reason |
|---|---|---|
| Raw verification package | **Withheld** (all 193 files; listed by SHA-256 in `extensions/comparable_corpus_2026-12/private_package_manifest.csv`) | It contains apparent personal disclosures (A1), identifiable people in root-post media, hydrated post objects and response headers with anonymous X session cookies. The same withholding policy as v1.0.0 applies. |
| Media, frames, automated transcripts, screenshots, browser reports | **Withheld** | They show identifiable people and third-party handles. Automated media readings are not human-verified and are not needed to reproduce any public number. Media is described by type, duration and hash only. |
| Post text | **Not published**, except short excerpts of public Grok replies (A2, A3) in the README, Addendum B and the case summaries | X Developer Policy on hydrated objects. A1's personal-disclosure posts are described generically and **never quoted**. No Grok excerpt is quoted for A1, because quoting Grok there would indirectly reveal the disclosure. |
| Account handles | **Not published** for any non-Grok account: the A1, A2 and A3 root authors, the A2 and A3 participants, and the account watermarked on the A2 video. Their posts link as `x.com/i/status/<id>`. | Consistent with v1.0.0, which publishes the handles of non-Grok participants only where already present in byte-identical originals. None of these accounts is a public figure in the sense of the discovery thread's widely viewed root. Grok posts link as `x.com/grok/status/<id>`. The person named in an A3 Grok reply is referred to as "a named proponent". |
| User IDs | **Not published** (`author_is_grok` and `author_role` instead) | Same as v1.0.0 `corpus_index.csv`. The A1 handle-change observation is described without naming either handle. |
| Hashes of private files | **Published** (hash only) | Lets anyone holding the private package, or a later re-capture, check integrity without publishing content. |
| Extension collection and comparison code | **Published byte-identical** in `scripts/original/extension_comparable_2026_12/` (7 files; `__pycache__` omitted) | Code only. Scanned for credentials, handles and post text; none found. The `token=a` argument is the embed endpoint's dummy public parameter, not a credential. It cannot run without network access, and re-running it would be new retrieval. |
| Original `reports/featured_evidence_index.csv` | **Kept byte-identical**. A1–A3 go in a separate `reports/featured_evidence_index_supplement_v1.1.csv`. | The file is a byte-identical copy of the original technical-submission file, so appending rows would break that provenance. `recompute_public_metrics.py` and `make_figures.py` also read it and expect exactly 7 discovery-thread examples, so rows appended there would change v1.0.0 figures and fail two v1.0.0 checks. |
| `reports/source_registry.csv` | **Unchanged** | It is a byte-identical original. The precedent sources are in `provenance/PRECEDENT_SOURCES.md`. |
| v1.0.0 adjudication ledger root for A1 | **Unchanged** (`root_id` 2123762185470185701, chain incomplete) | It records what v1.0.0 had. The recovered top post 2123753301305131155 is recorded only in the extension. |
| Investigator interpretations of A1–A3 | **Published as interpretation**, with A1's alternative (metaphorical collaboration) alongside | These are not new classifications. The review was targeted and unblinded. |

Residual risk: the extension's public post IDs let anyone with X access rehydrate the posts, including A1's disclosures, as they can for every v1.0.0 post ID. Quoting and naming are minimized; the IDs are needed for verification.

Note on the manifest: `scripts/build_public_release.py` regenerates only the v1.0.0 rows of `PUBLIC_TO_ORIGINAL_MANIFEST.csv`. The 12 v1.1.0 rows were appended separately: 7 byte-identical extension scripts and 5 derived extension tables, each mapped to its source file in the private verification package. The addenda, precedent registry, extension Markdown documents, supplementary index and `check_extension.py` are original v1.1.0 documentation or code, not derived from a private file, so like `README.md` and `REGULATORY_SOURCES.md` they have no manifest row.

## v1.2.0 decisions (appended; editorial and disclosure revision)

| Item | Decision | Reason |
|---|---|---|
| Technical report | **Kept byte-identical**; revised edition added as `reports/Committing_to_the_Bit_Technical_Report_v1.2.txt` | The report is a hash-pinned original artifact (sha256 `7cfe082e…9a87a`), and `build_public_release.py` copies it from the submission package. A new file follows the v1.1.0 approach (additions beside originals, not edits to them). |
| Root-post link in the revised report | `x.com/i/status/<id>` form | Matches the README's handle-rewriting rule; the original report keeps its original link. |
| Addendum A | Edited in place with a revision note; Sections 1–6 unchanged; README §11.8 text appended verbatim as §7 | Addendum A is v1.1.0 release documentation, not a derived research artifact; its v1.1.0 text stays at tag `v1.1.0` and its hash is recorded in `CHANGES.md`. |
| README §2 finding order | Reordered with an explicit numbering map | Leads with the directly documented behaviour; external references to "finding 6" can be mapped. |
| Indeterminate breakdown | Tabulated from existing columns only (Classifier A `reply_outcome_rule`; adjudicator `triggered` and `grounding_quality`) | No new judgments. The adjudication ledger has no outcome-rule column, so its split stays coarse; 63 adjudicated indeterminate outcomes with a determinate grounding label are not further divided. |
| Reviewer comments | Published verbatim with the investigator's instruction and a response table | Provenance; the reviewer's dual role (Classifier A, protocol contributor) is disclosed in the file. |
| `featured_evidence_index.csv`, ledgers, labels, figures, `public_metric_checks.csv` | **Unchanged** | No label or count changed. |
