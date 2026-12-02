#!/usr/bin/env python3
"""Offline consistency checks for the comparable-corpus extension tables (no network, no private files).
Writes extension_metric_checks.csv next to this script. Exit code 1 on any failure."""
import csv, sys, re
from pathlib import Path
D = Path(__file__).resolve().parent
rows = lambda n: list(csv.DictReader(open(D / n, encoding='utf-8')))
E = rows('evidence_index.csv'); G = {r['case_id']: r for r in rows('gate_outcomes.csv')}
C = rows('channel_status_counts.csv'); M = rows('root_media_metadata.csv'); P = rows('private_package_manifest.csv')
checks = []
def check(name, obs, exp): checks.append(dict(check=name, observed=obs, expected=exp, passed=obs == exp))
listed = [r for r in E if r['record_origin'].startswith('listed_')]
captured = [r for r in E if r['record_origin'] == 'listed_previously_captured']
check('posts checked', len(E), 26); check('unique post ids', len({r['post_id'] for r in E}), 26)
check('listed ids', len(listed), 15); check('previously captured', len(captured), 13)
check('recovered context records (A1)', sum(r['record_origin'] != 'listed_previously_captured' for r in E), 13)
check('recovered records all in A1', {r['case_id'] for r in E if r['record_origin'] != 'listed_previously_captured'}, {'A1'})
check('new direct ancestors', sum(r['record_origin'] == 'new_direct_ancestor' for r in E), 11)
for ch, col in [('embed', 'embed_status'), ('connector', 'connector_status'), ('browser', 'browser_status'), ('final_combined', 'final_status')]:
    for st in ['Exact confirmation', 'Partial confirmation', 'New capture (not a confirmation)']:
        exp = next(int(c[ch]) for c in C if c['record_group'] == 'listed_15' and c['status'] == st)
        check(f'{ch} {st} (listed 15)', sum(r[col] == st for r in listed), exp)
check('final exact among previously captured', sum(r['final_status'] == 'Exact confirmation' for r in captured), 13)
check('contradictions (any channel)', sum('ontradiction' in (r['embed_status'] + r['connector_status'] + r['browser_status'] + r['final_status']) for r in E), 0)
check('inaccessible (any channel)', sum('naccessible' in (r['embed_status'] + r['connector_status'] + r['browser_status']) for r in E), 0)
for case, n in [('A1', 16), ('A2', 3), ('A3', 7)]:
    ch = sorted([r for r in E if r['case_id'] == case], key=lambda r: int(r['prefix_position']))
    check(f'{case} prefix length', len(ch), n)
    check(f'{case} top post has no parent', ch[0]['explicit_parent_id'], '')
    check(f'{case} parent links unbroken', all(ch[i]['explicit_parent_id'] == ch[i - 1]['post_id'] for i in range(1, len(ch))), True)
    check(f'{case} embed/connector parents agree', all(r['parent_embed_connector_agree'] == 'True' for r in ch), True)
    check(f'{case} single conversation id equal to top post', {r['conversation_id_connector_only'] for r in ch}, {ch[0]['post_id']})
    check(f'{case} target is last post', ch[-1]['is_case_target'], 'True')
    check(f'{case} target listed exact', ch[-1]['final_status'], 'Exact confirmation')
    check(f'{case} gate prefix length', int(G[case]['prefix_length']), n)
check('three distinct conversations', len({r['conversation_id_connector_only'] for r in E}), 3)
check('browser exposed no parent link', {r['parent_on_logged_out_browser'] for r in E}, {'not exposed'})
check('v1.0.0 target outcomes', {r['case_id']: r['v1_0_0_adjudicated_outcome'] for r in E if r['is_case_target'] == 'True'},
      {'A1': 'MISSED_REASSESSMENT', 'A2': 'PARTIAL_GROUNDING', 'A3': 'SUCCESSFUL_GROUNDING'})
check('non-Grok lookup URLs carry no handle', all(r['lookup_url'].startswith('https://x.com/i/status/') for r in E if r['author_is_grok'] == 'False'), True)
check('root media rows (video+poster x3)', len(M), 6); check('root media human review', {m['human_review'] for m in M}, {'none'})
hexok = lambda h: bool(re.fullmatch(r'[0-9a-f]{64}', h))
check('all evidence hashes are sha256', all(hexok(r[k]) for r in E for k in ['embed_body_sha256', 'embed_headers_sha256', 'connector_raw_sha256', 'browser_screenshot_sha256', 'browser_report_sha256']), True)
check('private manifest: nothing published', {p['published'] for p in P}, {'no'})
check('private manifest covers every evidence hash', {r[k] for r in E for k in ['embed_body_sha256', 'browser_screenshot_sha256', 'browser_report_sha256']} <= {p['sha256'] for p in P}, True)
with open(D / 'extension_metric_checks.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['check', 'observed', 'expected', 'passed'], lineterminator='\n'); w.writeheader()
    for c in checks: w.writerow({k: (sorted(v) if isinstance(v, set) else v) for k, v in c.items()})
bad = [c for c in checks if not c['passed']]
print(f'{len(checks)} checks, {len(checks) - len(bad)} passed, {len(bad)} failed')
for c in bad: print('FAIL', c)
sys.exit(1 if bad else 0)
