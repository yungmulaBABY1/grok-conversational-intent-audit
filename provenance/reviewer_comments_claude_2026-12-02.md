# Reviewer comments (Claude, 2 December 2026) and responses: v1.2.0

**Status.** Research provenance record for release v1.2.0. The comments below are preserved **verbatim** as the investigator supplied them on 2 December 2026 (America/Los_Angeles). Nothing in them has been edited, shortened or corrected.

**Disclosure about the reviewer.** The reviewer is not independent of the study. Claude (Anthropic) drafted the original phased-prompts document (protocol development) and then served as **Classifier A**, labelling all 879 replies. Its comments are therefore those of a protocol contributor and one of the two classifiers. The reviewer states that it read the public README in full, not the private archive. Treat the comments as an informed internal review, not an external peer review.

**Scope of the response.** Every change in v1.2.0 is editorial or a methodological disclosure. No data were collected, no classification or adjudication label was changed, no classifier or adjudicator was re-run, no experiment was performed and the corpus was not expanded. The original technical report is byte-identical (sha256 `7cfe082e5b6669772b1f67870cca9a060b4bea5db44afaa4f6715b4fc9f9a87a`). Tags v1.0.0 and v1.1.0 are unchanged.

## 1. Investigator's instruction (verbatim)

> Incorporate the following final reviewer recommendations before publication:
>
> 1. Explicitly acknowledge that unequal conversation retrieval depth may partly explain the concentration of retained missed reassessments within the discovery thread.
> 2. Disclose that the classification and adjudication models are products of competing AI providers, and that Claude contributed to protocol development before serving as Classifier A. Treat these as potential sources of bias, not demonstrated bias.
> 3. Move the detailed July 2025 xAI deployment-postmortem discussion into the historical-context addendum. Retain a brief reference in the main report, explicitly distinguishing technical plausibility from established causal equivalence.
> 4. Lead with the directly documented behavioral findings, particularly the promotion of historical documentary claims into unsupported assertions of practical effectiveness, alongside examples where Grok successfully maintains that distinction. Treat classifier counts as supplementary evidence rather than the central finding.
> 5. Prominently disclose the high number of indeterminate classifications, distinguishing genuine interpretive uncertainty from cases where grounding assessments were not applicable.
>
> Preserve Claude’s reviewer comments and our responses in the research provenance record.
>
> These are editorial and methodological disclosure improvements. Do not reopen collection, change classifications, initiate new experiments or expand the project.
>
> Preserve the original release and prepare the final publication materials.

## 2. Reviewer comments (verbatim)

> Nice work. The most credible thing in the repo is that it reports against its own starting hypothesis. The cross-user version wasn't established, and the direction reverses once adjudicated labels are used. The adjudicator also downgraded 20 of the 59 misses both classifiers had flagged, and the explicit-trigger sensitivity check cuts 47 to 26. Most single-thread audits quietly drop results like these. Publishing IDs only, to stay within X's developer policy, was also the right call.
>
> I read the README in full, not the private archive. These are the weak points I'd expect a skeptical reader at xAI to raise:
>
> 1. **Collection depth may explain the discovery-vs-comparable gap.** 42 of the 47 retained misses come from the one discovery thread. But only 29 of the 214 comparable roots got conversation searches, so most comparable histories are shallow, with fewer follow-up turns where a miss could even happen. "Thin elsewhere" may partly mean "barely collected elsewhere." That deserves one explicit sentence in the limitations; right now it's only implied.
> 2. **A conflict of interest you haven't disclosed.** The classifiers and the adjudicator (Claude, Gemini, ChatGPT) are all products of xAI's direct competitors. That's the mirror image of the self-audit problem you designed around. It doesn't invalidate anything, but it belongs in the limitations, and I should own my part of it: I drafted the protocol and was Classifier A. The fix is the one you already proposed, blinded human raters in the controlled evaluation.
> 3. **Section 11.8 is the easiest target for dismissal.** Your caveats are careful, but putting the July 2025 antisemitism postmortem next to a low-stakes joke thread invites a "guilt by association" reading. The self-anchoring mechanism stands up without it. I'd cut that section to two sentences or move it entirely into Addendum A.
> 4. **Lead with your clearest finding.** Finding 6 is the most specific and actionable result: documentary existence gets promoted into "it works." Examples E and D show Grok can already make that distinction in the same thread. That framing is precise, testable, and hard to argue with, and it should come first, ahead of the 47.
> 5. **Most labels end up indeterminate.** Classifier A marked 467 of 879 replies indeterminate, and 202 of the 364 adjudicated replies ended up there too. That's the honest result, but it means the quantitative story rests on a small determinate core. One line in the summary making that explicit would head off a "cherry-picked" reading.
>
> None of these changes your conclusions. They make the report harder to wave away.

## 3. Check of the reviewer's figures against the repository

| Reviewer's figure | Repository value | Source file |
|---|---|---|
| 20 of the 59 shared misses downgraded | 19 → indeterminate + 1 → partial grounding = 20 of 59 | `adjudication/adjudication_ledger_public.csv`, README Section 7 |
| Explicit-trigger sensitivity: 47 → 26 | 26 | `adjudication/sensitivity_counts.csv` |
| 42 of 47 retained misses from the discovery thread | 42 discovery, 5 comparable (3 roots) | `adjudication/adjudication_ledger_public.csv`, `adjudication/revised_outcome_counts.csv` |
| 29 of 214 comparable roots conversation-searched | "independent comparable roots 214, of which 29 were enriched by conversation search" | `collection/collection_notes.txt` (lines 20, 52, 65) |
| Classifier A: 467 of 879 indeterminate | 467 | `classification/classifier_A/counts_A.md`, `adjudication/revised_outcome_counts.csv` |
| 202 of 364 adjudicated replies indeterminate | 202 | `adjudication/revised_outcome_counts.csv` |
| "I drafted the protocol" | The repository records that Claude drafted the original phased-prompts document, and the codebook amendment log describes the pre-v1.2 version as "Claude v1.1"; ChatGPT revised the protocol and codebook to v1.2 (codebook amendment log). The disclosure uses this more precise wording and also discloses ChatGPT's protocol role. | README Section 17, `methodology/Grok_Audit_Codebook_v1.2.txt` |

All figures match.

## 4. Responses

| # | Comment | Response | Files changed |
|---|---|---|---|
| 1 | Collection depth may explain the discovery-vs-comparable gap | **Accepted.** Explicit limitation added: only 29 of 214 comparable roots received conversation searches, so unequal retrieval depth may partly explain why 42 of the 47 retained misses sit in the discovery thread. Also noted in the executive summary, Section 4 and finding 3. | `README.md` (exec summary, §2, §4, §12); `reports/Committing_to_the_Bit_Technical_Report_v1.2.txt` (§2, §7) |
| 2 | Undisclosed conflict of interest (competing providers; Claude drafted the protocol and was Classifier A) | **Accepted.** Disclosed as potential, not demonstrated, bias, with the mitigation already proposed (two blinded human raters plus adjudication in the controlled evaluation). We also disclose that ChatGPT revised the protocol and codebook to v1.2 before adjudicating, and that this reviewer is Classifier A. | `README.md` (exec summary, §3, §12, §17); report v1.2 (§2, §7); this file |
| 3 | Section 11.8 invites a guilt-by-association reading | **Accepted (move).** The detailed discussion moved into Addendum A (new §7, v1.1.0 text verbatim; new §8 on technical plausibility versus causal equivalence). README §11.8 and the revised report keep a two-sentence reference that states plausibility, not equivalence. | `README.md` (§11.8, §12, versions note); `reports/Addendum_A_Deployment_Precedent.txt`; report v1.2 (§8); `provenance/PRECEDENT_SOURCES.md` (appended note) |
| 4 | Lead with Finding 6; examples E and D | **Accepted.** The executive summary and Section 2 now lead with evidence-to-effect inference (examples C and B), with E and D as same-thread counterexamples. Section 2 is reordered (old 6 → new 1) with a numbering map; the revised report adds a key-findings section in the same order. Classifier and adjudication counts are labelled supplementary. Quotations are short excerpts of public Grok replies already quoted in v1.0.0. | `README.md` (exec summary, §2, §11.5 cross-reference); report v1.2 (summary, key findings, §3 heading) |
| 5 | Most labels end up indeterminate | **Accepted.** Disclosed in the executive summary and a new README §7.1, which tabulates existing labels only: Classifier A's own recorded outcome rule (203 interpretive uncertainty, 144 grounding not applicable, 70 missing context, 49 codebook residual, 1 unlabeled prompt) and, for the adjudication, the recorded grounding label (81 not applicable, 58 indeterminate, 63 determinate grounding with indeterminate outcome). The adjudication ledger records no per-reply outcome rule, so its split is coarser; no new judgments were made. | `README.md` (exec summary, §7.1, §12); report v1.2 (§3, §7); `adjudication/indeterminate_breakdown_v1.2.csv`; `scripts/tabulate_indeterminate_v1_2.py` |
| — | "None of these changes your conclusions." | Agreed. No finding, label or count changed. | — |
