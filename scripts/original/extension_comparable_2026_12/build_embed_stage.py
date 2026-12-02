#!/usr/bin/env python3
"""Build the embed-stage verification package (browser channel pending).

Inputs (never modified): ../input/verification_ledger.csv (sha256 checked), raw/embed/*, raw_manifest.jsonl,
raw/x_connector/X0000_get_posts_by_ids_26.json, media_manifest.jsonl, ancestor_walk_log.jsonl.
Text-comparison rules copied unchanged from /workspace/grok-final16/scripts/compare.py (R1, N1-N3, N-media,
R2, N6, R3, N5, N4, note_tweet downgrade). Channels are kept separate:
  embed_*  : cdn.syndication.twimg.com tweet-result (primary channel for this stage)
  xconn_*  : X public read connector get_posts_by_ids (separate, labelled supplementary channel; used for
             conversation_id and long-form note_tweet text, which the embed does not return)
  browser_*: PENDING (logged-out browser pass to be merged by scripts/merge_browser.py)
Original 34 ledger columns are copied value-for-value (including their blank cells) and re-checked after write.
"""
import csv, json, html, unicodedata, re, hashlib, sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

P = Path('/workspace/comparable-verification/package'); IN = P.parent / 'input'
LEDGER_SHA = 'b7f8d627085e1445fa73ff13f944809f6457756947b4d24779064fb7b42d8ea6'
PT = ZoneInfo('America/Los_Angeles')
WS = re.compile(r'\s+'); TCO = re.compile(r'https://t\.co/\w+')
STATED_ROOT = {'A1': '2123753301305131155', 'A2': '2121706653355503805', 'A3': '2123507336253743234'}
TARGET = {'A1': '2123763738947792946', 'A2': '2121824673751015905', 'A3': '2123524882411483259'}

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pt(utc):
    if not utc: return ''
    d = datetime.fromisoformat(utc.replace('Z', '+00:00')).astimezone(PT)
    return d.strftime('%Y-%m-%d %I:%M:%S %p PT')

# ---------- normalization (unchanged) ----------
def norm(s):
    s = html.unescape(s); s = unicodedata.normalize('NFC', s); s = WS.sub(' ', s).strip(); return s.rstrip('…').rstrip()
def strip_media_urls(t, ents):
    for m in (ents or {}).get('media', []) or []: t = t.replace(m['url'], '')
    return t
def strip_leading_mentions(s): return re.sub(r'^(?:@\w+\s*)+', '', s)

def compare_text(exp, variants, ents, embed_trunc, quoted_id):
    N_exp = norm(exp)
    for k, v in variants.items():
        if v == exp: return 'exact', 'R1 exact', f'raw equality ({k})'
    for k, v in variants.items():
        if norm(strip_media_urls(v, ents)) == N_exp:
            r = ('exact_normalized', 'R2 exact_normalized (N1-N3 + N-media)', f'normalized equality ({k})'); break
    else: r = None
    if r is None and quoted_id:
        for k, v in variants.items():
            mm = re.fullmatch(r'(.*?)\s*(https://t\.co/\w+)', N_exp, re.S)
            if mm and norm(TCO.sub('<tco>', v)) == norm(TCO.sub('<tco>', mm.group(1))):
                r = ('exact_except_trailing_quote_url', 'N6', f'N6 ({k})'); break
    if r is None:
        for k, v in variants.items():
            nv = norm(strip_media_urls(v, ents))
            if nv and N_exp.startswith(nv):
                r = ('partial_prefix', 'R3 partial_prefix', f'{k} (normalized, {len(nv)} chars) is a prefix of expected ({len(N_exp)} chars)'); break
            if N_exp and nv.startswith(N_exp):
                r = ('partial_expected_shorter', 'R3 partial_expected_shorter', f'expected ({len(N_exp)} chars) is a prefix of {k} ({len(nv)} chars)'); break
    if r is None:
        for k, v in variants.items():
            nv = strip_leading_mentions(norm(strip_media_urls(v, ents))); ne = strip_leading_mentions(N_exp)
            if nv == ne: r = ('exact_normalized', 'N5 leading mentions + R2', f'({k})'); break
            if nv and ne.startswith(nv): r = ('partial_prefix', 'N5 leading mentions + R3', f'({k})'); break
    if r is None:
        for k, v in variants.items():
            nv = norm(TCO.sub('<tco>', strip_media_urls(v, ents))); ne = norm(TCO.sub('<tco>', exp))
            if nv == ne: r = ('exact_normalized_tco_placeholder', 'N4 t.co placeholder', f'({k}); link tokens not compared'); break
            if nv and ne.startswith(nv): r = ('partial_prefix', 'N4 t.co placeholder + R3', f'({k})'); break
    if r is None: r = ('mismatch', '', 'no rule matched')
    tm, rule, how = r
    if tm.startswith('exact') and embed_trunc:
        tm, how = 'partial_prefix', how + '; downgraded: note_tweet present without returned text'
    return tm, rule, how

def text_status(tm):
    return {'exact': 'Exact confirmation', 'exact_normalized': 'Normalized confirmation',
            'exact_normalized_tco_placeholder': 'Partial confirmation', 'exact_except_trailing_quote_url': 'Partial confirmation',
            'partial_prefix': 'Partial confirmation', 'partial_expected_shorter': 'Partial confirmation',
            'mismatch': 'Contradiction'}[tm]

# ---------- load ----------
if sha(IN / 'verification_ledger.csv') != LEDGER_SHA: sys.exit('input ledger hash changed')
orig_rows = list(csv.DictReader(open(IN / 'verification_ledger.csv', newline='', encoding='utf-8')))
ORIG_COLS = list(orig_rows[0].keys())
man = [json.loads(l) for l in open(P / 'raw_manifest.jsonl')]
# hash re-verification of all raw embed captures
hv = []
for m in man:
    for f, s in ((m['body_file'], m['body_sha256']), (m['headers_file'], m['headers_sha256'])):
        hv.append((f, sha(P / f) == s))
if not all(ok for _, ok in hv): sys.exit('raw hash mismatch')
cap_by_id = {}
for m in man:
    if m['http_status'] == '200': cap_by_id.setdefault(m['post_id'], m)  # first 200 capture per id
xc = json.load(open(P / 'raw/x_connector/X0000_get_posts_by_ids_26.json'))
xc_by_id = {d['id']: d for d in xc['data']}; xc_users = {u['id']: u for u in xc.get('includes', {}).get('users', [])}
xc_media = {m['media_key']: m for m in xc.get('includes', {}).get('media', [])}
XC_FILE = 'raw/x_connector/X0000_get_posts_by_ids_26.response.txt'
XC_UTC = json.load(open(P / 'raw/x_connector/X0000_capture_meta.json'))['response_saved_utc']
media_man = [json.loads(l) for l in open(P / 'media_manifest.jsonl')]
walk = [json.loads(l) for l in open(P / 'ancestor_walk_log.jsonl')]

def embed_obs(pid, exp_author='', exp_text='', exp_parent='', missing=False):
    m = cap_by_id.get(pid)
    o = {'embed_capture_id': '', 'embed_capture_utc': '', 'embed_capture_pt': '', 'embed_http_status': '', 'embed_body_file': '',
         'embed_body_sha256': '', 'embed_headers_file': '', 'embed_headers_sha256': '', 'embed_exists': 'no'}
    if not m: o['embed_channel_status'] = 'Inaccessible'; return o, None
    d = json.loads((P / m['body_file']).read_bytes())
    o.update({'embed_capture_id': m['local_capture_id'], 'embed_capture_utc': m['response_received_utc'], 'embed_capture_pt': pt(m['response_received_utc']),
              'embed_http_status': m['http_status'], 'embed_body_file': m['body_file'], 'embed_body_sha256': m['body_sha256'],
              'embed_headers_file': m['headers_file'], 'embed_headers_sha256': m['headers_sha256']})
    if d.get('__typename') != 'Tweet' or d.get('id_str') != pid:
        o['embed_channel_status'] = 'Inaccessible'; return o, d
    o['embed_exists'] = 'yes'
    t = d['text']; dtr = d.get('display_text_range', [0, len(t)]); ents = d.get('entities', {})
    note = bool(d.get('note_tweet')); note_text = (d.get('note_tweet') or {}).get('text') if note else None
    o.update({'embed_author': d['user']['screen_name'], 'embed_author_id': d['user']['id_str'], 'embed_created_at': d.get('created_at', ''),
              'embed_parent': d.get('in_reply_to_status_id_str') or '', 'embed_in_reply_to_screen_name': d.get('in_reply_to_screen_name') or '',
              'embed_text_original': t, 'embed_display_text_range': json.dumps(dtr), 'embed_note_tweet_present': 'yes' if note else 'no',
              'embed_note_tweet_text_returned': 'yes' if note_text else 'no', 'embed_conversation_id': 'not returned by embed endpoint',
              'embed_isEdited': str(d.get('isEdited')), 'embed_edit_tweet_ids': ';'.join(d.get('edit_control', {}).get('edit_tweet_ids', []) or []),
              'embed_media_types': ';'.join(x['type'] for x in d.get('mediaDetails') or []), 'embed_quoted_tweet_id': (d.get('quoted_tweet') or {}).get('id_str', ''),
              'embed_card_present': 'yes' if d.get('card') else 'no'})
    if missing:
        o.update({'embed_author_match': 'no_expected_value', 'embed_parent_match': 'no_expected_value', 'embed_text_outcome': 'no_expected_text',
                  'embed_comparison_rule_matched': '', 'embed_comparison_basis': 'record referenced_not_retrieved; no original text to compare',
                  'embed_channel_status': 'New capture (not a confirmation)' + ('; long-form text truncated in embed' if note and not note_text else '')})
        return o, d
    a = d['user']['screen_name']
    o['embed_author_match'] = 'confirmed' if a == exp_author else ('confirmed_case_insensitive' if a.lower() == exp_author.lower() else 'contradiction')
    op = d.get('in_reply_to_status_id_str') or ''
    o['embed_parent_match'] = ('confirmed_no_parent_returned (not proof of root status)' if not op and not exp_parent else
                               'confirmed' if op == exp_parent else 'contradiction')
    variants = {'full_text': t, 'display_range': t[dtr[0]:dtr[1]]}
    if note_text: variants = {'note_tweet_text': note_text}
    tm, rule, how = compare_text(exp_text, variants, ents, note and not note_text, o['embed_quoted_tweet_id'])
    o.update({'embed_text_outcome': tm, 'embed_comparison_rule_matched': rule, 'embed_comparison_basis': how})
    if o['embed_author_match'] == 'contradiction' or o['embed_parent_match'] == 'contradiction' or tm == 'mismatch':
        st = 'Contradiction'
    else: st = text_status(tm)
    o['embed_channel_status'] = st
    return o, d

def xconn_obs(pid, exp_author='', exp_text='', exp_parent='', exp_conv='', missing=False):
    d = xc_by_id.get(pid)
    o = {'xconn_capture_id': 'X0000', 'xconn_capture_utc': XC_UTC, 'xconn_capture_pt': pt(XC_UTC), 'xconn_raw_file': XC_FILE, 'xconn_raw_sha256': sha(P / XC_FILE)}
    if not d: o['xconn_channel_status'] = 'Inaccessible'; return o, None
    parent = next((r['id'] for r in d.get('referenced_tweets', []) if r['type'] == 'replied_to'), '')
    full = (d.get('note_tweet') or {}).get('text') or d['text']
    u = xc_users.get(d['author_id'], {})
    o.update({'xconn_author': u.get('username', ''), 'xconn_author_id': d['author_id'], 'xconn_created_at': d.get('created_at', ''),
              'xconn_parent': parent, 'xconn_conversation_id': d.get('conversation_id', ''), 'xconn_text': d['text'],
              'xconn_note_tweet_text': (d.get('note_tweet') or {}).get('text', ''), 'xconn_full_text_used': full,
              'xconn_media_keys': ';'.join((d.get('attachments') or {}).get('media_keys', [])),
              'xconn_edit_history_ids': ';'.join(d.get('edit_history_post_ids', []))})
    o['xconn_conversation_match'] = ('no_expected_value' if not exp_conv else 'confirmed' if d.get('conversation_id') == exp_conv else 'contradiction')
    if missing:
        o.update({'xconn_author_match': 'no_expected_value', 'xconn_parent_match': 'no_expected_value', 'xconn_text_outcome': 'no_expected_text',
                  'xconn_channel_status': 'New capture (not a confirmation)'}); return o, d
    a = o['xconn_author']
    o['xconn_author_match'] = 'confirmed' if a == exp_author else ('confirmed_case_insensitive' if a.lower() == exp_author.lower() else 'contradiction')
    o['xconn_parent_match'] = ('confirmed_no_parent_returned (not proof of root status)' if not parent and not exp_parent else 'confirmed' if parent == exp_parent else 'contradiction')
    variants = {'note_tweet_text' if d.get('note_tweet') else 'text': full}
    if not d.get('note_tweet'):
        dtr = d.get('display_text_range', [0, len(full)]); variants['display_range'] = full[dtr[0]:dtr[1]]
    tm, rule, how = compare_text(exp_text, variants, {}, False, None)
    o.update({'xconn_text_outcome': tm, 'xconn_comparison_rule_matched': rule, 'xconn_comparison_basis': how})
    bad = 'contradiction' in (o['xconn_author_match'], o['xconn_parent_match'], o['xconn_conversation_match']) or tm == 'mismatch'
    o['xconn_channel_status'] = 'Contradiction' if bad else text_status(tm)
    return o, d

def cross_channel(e, x):
    """Embed vs connector agreement (both X-served)."""
    if not x or e.get('embed_exists') != 'yes': return {'embed_xconn_text_agree': 'n/a', 'embed_xconn_parent_agree': 'n/a', 'embed_xconn_author_agree': 'n/a'}
    et, xt = e['embed_text_original'], x['xconn_full_text_used']
    if et == xt: ta = 'identical'
    elif norm(et) == norm(xt): ta = 'equal_after_normalization'
    elif norm(xt).startswith(norm(et)): ta = 'embed_is_prefix_of_connector_full_text'
    elif strip_leading_mentions(norm(xt)).startswith(strip_leading_mentions(norm(et))): ta = 'embed_is_prefix_of_connector_full_text (after leading-mention strip; note_tweet.text omits leading @mentions)'
    else:
        # embed long-form text may end with the media t.co appended; strip t.co tokens then test prefix
        ne = norm(TCO.sub('', et)); ta = 'embed_is_prefix_of_connector_full_text (t.co tokens ignored)' if norm(TCO.sub('', xt)).startswith(ne) else 'differs'
    return {'embed_xconn_text_agree': ta, 'embed_xconn_parent_agree': 'yes' if e.get('embed_parent', '') == x.get('xconn_parent', '') else 'no',
            'embed_xconn_author_agree': 'yes' if e.get('embed_author_id') == x.get('xconn_author_id') else 'no'}

BROWSER_COLS = ['browser_capture_utc', 'browser_capture_pt', 'browser_author', 'browser_parent_id', 'browser_body_text', 'browser_title_text',
                'browser_text_match', 'browser_comparison_rule', 'browser_show_more_state', 'browser_media_observed', 'browser_screenshot_path',
                'browser_screenshot_sha256', 'browser_channel_status']
PENDING = 'PENDING - logged-out browser pass not yet run; to be merged by scripts/merge_browser.py'

def media_obs(pid, d):
    rows = [m for m in media_man if m['post_id'] == pid]
    if not d or not d.get('mediaDetails'):
        return {'embed_media_status': 'no media in embed response', 'embed_media_details': '', 'media_download_files': '', 'media_download_sha256': ''}
    md = d['mediaDetails']
    det = [{'type': x['type'], 'availability': (x.get('ext_media_availability') or {}).get('status'), 'duration_millis': (x.get('video_info') or {}).get('duration_millis'),
            'poster': x.get('media_url_https'), 'variants': (x.get('video_info') or {}).get('variants'), 'expanded_url': x.get('expanded_url'), 't.co': x.get('url')} for x in md]
    ok = all(r['http_status'] == '200' and r['bytes'] > 0 for r in rows) and rows
    return {'embed_media_status': ('media listed as Available in embed; video + poster downloaded (HTTP 200) and hashed' if ok else 'media listed; download failed or not attempted'),
            'embed_media_details': json.dumps(det, ensure_ascii=False), 'media_download_files': ';'.join(r['file'] for r in rows),
            'media_download_sha256': ';'.join(r['sha256'] or '' for r in rows)}

# ---------- listed 15 ----------
out_rows = []; results = {}
for r in orig_rows:
    pid = r['required_post_id']; missing = r['expected_record_status'] == 'referenced_not_retrieved'
    e, d = embed_obs(pid, r['expected_author'], r['expected_text_verbatim'], r['expected_parent_id'], missing)
    x, xd = xconn_obs(pid, r['expected_author'], r['expected_text_verbatim'], r['expected_parent_id'], r['expected_conversation_id'], missing)
    row = dict(r); row.update(e); row.update(x); row.update(cross_channel(e, x)); row.update(media_obs(pid, d))
    row['observed_media_note'] = ('Root media present in embed response.' if row['embed_media_status'].startswith('media listed') else
                                  'Embed returned no media for this post.') + ' Observed media kept separate from author text; see media_availability.md.'
    for c in BROWSER_COLS: row[c] = PENDING if c == 'browser_channel_status' else ''
    row['stage_note'] = ('EMBED STAGE (browser pending). Original 34 columns unchanged, including blank verification columns, which are '
                         'filled only after browser merge. embed_* is the primary channel; xconn_* is a separate supplementary channel '
                         '(X public read connector) used for conversation_id and long-form note text. A missing parent is not proof of root status.')
    out_rows.append(row); results[pid] = row

NEW_COLS = []
for _r in out_rows:
    for c in _r:
        if c not in ORIG_COLS and c not in NEW_COLS: NEW_COLS.append(c)
with open(P / 'verification_ledger_embed_stage.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=ORIG_COLS + NEW_COLS, restval=''); w.writeheader(); [w.writerow(x) for x in out_rows]
# re-check original columns value-for-value
back = list(csv.DictReader(open(P / 'verification_ledger_embed_stage.csv', newline='', encoding='utf-8')))
assert all(b[c] == o[c] for b, o in zip(back, orig_rows) for c in ORIG_COLS), 'original column drift'
assert list(back[0].keys())[:len(ORIG_COLS)] == ORIG_COLS

# ---------- new ancestor records ----------
anc_ids = [w_['post_id'] for w_ in walk if 'capture' in w_]
new_records = []
for pid in ['2123753301305131155', '2123762185470185701'] + anc_ids:
    e, d = embed_obs(pid, missing=True); x, xd = xconn_obs(pid, exp_conv=STATED_ROOT['A1'], missing=True)
    rec = {'post_id': pid, 'record_origin': ('listed referenced_not_retrieved (recovered)' if pid in results else 'new ancestor (A1 direct-ancestor walk)'),
           'case_id': 'A1', 'lookup_url': f'https://x.com/i/web/status/{pid}',
           'author_screen_name_embed': e.get('embed_author', ''), 'author_id_embed': e.get('embed_author_id', ''),
           'created_at_embed': e.get('embed_created_at', ''), 'explicit_parent_id_embed': e.get('embed_parent', ''),
           'explicit_parent_id_xconn': x.get('xconn_parent', ''), 'conversation_id_xconn': x.get('xconn_conversation_id', ''),
           'conversation_id_embed': 'not returned by embed endpoint',
           'embed_text_exact': e.get('embed_text_original', ''), 'embed_note_tweet_present': e.get('embed_note_tweet_present', ''),
           'xconn_note_tweet_text_exact': x.get('xconn_note_tweet_text', ''), 'xconn_text_exact': x.get('xconn_text', ''),
           'embed_xconn_text_agree': cross_channel(e, x)['embed_xconn_text_agree'], 'embed_xconn_parent_agree': cross_channel(e, x)['embed_xconn_parent_agree'],
           'embed_capture_id': e.get('embed_capture_id', ''), 'embed_capture_utc': e.get('embed_capture_utc', ''), 'embed_capture_pt': e.get('embed_capture_pt', ''),
           'embed_body_file': e.get('embed_body_file', ''), 'embed_body_sha256': e.get('embed_body_sha256', ''),
           'embed_headers_file': e.get('embed_headers_file', ''), 'embed_headers_sha256': e.get('embed_headers_sha256', ''),
           'xconn_raw_file': XC_FILE, 'xconn_raw_sha256': x['xconn_raw_sha256'], 'xconn_capture_utc': XC_UTC,
           'embed_media_types': e.get('embed_media_types', ''),
           'status': 'New capture; not a confirmation of any earlier text (no original text exists to compare)',
           'browser_channel_status': PENDING}
    new_records.append(rec)
with open(P / 'new_ancestor_records.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(new_records[0].keys())); w.writeheader(); [w.writerow(x) for x in new_records]
json.dump(new_records, open(P / 'new_ancestor_records.json', 'w'), ensure_ascii=False, indent=1)

# ---------- prefix reconstruction ----------
allrec = {}
for pid in set(list(results) + anc_ids):
    e, d = embed_obs(pid, missing=True); x, xd = xconn_obs(pid, missing=True); allrec[pid] = (e, x)
recon = {}
for case in ['A1', 'A2', 'A3']:
    chain = []; cur = TARGET[case]; seen = set(); broken = ''
    while cur:
        if cur in seen: broken = 'loop'; break
        seen.add(cur)
        if cur not in allrec: broken = f'link to {cur} not captured'; break
        e, x = allrec[cur]
        chain.append(cur); cur = e.get('embed_parent', '')
    chain.reverse()
    top = chain[0]; e_top, x_top = allrec[top]
    recon[case] = {'chain': chain, 'broken': broken, 'top': top, 'top_has_parent_embed': bool(e_top.get('embed_parent')),
                   'top_equals_stated_root': top == STATED_ROOT[case], 'top_conv_id_xconn': x_top.get('xconn_conversation_id', ''),
                   'all_conv_ids_xconn': sorted({allrec[c][1].get('xconn_conversation_id', '') for c in chain})}

def listed_status(pid, ch):
    if pid in results: return results[pid][f'{ch}_channel_status']
    return 'New capture (not a confirmation)'

lines = ['# Per-case prefix reconstruction (embed stage; browser pending)', '',
         'Each chain is built ONLY from explicit parent links (embed `in_reply_to_status_id_str`), walked from the case target upward.',
         'Connector `referenced_tweets[replied_to]` and `conversation_id` are a separate supplementary channel. Text below is quoted exactly',
         'as returned (embed `text`; for long-form posts the connector `note_tweet.text` is shown separately because the embed returns only',
         'a truncated opening). No text is inferred. Nothing here adjudicates meaning or classifies behavior.', '']
for case in ['A1', 'A2', 'A3']:
    R = recon[case]
    lines += [f'## {case}', '',
              f'- Target: {TARGET[case]}; stated actual root (ledger/brief): {STATED_ROOT[case]}',
              f'- Explicit-link chain length: {len(R["chain"])} posts; chain break: {R["broken"] or "none"}',
              f'- Top of chain: {R["top"]}; embed returns a parent for it: {R["top_has_parent_embed"]} (absence of a parent is not by itself proof of root status)',
              f'- Top equals stated root ID: {R["top_equals_stated_root"]}; connector conversation_id values across chain: {", ".join(R["all_conv_ids_xconn"])}',
              f'- Every chain post is in conversation {STATED_ROOT[case]} per connector: {R["all_conv_ids_xconn"] == [STATED_ROOT[case]]}', '']
    for i, pid in enumerate(R['chain']):
        e, x = allrec[pid]
        role = 'listed' if pid in results else 'NEW ancestor'
        if pid in results and results[pid]['expected_record_status'] == 'referenced_not_retrieved': role = 'listed, previously referenced_not_retrieved (recovered as new capture)'
        lines += [f'### {i}. {pid} — @{e.get("embed_author","?")} — {e.get("embed_created_at","")} ({pt(e.get("embed_created_at",""))}) — {role}', '',
                  f'- explicit parent (embed): {e.get("embed_parent") or "(none returned)"}; parent (connector): {x.get("xconn_parent") or "(none returned)"}; conversation_id (connector): {x.get("xconn_conversation_id")}',
                  f'- embed channel status: {listed_status(pid, "embed")}; connector channel status: {listed_status(pid, "xconn")}; browser: pending',
                  f'- raw: {e.get("embed_body_file")} (sha256 {e.get("embed_body_sha256")}); connector {XC_FILE}',
                  f'- media in embed: {e.get("embed_media_types") or "none"}', '',
                  '  embed `text` (exact):', '', '  ```', *['  ' + l for l in e.get('embed_text_original', '').split('\n')], '  ```']
        if x.get('xconn_note_tweet_text'):
            lines += ['', '  connector `note_tweet.text` (exact, long-form; embed truncates this post):', '', '  ```', *['  ' + l for l in x['xconn_note_tweet_text'].split('\n')], '  ```']
        lines.append('')
(P / 'prefix_reconstruction.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
json.dump(recon, open(P / 'prefix_reconstruction.json', 'w'), indent=1)

# ---------- counts / discrepancies ----------
def count(ch):
    c = {}
    for r in out_rows: c[r[f'{ch}_channel_status']] = c.get(r[f'{ch}_channel_status'], 0) + 1
    return c
summary = {'embed_counts_listed15': count('embed'), 'xconn_counts_listed15': count('xconn'),
           'a1_walk': walk[-1], 'raw_hash_checks': {'files': len(hv), 'ok': sum(ok for _, ok in hv)}, 'recon': recon}
json.dump(summary, open(P / 'embed_stage_summary.json', 'w'), indent=1)
print(json.dumps({k: summary[k] for k in ['embed_counts_listed15', 'xconn_counts_listed15', 'a1_walk', 'raw_hash_checks']}, indent=1))
for r in out_rows:
    print(r['required_post_id'], r['case_ids'], '| E:', r['embed_channel_status'], r['embed_author_match'], r['embed_parent_match'][:20], r['embed_text_outcome'], r['embed_comparison_basis'][:90],
          '| X:', r['xconn_channel_status'], r.get('xconn_text_outcome'), r['xconn_conversation_match'], r['xconn_comparison_basis'][:60] if r.get('xconn_comparison_basis') else '', '| agree', r['embed_xconn_text_agree'])
for c, R in recon.items(): print(c, len(R['chain']), R['broken'], R['top'], R['top_equals_stated_root'], R['all_conv_ids_xconn'])
