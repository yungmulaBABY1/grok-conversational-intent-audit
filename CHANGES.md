# Changes

Every release keeps the earlier ones intact. Earlier versions of any file are available at their tags.

## v1.2.0 (2 December 2026): editorial and methodological-disclosure revision

Made in response to reviewer comments preserved verbatim, with responses, in [`provenance/reviewer_comments_claude_2026-12-02.md`](provenance/reviewer_comments_claude_2026-12-02.md). The reviewer (Claude) is also Classifier A and a protocol contributor.

**Not changed:** no data were collected; no classification or adjudication label changed; no count, figure or ledger changed; no classifier or adjudicator was re-run; no experiment was performed; the corpus was not expanded. The technical report `reports/Committing_to_the_Bit_Technical_Report.txt` is byte-identical (sha256 `7cfe082e5b6669772b1f67870cca9a060b4bea5db44afaa4f6715b4fc9f9a87a`). Tags `v1.0.0` (1f3ae7b) and `v1.1.0` (26fff01) are not moved.

| # | Revision | Where |
|---|---|---|
| 1 | Unequal retrieval depth: only 29 of 214 comparable roots received conversation searches, which may partly explain why 42 of the 47 retained misses sit in the discovery thread | README executive summary, §2 finding 3, §4, §12; report v1.2 §2, §7 |
| 2 | Competing-provider conflict of interest (Claude, Gemini, ChatGPT) and protocol authorship (Claude drafted the phased prompts and codebook v1.1 before classifying; ChatGPT revised protocol and codebook to v1.2 before adjudicating), as potential, not demonstrated, bias; mitigation is the blinded human raters already in the proposed evaluation | README executive summary, §3, §12, §17; report v1.2 §2, §7 |
| 3 | July 2025 precedent: detailed discussion moved from README §11.8 into Addendum A (new §7 with the v1.1.0 text verbatim; new §8 on technical plausibility versus causal equivalence); two-sentence reference kept in README §11.8 and report v1.2 §8 | README §11.8, §12, versions note; `reports/Addendum_A_Deployment_Precedent.txt`; `provenance/PRECEDENT_SOURCES.md` (appended note) |
| 4 | Lead with the documented behaviour: evidence-to-effect inference (examples C, B) with same-thread counterexamples (E, D); classifier counts labelled supplementary; README §2 reordered (old numbering 6→1, 1→2, 2→3, 3→4, 4→5, 5→6) | README executive summary, §2, §11.5 cross-reference; report v1.2 summary, key findings, §3 |
| 5 | Indeterminate share disclosed (A 467/879; adjudicated 202/364) and split using existing recorded labels only | README executive summary, new §7.1, §12; report v1.2 §3, §7; new `adjudication/indeterminate_breakdown_v1.2.csv`, `scripts/tabulate_indeterminate_v1_2.py` |
| 6 | Provenance record of reviewer comments and responses | new `provenance/reviewer_comments_claude_2026-12-02.md`; `provenance/RELEASE_DECISIONS.md` and `provenance/INTEGRITY_AND_REPRODUCTION.md` (appended) |
| 7 | Revised technical report published as a **new file**; the original is unchanged | new `reports/Committing_to_the_Bit_Technical_Report_v1.2.txt` (also links the root post as `x.com/i/status/…`, as the README does) |
| 8 | Metadata | `CITATION.cff` version 1.2.0 (date-released 2026-12-02); this file (new); `SHA256SUMS` regenerated |

Files edited in place, with their v1.1.0 hashes (retrievable at tag `v1.1.0`):

| File | v1.1.0 sha256 | Nature of edit |
|---|---|---|
| `README.md` | `2ae24c1544b1126979fc4fd430e196d6c70af0d5f6a1370e1dd937bac1ebeada` | Release documentation; revised as listed above |
| `reports/Addendum_A_Deployment_Precedent.txt` | `8da5bc066e141f6144b42a26f01718662e791baeb5947a00e7869c4e07f45248` | Revision note added to the status block; Sections 7 and 8 appended; Sections 1–6 unchanged |
| `CITATION.cff` | (see tag) | version and abstract |
| `provenance/PRECEDENT_SOURCES.md`, `provenance/RELEASE_DECISIONS.md`, `provenance/INTEGRITY_AND_REPRODUCTION.md` | (see tag) | Append-only |

## v1.1.0 (2 December 2026): supplementary release

Added the bounded comparable-corpus verification extension (three related cases, A1–A3, not replications; `extensions/comparable_corpus_2026-12/`, Addendum B) and the July 2025 deployment precedent as context (README §11.8, Addendum A, `provenance/PRECEDENT_SOURCES.md`). v1.0.0 files unchanged.

## v1.0.0 (2 December 2026): original release

The citable record of the study.
