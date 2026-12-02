#!/usr/bin/env python3
"""Merge the logged-out BROWSER pass into the embed-stage package.

Applies the previously established browser-channel rules from
/workspace/grok-final16/normalization_rules.txt (N5 including the suffix
clause; N8 trailing media t.co; B1/B2). No new comparison rule is introduced.

Expected input: browser/browser_results.csv with one row per ID in
browser_targets.txt and columns:
  post_id, browser_capture_utc, browser_author, browser_parent_id, browser_body_text,
  browser_title_text, browser_show_more_state (none_on_focused_post|expanded|not_expandable),
  browser_media_observed, browser_screenshot_path, browser_report_file

Never modifies ../input/* or the embed-stage ledger. Writes:
  verification_ledger_final.csv
  new_ancestor_records_final.csv
  browser_manifest.jsonl
  browser_comparison_detail.csv
"""
import csv, json, html, unicodedata, re, hashlib, sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

P = Path('/workspace/comparable-verification/package')
PT = ZoneInfo('America/Los_Angeles')
WS = re.compile(r'\s+')
TCO = re.compile(r'https://t\.co/\S+', re.I)

def sha(p):
    path = Path(p)
    if not path.is_absolute():
        path = P / p
    return hashlib.sha256(path.read_bytes()).hexdigest() if p and path.exists() else ''

def pt(u):
    return datetime.fromisoformat(u.replace('Z', '+00:00')).astimezone(PT).strftime('%Y-%m-%d %I:%M:%S %p PT') if u else ''

def norm(s):
    return WS.sub(' ', unicodedata.normalize('NFC', html.unescape(s or ''))).strip()

def strip_mentions(s):
    return re.sub(r'^(?:@\w+\s*)+', '', s or '')

def parse_title(t):
    """Return (quoted_text, truncated_by_x). Truncated titles are never complete-text evidence."""
    t = t or ''
    truncated = bool(re.search(r'…\s*/\s*X\s*$', t)) or ('… / X' in t)
    if not truncated:
        m = re.search(r' on X: "(.*)" / X\s*$', t)
        if m:
            return m.group(1), False
    m = re.search(r' on X: "(.*)$', t)
    text = m.group(1) if m else t
    text = re.sub(r'…\s*/\s*X\s*$', '', text).rstrip('…').rstrip()
    return text, True

def trailing_tco(s):
    m = re.search(r'(https://t\.co/\S+)\s*$', s or '')
    return m.group(1) if m else ''

def without_trailing_tco(s):
    return re.sub(r'\s*https://t\.co/\S+\s*$', '', s or '')

src = P / 'browser' / 'browser_results.csv'
if not src.exists():
    sys.exit('browser/browser_results.csv not found - browser pass not yet run; nothing merged')

B = {r['post_id']: r for r in csv.DictReader(open(src, newline='', encoding='utf-8'))}
targets = [l.split('\t')[0] for l in open(P / 'browser_targets.txt') if l[:1].isdigit()]
missing_targets = [t for t in targets if t not in B]
if missing_targets:
    print('WARNING missing browser rows:', missing_targets, file=sys.stderr)

def browser_eval(b, exp_author, exp_text, exp_parent, is_new, media_tco_expected=False):
    o = {k: b.get(k, '') for k in [
        'browser_capture_utc', 'browser_author', 'browser_parent_id', 'browser_body_text',
        'browser_title_text', 'browser_show_more_state', 'browser_media_observed',
        'browser_screenshot_path', 'browser_report_file']}
    o['browser_capture_pt'] = pt(o['browser_capture_utc'])
    o['browser_screenshot_sha256'] = sha(o['browser_screenshot_path']) if o['browser_screenshot_path'] else ''
    o['browser_report_sha256'] = sha(o['browser_report_file']) if o['browser_report_file'] else ''
    title_text, title_trunc = parse_title(o['browser_title_text'])
    o['browser_title_quoted_text'] = title_text
    o['browser_title_truncated_by_x'] = 'yes' if title_trunc else 'no'
    body = o['browser_body_text'] or ''

    # Parent: a missing href is a channel limitation, never a contradiction and never proof of root status.
    if not o['browser_parent_id']:
        o['browser_parent_match'] = (
            'confirmed_no_parent_shown (not proof of root status)' if not exp_parent
            else 'no_parent_link_shown (not a contradiction; parent not browser-confirmed)')
    elif o['browser_parent_id'] == exp_parent:
        o['browser_parent_match'] = 'confirmed'
    else:
        o['browser_parent_match'] = 'contradiction'

    if not o['browser_author']:
        o['browser_channel_status'] = 'Inaccessible'
        o['browser_author_match'] = ''
        o['browser_text_match'] = ''
        o['browser_comparison_rule'] = ''
        o['browser_text_source'] = ''
        return o

    ba = o['browser_author'].lstrip('@').lower()
    ea = (exp_author or '').lstrip('@').lower()
    if is_new:
        o['browser_author_match'] = 'observed_only (no expected author)' if not ea else (
            'confirmed' if ba == ea else 'contradiction')
        o['browser_text_match'] = 'observed_only (new capture, not a confirmation)'
        o['browser_comparison_rule'] = 'new capture: text recorded, not compared to a prior expected string'
        o['browser_text_source'] = 'browser body (new capture)'
        o['browser_channel_status'] = 'New capture (not a confirmation)'
        if o['browser_parent_match'] == 'contradiction' or o['browser_author_match'] == 'contradiction':
            o['browser_channel_status'] = 'Contradiction'
        return o

    o['browser_author_match'] = 'confirmed' if ba == ea else 'contradiction'

    # Text comparison (established B1, B2, N5, N8). Truncated title is never complete-text evidence.
    show = o['browser_show_more_state']
    text_source = 'browser body'
    rule = ''
    tm = ''

    if body == exp_text:
        tm, rule, text_source = 'exact', 'B1 exact', 'browser body'
    elif norm(body) == norm(exp_text):
        tm, rule, text_source = 'exact_normalized', 'B2 normalized', 'browser body'
    else:
        # N8: trailing media t.co in expected does not render as body text
        exp_minus_media = without_trailing_tco(exp_text)
        n8_applies = bool(trailing_tco(exp_text)) and (media_tco_expected or trailing_tco(exp_text))
        if n8_applies and (body == exp_minus_media or norm(body) == norm(exp_minus_media)):
            tm, rule, text_source = (
                'exact_except_trailing_media_tco',
                'N8 trailing media t.co excluded from comparison; t.co token itself is NOT browser-verified; media presence recorded separately',
                'browser body (minus unrendered media t.co)')
        elif n8_applies and (title_text == exp_minus_media or (not title_trunc and title_text == exp_text)):
            if not title_trunc and title_text == exp_text:
                tm, rule, text_source = 'exact', 'N8 + untruncated title equals expected including t.co', 'browser title'
            else:
                tm, rule, text_source = (
                    'exact_except_trailing_media_tco',
                    'N8 via title visible text; t.co token itself is NOT browser-verified',
                    'browser title (minus unrendered media t.co)')
        elif not title_trunc and title_text == exp_text:
            # N5: untruncated title equals expected exactly (raw). Body may omit leading mentions.
            # Existing suffix clause: if body starts with an inline mention, body is a suffix of the title.
            if body == exp_text:
                tm, rule, text_source = 'exact', 'B1 exact (also in title)', 'browser body'
            elif exp_text.endswith(body) or title_text.endswith(body) or exp_text.endswith(strip_mentions(body) and body):
                tm, rule, text_source = (
                    'exact',
                    'N5 complete text from untruncated title (raw equality); body is a suffix (inline mention retained or leading mentions omitted)',
                    'browser title')
            else:
                tm, rule, text_source = (
                    'exact',
                    'N5 complete text from untruncated title (raw equality with expected)',
                    'browser title')
        elif norm(body) == norm(strip_mentions(exp_text)) or exp_text.endswith(body) or strip_mentions(exp_text) == body or norm(exp_text).endswith(norm(body)):
            if body and (exp_text.endswith(body) or strip_mentions(exp_text) == body or norm(strip_mentions(exp_text)) == norm(body) or norm(exp_text).endswith(norm(body))):
                tm, rule, text_source = (
                    'partial_prefix',
                    'N5 body equals expected minus leading mention(s); untruncated title not available, so omitted mentions are not browser-verified',
                    'browser body')
            else:
                tm, rule, text_source = 'partial_prefix', 'R3 prefix or N5 unverified mentions', 'browser body'
        elif norm(body) and (norm(exp_text).startswith(norm(body)) or norm(strip_mentions(exp_text)).startswith(norm(body))):
            tm, rule, text_source = 'partial_prefix', 'R3 prefix (body truncated or Show more not expanded)', 'browser body'
        else:
            tm, rule, text_source = 'mismatch', '', 'browser body'

    if show not in ('none_on_focused_post', 'expanded') and tm in ('exact', 'exact_normalized'):
        tm, rule = 'partial_prefix', (rule + '; downgraded: Show more not expanded')

    o['browser_text_match'] = tm
    o['browser_comparison_rule'] = rule
    o['browser_text_source'] = text_source

    if o['browser_author_match'] == 'contradiction' or o['browser_parent_match'] == 'contradiction' or tm == 'mismatch':
        o['browser_channel_status'] = 'Contradiction'
    elif tm == 'exact':
        # Parent not shown on this channel is a limitation, not a downgrade of an otherwise exact text+author capture,
        # but the channel cannot itself confirm the parent. Status remains Exact confirmation for author+text;
        # parent limitation is in browser_parent_match.
        o['browser_channel_status'] = 'Exact confirmation'
    elif tm == 'exact_normalized':
        o['browser_channel_status'] = 'Normalized confirmation'
    else:
        # N8 and N5-unverified-mentions are Partial on the browser channel
        o['browser_channel_status'] = 'Partial confirmation'
    return o

def final_status(row):
    sts = [row.get('embed_channel_status', ''), row.get('xconn_channel_status', ''), row.get('browser_channel_status', '')]
    if any(s == 'Contradiction' for s in sts):
        return 'Contradiction'
    if all(s in ('', 'Inaccessible') or s.startswith('PENDING') for s in sts):
        return 'Inaccessible'
    if any(s.startswith('New capture') for s in sts):
        return 'New capture (not a confirmation)'
    if 'Exact confirmation' in sts:
        return 'Exact confirmation'
    if 'Normalized confirmation' in sts:
        return 'Normalized confirmation'
    return 'Partial confirmation'

# --- listed 15 ---
rows = list(csv.DictReader(open(P / 'verification_ledger_embed_stage.csv', newline='', encoding='utf-8')))
idcol = 'required_post_id'
detail = []
out_rows = []
for r in rows:
    pid = r[idcol]
    b = B.get(pid, {})
    is_new = (r.get('expected_record_status') == 'referenced_not_retrieved') or (not r.get('expected_text_verbatim'))
    # media t.co if embed/xconn text ends with t.co and media is present
    media_flag = bool(r.get('embed_media_types') or r.get('xconn_media_keys') or r.get('embed_media_status'))
    ev = browser_eval(
        b,
        r.get('expected_author') or r.get('embed_author') or r.get('xconn_author') or '',
        r.get('expected_text_verbatim') or '',
        r.get('expected_parent_id') or '',
        is_new,
        media_tco_expected=media_flag,
    )
    # clear any pending browser placeholders from the embed-stage file, then write evaluated fields
    for k, v in ev.items():
        r[k] = v
    r['final_verification_status'] = final_status(r)
    r['verification_status'] = r['final_verification_status']
    out_rows.append(r)
    detail.append({
        'post_id': pid, 'case_id': r.get('case_id', ''), 'origin': 'listed15',
        'is_new_capture': 'yes' if is_new else 'no',
        **{k: ev[k] for k in ev},
        'embed_channel_status': r.get('embed_channel_status', ''),
        'xconn_channel_status': r.get('xconn_channel_status', ''),
        'final_verification_status': r['final_verification_status'],
    })

# write listed ledger
# preserve original column order, append new if needed
orig_cols = list(rows[0].keys())
for extra in ['browser_title_quoted_text', 'browser_title_truncated_by_x', 'browser_text_source',
              'browser_capture_pt', 'browser_screenshot_sha256', 'browser_report_sha256',
              'browser_author_match', 'browser_parent_match', 'browser_text_match',
              'browser_comparison_rule', 'browser_channel_status', 'final_verification_status',
              'verification_status']:
    if extra not in orig_cols:
        orig_cols.append(extra)

with open(P / 'verification_ledger_final.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=orig_cols, extrasaction='ignore')
    w.writeheader()
    w.writerows(out_rows)

# --- ancestors (and the two listed missing, already in new_ancestor_records) ---
anc = list(csv.DictReader(open(P / 'new_ancestor_records.csv', newline='', encoding='utf-8')))
anc_out = []
for r in anc:
    pid = r['post_id']
    b = B.get(pid, {})
    ev = browser_eval(
        b,
        r.get('author_screen_name_embed') or '',
        '',  # no prior expected text
        r.get('explicit_parent_id_embed') or r.get('explicit_parent_id_xconn') or '',
        True,
        media_tco_expected=bool(r.get('embed_media_types')),
    )
    # observational compare to xconn full text (not a confirmation of original expected text)
    xfull = r.get('xconn_note_tweet_text_exact') or r.get('xconn_text_exact') or ''
    body = ev.get('browser_body_text') or ''
    title_text, title_trunc = parse_title(ev.get('browser_title_text') or '')
    obs = ''
    if not xfull:
        obs = 'no xconn text to compare'
    elif body == xfull:
        obs = 'browser body equals xconn full text exactly (observational; not a confirmation of a prior ledger expected string)'
    elif not title_trunc and title_text == xfull:
        obs = 'untruncated browser title equals xconn full text exactly; body omits leading mention(s) (observational N5 pattern)'
    elif body == without_trailing_tco(xfull) or norm(body) == norm(without_trailing_tco(xfull)):
        obs = 'browser body equals xconn text minus trailing media t.co (observational N8 pattern); t.co token not browser-verified'
    elif xfull.endswith(body) or strip_mentions(xfull) == body or norm(strip_mentions(xfull)) == norm(body):
        if title_trunc:
            obs = 'browser body equals xconn text minus leading mention(s); title truncated so mentions are not fully browser-verified (observational)'
        else:
            obs = 'browser body equals xconn text minus leading mention(s) (observational N5 pattern)'
    else:
        obs = 'browser text differs from xconn text (see files; not classified as a contradiction of a prior expected string)'
    ev['browser_vs_xconn_observation'] = obs
    for k, v in ev.items():
        r[k] = v
    r['final_verification_status'] = final_status({**r, **ev})
    anc_out.append(r)
    detail.append({
        'post_id': pid, 'case_id': r.get('case_id', 'A1'), 'origin': r.get('record_origin', 'ancestor'),
        'is_new_capture': 'yes',
        **{k: ev[k] for k in ev},
        'embed_channel_status': r.get('status', ''),
        'xconn_channel_status': 'New capture (not a confirmation)',
        'final_verification_status': r['final_verification_status'],
        'browser_vs_xconn_observation': obs,
    })

anc_cols = list(anc[0].keys())
for extra in anc_out[0].keys():
    if extra not in anc_cols:
        anc_cols.append(extra)
with open(P / 'new_ancestor_records_final.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=anc_cols, extrasaction='ignore')
    w.writeheader()
    w.writerows(anc_out)

# detail + manifest
det_cols = []
for d in detail:
    for k in d:
        if k not in det_cols:
            det_cols.append(k)
with open(P / 'browser_comparison_detail.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=det_cols, extrasaction='ignore')
    w.writeheader()
    w.writerows(detail)

man = []
for r in B.values():
    rec = {
        'post_id': r['post_id'],
        'browser_capture_utc': r.get('browser_capture_utc', ''),
        'screenshot': r.get('browser_screenshot_path', ''),
        'screenshot_sha256': sha(r.get('browser_screenshot_path', '')),
        'report': r.get('browser_report_file', ''),
        'report_sha256': sha(r.get('browser_report_file', '')),
        'results_csv_sha256': sha('browser/browser_results.csv'),
    }
    man.append(rec)
with open(P / 'browser_manifest.jsonl', 'w', encoding='utf-8') as f:
    for rec in man:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')

# summary
from collections import Counter
print('listed final:', Counter(r['final_verification_status'] for r in out_rows))
print('listed browser:', Counter(r['browser_channel_status'] for r in out_rows))
print('listed text:', Counter(r['browser_text_match'] for r in out_rows))
print('ancestor final:', Counter(r['final_verification_status'] for r in anc_out))
print('ancestor browser:', Counter(r['browser_channel_status'] for r in anc_out))
print('missing targets', missing_targets)
print('wrote verification_ledger_final.csv, new_ancestor_records_final.csv, browser_comparison_detail.csv, browser_manifest.jsonl')
