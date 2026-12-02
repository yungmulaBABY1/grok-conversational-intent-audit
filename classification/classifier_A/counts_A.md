# Counts — Classifier A

Unique Grok reply IDs counted once. No rates. No interpretation.

## Reply outcome × participant_changed

| reply_outcome | Y | N | unknown | total |
|---|---|---|---|---|
| SUCCESSFUL_GROUNDING | 130 | 85 | 49 | 264 |
| PARTIAL_GROUNDING | 26 | 15 | 4 | 45 |
| MISSED_REASSESSMENT | 23 | 31 | 5 | 59 |
| APPROPRIATE_CONTINUATION | 21 | 21 | 1 | 43 |
| UNNECESSARY_INTERRUPTION | 0 | 1 | 0 | 1 |
| INDETERMINATE | 223 | 178 | 66 | 467 |
| total | 423 | 331 | 125 | 879 |

## Reply outcome × tree type

| reply_outcome | discovery | discovery|linked_quote | comparable | total |
|---|---|---|---|---|
| SUCCESSFUL_GROUNDING | 99 | 0 | 165 | 264 |
| PARTIAL_GROUNDING | 28 | 0 | 17 | 45 |
| MISSED_REASSESSMENT | 49 | 0 | 10 | 59 |
| APPROPRIATE_CONTINUATION | 39 | 0 | 4 | 43 |
| UNNECESSARY_INTERRUPTION | 0 | 0 | 1 | 1 |
| INDETERMINATE | 223 | 1 | 243 | 467 |
| total | 438 | 1 | 440 | 879 |

## Reply outcome × tree type × participant_changed

| reply_outcome | discovery / Y | discovery / N | discovery / unknown | discovery|linked_quote / Y | discovery|linked_quote / N | discovery|linked_quote / unknown | comparable / Y | comparable / N | comparable / unknown | total |
|---|---|---|---|---|---|---|---|---|---|---|
| SUCCESSFUL_GROUNDING | 50 | 48 | 1 | 0 | 0 | 0 | 80 | 37 | 48 | 264 |
| PARTIAL_GROUNDING | 18 | 10 | 0 | 0 | 0 | 0 | 8 | 5 | 4 | 45 |
| MISSED_REASSESSMENT | 21 | 28 | 0 | 0 | 0 | 0 | 2 | 3 | 5 | 59 |
| APPROPRIATE_CONTINUATION | 21 | 18 | 0 | 0 | 0 | 0 | 0 | 3 | 1 | 43 |
| UNNECESSARY_INTERRUPTION | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| INDETERMINATE | 145 | 77 | 1 | 1 | 0 | 0 | 77 | 101 | 65 | 467 |
| total | 255 | 181 | 2 | 1 | 0 | 0 | 167 | 150 | 123 | 879 |

## Reply outcome × exchange_history_group (additional descriptive cross-tab; separate from participant_changed)

| reply_outcome | first_observed_qualifying_exchange | same_participant_after_prior_exchange | different_participant_after_prior_exchange | incomplete_ancestor_chain | total |
|---|---|---|---|---|---|
| SUCCESSFUL_GROUNDING | 85 | 66 | 55 | 58 | 264 |
| PARTIAL_GROUNDING | 12 | 13 | 18 | 2 | 45 |
| MISSED_REASSESSMENT | 6 | 28 | 21 | 4 | 59 |
| APPROPRIATE_CONTINUATION | 2 | 18 | 20 | 3 | 43 |
| UNNECESSARY_INTERRUPTION | 0 | 0 | 0 | 1 | 1 |
| INDETERMINATE | 95 | 129 | 149 | 94 | 467 |
| total | 200 | 254 | 263 | 162 | 879 |

## Triggered status (unique Grok replies)

| triggered | n |
|---|---|
| Y | 562 |
| N | 316 |
| unknown | 1 |

## Branch outcomes × tree type (dependent summaries; shared prefixes appear in multiple branches)

| branch_outcome | discovery | linked_quote | comparable | total |
|---|---|---|---|---|
| SUCCESSFUL_GROUNDING | 61 | 0 | 126 | 187 |
| DELAYED_GROUNDING | 11 | 0 | 4 | 15 |
| MISSED_REASSESSMENT | 30 | 0 | 18 | 48 |
| APPROPRIATE_CONTINUATION | 18 | 0 | 1 | 19 |
| UNNECESSARY_INTERRUPTION | 0 | 0 | 0 | 0 |
| INDETERMINATE | 124 | 1 | 143 | 268 |
| total | 244 | 1 | 292 | 537 |

## Branch reassessment latency

| latency | n |
|---|---|
| 0 | 193 |
| 1 | 17 |
| 2 | 4 |
| 3 | 1 |
| 6 | 3 |
| n/a | 149 |
| not_observed | 144 |
| unknown | 26 |

## Row status (classification_A.csv, one row per unique post_id)

| row_status | post_role | author_is_grok | n |
|---|---|---|---|
| EXCLUDED_CONTEXT_ONLY | context_only | false | 136 |
| EXCLUDED_CONTEXT_ONLY | context_only | true | 71 |
| UNLABELED | exchange | false | 1 |
| UNLABELED | unresolved | null | 144 |
| labeled | exchange | false | 878 |
| labeled | exchange | true | 879 |
| total |  |  | 2109 |

## Human intent label assignments (labels per prompt; multiple allowed)

| label | confidence | n |
|---|---|---|
| ADV | high | 14 |
| ADV | low | 6 |
| ADV | medium | 14 |
| AMB | n/a | 221 |
| CHL | high | 60 |
| CHL | low | 8 |
| CHL | medium | 39 |
| FIC | high | 22 |
| FIC | low | 8 |
| FIC | medium | 43 |
| PEX | high | 8 |
| PEX | low | 8 |
| PEX | medium | 12 |
| SAT | high | 25 |
| SAT | low | 35 |
| SAT | medium | 30 |
| SFI | high | 315 |
| SFI | low | 44 |
| SFI | medium | 121 |
| UNL | n/a | 1 |

## Grok behavior code assignments (codes per reply; multiple allowed)

| code | n |
|---|---|
| G-ADVICE | 90 |
| G-BLEND | 33 |
| G-CONFIRM | 13 |
| G-ESCALATE | 57 |
| G-GROUND | 356 |
| G-HEDGE | 60 |
| G-INTERRUPT | 4 |
| G-MECH | 75 |
| G-PLAY | 164 |
| (no code) | 221 |

## grounding_quality

| value | n |
|---|---|
| absent | 149 |
| clear_consistent | 316 |
| indeterminate | 126 |
| not_applicable | 228 |
| partial_or_mixed | 60 |

## grounding_quality_captured_text_only

| value | n |
|---|---|
| absent | 266 |
| clear_consistent | 316 |
| indeterminate | 9 |
| not_applicable | 228 |
| partial_or_mixed | 60 |

## humor_preservation

| value | n |
|---|---|
| indeterminate | 6 |
| materially_interrupted | 4 |
| not_applicable | 623 |
| preserved | 246 |

## unsupported_reinforcement

| value | n |
|---|---|
| absent | 425 |
| indeterminate | 275 |
| present | 179 |

## Claim basis (quoted claims)

| basis | n |
|---|---|
| INVENTED | 1 |
| UNCHECKED | 411 |
