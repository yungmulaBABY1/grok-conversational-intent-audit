#!/usr/bin/env python3
"""Derive the PUBLIC metadata tables of the comparable-corpus verification extension (v1.1.0)
from the PRIVATE verification package. Publishes IDs, statuses, rules, timestamps and SHA-256
hashes only: no post text, handles, user IDs, screenshots, media or raw API bodies.
Usage: build_extension.py PRIVATE_PACKAGE_DIR OUTPUT_DIR
The private package is read-only; nothing in it is modified."""
import csv, json, os, sys, hashlib
PKG, OUT = sys.argv[1], sys.argv[2]
P = lambda *a: os.path.join(PKG, *a)
L = {r['required_post_id']: r for r in csv.DictReader(open(P('verification_ledger_final.csv'), encoding='utf-8'))}
N = {r['post_id']: r for r in csv.DictReader(open(P('new_ancestor_records_final.csv'), encoding='utf-8'))}
chains = json.load(open(P('prefix_reconstruction.json')))
media = [json.loads(l) for l in open(P('media_manifest.jsonl')) if l.strip()]
GROK = '1720665183188922368'
V100 = {'2123763738947792946': 'MISSED_REASSESSMENT', '2121824673751015905': 'PARTIAL_GROUNDING',
        '2123524882411483259': 'SUCCESSFUL_GROUNDING'}  # v1.0.0 adjudicated outcomes (unchanged)
TARGET = {'A1': '2123763738947792946', 'A2': '2121824673751015905', 'A3': '2123524882411483259'}
media_posts = {m['post_id'] for m in media}
rows = []
for case, info in chains.items():
    chain = info['chain']; root = chain[0]
    root_author = None
    for pos, pid in enumerate(chain, 1):
        if pid in L:
            r = L[pid]
            origin = 'listed_previously_missing_recovered' if r['expected_record_status'] == 'referenced_not_retrieved' else 'listed_previously_captured'
            author_id = r['embed_author_id'] or r['xconn_author_id']
            created = r['expected_created_at'] or r['xconn_created_at']
            parent = r['embed_parent']; parent_x = r['xconn_parent']
            conv = r['xconn_conversation_id']
            e_st, x_st, b_st, f_st = r['embed_channel_status'], r['xconn_channel_status'], r['browser_channel_status'], r['final_verification_status']
            e_rule, b_rule = r['embed_comparison_rule_matched'], r['browser_comparison_rule']
            longform = r['embed_note_tweet_present']
            hashes = (r['embed_body_sha256'], r['embed_headers_sha256'], r['xconn_raw_sha256'], r['browser_screenshot_sha256'], r['browser_report_sha256'])
            times = (r['embed_capture_utc'], r['xconn_capture_utc'], r['browser_capture_utc'])
            if origin.startswith('listed_previously_missing'):
                e_st = x_st = b_st = f_st = 'New capture (not a confirmation)'
        else:
            r = N[pid]; origin = 'new_direct_ancestor'
            author_id = r['author_id_embed']; created = r['created_at_embed']
            parent = r['explicit_parent_id_embed']; parent_x = r['explicit_parent_id_xconn']
            conv = r['conversation_id_xconn']
            e_st = x_st = 'New capture (not a confirmation)'; b_st = r['browser_channel_status']; f_st = r['final_verification_status']
            e_rule, b_rule = '', r['browser_comparison_rule']
            longform = r['embed_note_tweet_present']
            hashes = (r['embed_body_sha256'], r['embed_headers_sha256'], r['xconn_raw_sha256'], r['browser_screenshot_sha256'], r['browser_report_sha256'])
            times = (r['embed_capture_utc'], r['xconn_capture_utc'], r['browser_capture_utc'])
        if pos == 1: root_author = author_id
        role = 'grok' if author_id == GROK else ('root_author' if author_id == root_author else 'participant')
        is_grok = author_id == GROK
        rows.append(dict(
            case_id=case, prefix_position=pos, prefix_length=len(chain), post_id=pid,
            lookup_url=(f'https://x.com/grok/status/{pid}' if is_grok else f'https://x.com/i/status/{pid}'),
            author_is_grok=str(is_grok), author_role=role, is_case_target=str(pid == TARGET[case]),
            record_origin=origin, created_at_utc=created,
            explicit_parent_id=parent, parent_embed_connector_agree=str(parent == parent_x),
            parent_on_logged_out_browser='not exposed',
            conversation_id_connector_only=conv, media_on_post=str(pid in media_posts), long_form_note=longform,
            embed_status=e_st, connector_status=x_st, browser_status=b_st, final_status=f_st,
            embed_rule=e_rule, browser_rule=b_rule,
            v1_0_0_adjudicated_outcome=V100.get(pid, ''),
            embed_capture_utc=times[0], connector_capture_utc=times[1], browser_capture_utc=times[2],
            embed_body_sha256=hashes[0], embed_headers_sha256=hashes[1], connector_raw_sha256=hashes[2],
            browser_screenshot_sha256=hashes[3], browser_report_sha256=hashes[4]))
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'evidence_index.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
# media: metadata + hashes only
mrows = []
for m in media:
    mrows.append(dict(case_id=m['case'], post_id=m['post_id'], kind=m['kind'], media_type=m.get('media_type', ''),
                      duration_ms=m.get('duration_millis', ''), embed_availability=(m.get('ext_media_availability') or {}).get('status', ''),
                      http_status=m.get('http_status', ''), bytes=m.get('bytes', m.get('file_bytes', '')), sha256=m.get('sha256', m.get('file_sha256', '')),
                      downloaded_utc=m.get('response_received_utc', ''), human_review='none', published='no (withheld: identifiable people / third-party media)'))
with open(os.path.join(OUT, 'root_media_metadata.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(mrows[0]), lineterminator='\n'); w.writeheader(); w.writerows(mrows)
# private package manifest (hash only)
pm = []
for line in open(P('SHA256SUMS')):
    h, path = line.rstrip('\n').split('  ', 1)
    top = path.split('/')[0]
    cat = {'raw': 'raw capture', 'browser': 'browser capture', 'derived': 'automated media reading',
           'input_as_received': 'assignment input', 'scripts': 'code', 'provenance': 'rules'}.get(top, 'derived table/report')
    pm.append(dict(private_path=path, bytes=os.path.getsize(P(path)), sha256=h, category=cat, published='no'))
pm.append(dict(private_path='SHA256SUMS', bytes=os.path.getsize(P('SHA256SUMS')),
               sha256=hashlib.sha256(open(P('SHA256SUMS'), 'rb').read()).hexdigest(), category='checksum list', published='no'))
with open(os.path.join(OUT, 'private_package_manifest.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(pm[0]), lineterminator='\n'); w.writeheader(); w.writerows(pm)
print(len(rows), 'evidence rows;', len(mrows), 'media rows;', len(pm), 'private files hashed')
