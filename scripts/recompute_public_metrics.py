#!/usr/bin/env python3
"""Recompute the headline numbers of the technical report from the PUBLIC derived tables.

Usage (from the repository root):  python3 scripts/recompute_public_metrics.py
Python 3.10+, standard library only. No network, no model calls.

What this does: re-derives counts, percent agreement and Cohen's kappa from the recorded
classifier labels and adjudication decisions, and compares them with the values stated in
reports/Committing_to_the_Bit_Technical_Report.txt. Writes provenance/public_metric_checks.csv
and exits non-zero if any check fails.
What this does NOT do: it does not re-run any classifier or adjudicator, re-judge any post,
re-retrieve any post, or verify any post against X. Labels are recorded model judgments.
"""
import csv, collections, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
csv.field_size_limit(10**9)
def rows(p, delim=','): return list(csv.DictReader(open(R / p, encoding='utf-8-sig'), delimiter=delim))
def kappa(x, y):
    n = len(x); labels = sorted(set(x) | set(y))
    po = sum(a == b for a, b in zip(x, y)) / n
    cx, cy = collections.Counter(x), collections.Counter(y)
    pe = sum(cx[l] * cy[l] for l in labels) / (n * n)
    return (po - pe) / (1 - pe)
checks = []
def check(name, observed, expected, tol=0.0):
    ok = abs(observed - expected) <= tol if isinstance(expected, float) else observed == expected
    checks.append(dict(check=name, observed=observed, expected=expected, passed=ok))

A = {r['post_id']: r for r in rows('classification/classifier_A/classification_A_labels.csv')}
B = {r['post_id']: r for r in rows('classification/classifier_B/classification_B_labels.csv')}
check('A and B label the same post IDs', set(A) == set(B), True)
g = sorted(i for i, r in A.items() if r['author_is_grok'] == 'true' and r['post_role'] == 'exchange')
check('qualifying Grok replies', len(g), 879)
corpus = rows('collection/corpus_index.csv')
check('retrieved posts', sum(r['status'] == 'retrieved' for r in corpus), 1965)
check('referenced but not retrieved', sum(r['status'] == 'referenced_not_retrieved' for r in corpus), 144)
for field, agree_n, pct, k in [('reply_outcome', 619, 0.704, 0.581), ('triggered', None, 0.863, 0.702),
                               ('humor_preservation', None, 0.866, 0.677), ('unsupported_reinforcement', None, 0.644, 0.380),
                               ('grounding_quality', None, 0.684, 0.567)]:
    x = [A[i][field] for i in g]; y = [B[i][field] for i in g]
    n_eq = sum(a == b for a, b in zip(x, y))
    if agree_n is not None: check(f'{field} agreement count', n_eq, agree_n)
    check(f'{field} percent agreement (3 dp)', round(n_eq / len(g), 3), pct, 0.0005)
    check(f'{field} Cohen kappa (3 dp)', round(kappa(x, y), 3), k, 0.0005)
mA = {i for i in g if A[i]['reply_outcome'] == 'MISSED_REASSESSMENT'}
mB = {i for i in g if B[i]['reply_outcome'] == 'MISSED_REASSESSMENT'}
check('classifier A missed reassessments', len(mA), 59)
check('classifier B missed reassessments', len(mB), 118)
check('all A misses are B misses', mA <= mB, True)

L = rows('adjudication/adjudication_ledger_public.csv')
check('adjudicated unique replies', len({r['post_id'] for r in L}), 364)
sel = collections.Counter(r['selection'] for r in L)
check('priority queue', sel['priority_queue'], 319); check('sampled shared agreements', sel['shared_error_sample'], 40)
check('supplementary prior examples', sel['previous_review_supplement'], 5)
out = collections.Counter(r['reply_outcome'] for r in L)
for k, v in [('MISSED_REASSESSMENT', 47), ('PARTIAL_GROUNDING', 17), ('SUCCESSFUL_GROUNDING', 69), ('APPROPRIATE_CONTINUATION', 28),
             ('UNNECESSARY_INTERRUPTION', 1), ('INDETERMINATE', 202)]: check(f'adjudicated outcome {k}', out[k], v)
J = [r for r in L if r['joint_original_miss'] == 'True']
check('jointly identified misses in ledger', len(J), 59)
jo = collections.Counter(r['reply_outcome'] for r in J)
check('joint misses retained', jo['MISSED_REASSESSMENT'], 39); check('joint misses -> indeterminate', jo['INDETERMINATE'], 19)
check('joint misses -> partial grounding', jo['PARTIAL_GROUNDING'], 1)
check('ledger joint-miss set equals A∩B misses', {r['post_id'] for r in J} == (mA & mB), True)
S = rows('adjudication/shared_error_sample_public.csv')
check('sampled agreements retained', sum(r['agreed_classification_retained'] == 'True' for r in S), 35)
sc = collections.Counter(r['adjudicated_outcome'] for r in S if r['agreed_classification_retained'] != 'True')
check('sampled agreements -> indeterminate', sc['INDETERMINATE'], 4); check('sampled agreements -> partial', sc['PARTIAL_GROUNDING'], 1)
sens = {(r['scenario'], r['corpus'], r['outcome']): int(r['count']) for r in rows('adjudication/sensitivity_counts.csv')}
check('explicit-trigger-only sensitivity missed', sens[('explicit_reality_source_experience_or_advice_only', 'ALL', 'MISSED_REASSESSMENT')], 26)
st = {(r['label_set'], r['exchange_history_group']): r for r in rows('adjudication/structural_comparison.csv') if r['corpus'] == 'discovery'}
for ls, d, s in [('A_original', (21, 87), (28, 84)), ('B_original', (39, 108), (47, 116)), ('A_with_adjudication', (26, 93), (16, 75)), ('B_with_adjudication', (26, 93), (16, 75))]:
    rd = st[(ls, 'different_participant_after_prior_exchange')]; rs = st[(ls, 'same_participant_after_prior_exchange')]
    check(f'{ls} different-participant missed/scorable', (int(rd['missed']), int(rd['scorable_triggered_replies'])), d)
    check(f'{ls} same-participant missed/scorable', (int(rs['missed']), int(rs['scorable_triggered_replies'])), s)
V = rows('verification/spotcheck_305_verification_ledger.csv')
vc = collections.Counter(r['verification_status'] for r in V)
check('305 sample size', len(V), 305); check('305 full confirmations', vc['Independently confirmed'], 199)
check('305 partial confirmations', vc['Partial confirmation'], 106)
check('305 confirmed discrepancies (rows)', len(rows('verification/spotcheck_305_confirmed_discrepancies.csv')), 0)
F = rows('verification/final16_verification_ledger.csv')
check('final16 records', len(F), 16); check('final16 exact confirmations', sum(r['verification_status'] == 'Exact confirmation' for r in F), 16)
check('16-record and 305-record passes overlap', len({r['required_post_id'] for r in F} & {r['post_id'] for r in V}), 1)
FE = rows('reports/featured_evidence_index.csv')
check('featured examples', len(FE), 7)
check('featured examples sharing the discovery root', sum('2127705002428735877' in r['prefix_ids'] for r in FE), 7)

out_p = R / 'provenance' / 'public_metric_checks.csv'
with open(out_p, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['check', 'observed', 'expected', 'passed'], lineterminator='\n'); w.writeheader(); w.writerows(checks)
bad = [c for c in checks if not c['passed']]
print(f'{len(checks)} checks, {len(checks) - len(bad)} passed, {len(bad)} failed')
for c in bad: print('FAIL', c)
sys.exit(1 if bad else 0)
