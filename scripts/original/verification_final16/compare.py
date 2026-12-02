#!/usr/bin/env python3
"""Deterministic comparison of this pass's embed captures vs the 16-record ledger.

Adapted from /workspace/grok-verify/scripts/compare.py for this ledger's column
names (required_post_id, expected_author, expected_text_verbatim, expected_parent_id).
Normalization rules R1, N1–N3, N-media, N6, R3, N5, N4 are applied unchanged.

Never modifies original_ledger.csv. Does not fill the ledger's verification
columns (11–21). Writes embed_results.jsonl, embed_results.csv, and (if any)
embed_discrepancies.csv. Browser results are merged later, separately.
"""
import csv, json, html, unicodedata, re, hashlib
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

B = Path('/workspace/grok-final16')
PT = ZoneInfo('America/Los_Angeles')

# --- hash verification of raw captures against raw_manifest.jsonl ---
def verify_raw_hashes():
    man = [json.loads(l) for l in open(B / 'raw_manifest.jsonl')]
    report = []
    ok = mismatches = missing = 0
    for m in man:
        for kind, fn, expected in (
            ('body', m['body_file'], m['body_sha256']),
            ('headers', m['headers_file'], m['headers_sha256']),
        ):
            path = B / 'raw' / fn
            if not path.exists():
                missing += 1
                report.append(f'MISSING {m["local_capture_id"]} {kind} {fn}')
                continue
            got = hashlib.sha256(path.read_bytes()).hexdigest()
            if got != expected:
                mismatches += 1
                report.append(
                    f'MISMATCH {m["local_capture_id"]} {kind} {fn} '
                    f'manifest={expected} computed={got}'
                )
            else:
                ok += 1
                report.append(f'OK {m["local_capture_id"]} {kind} {fn} sha256={got} bytes={path.stat().st_size}')
    lines = [
        'RAW CAPTURE SHA256 VERIFICATION',
        'Against raw_manifest.jsonl; computed from files in raw/.',
        f'manifest entries: {len(man)} (body+headers checks: {len(man)*2})',
        f'matches: {ok}',
        f'mismatches: {mismatches}',
        f'missing files: {missing}',
        '',
        *report,
        '',
        'PASS' if mismatches == 0 and missing == 0 and ok == len(man) * 2 else 'FAIL',
    ]
    (B / 'hash_verification.txt').write_text('\n'.join(lines) + '\n')
    if mismatches or missing or ok != len(man) * 2:
        raise SystemExit('hash verification failed; see hash_verification.txt')
    return man

def utc_to_pt(utc_s):
    """Convert a Z/offset UTC timestamp to America/Los_Angeles with a PT label."""
    dt = datetime.fromisoformat(utc_s.replace('Z', '+00:00'))
    local = dt.astimezone(PT)
    # 12-hour clock with microseconds, zone named explicitly.
    return local.strftime(f'%Y-%m-%d %I:%M:%S.{local.microsecond:06d} %p PT')

# --- normalization (unchanged from the 305-record pass) ---
WS = re.compile(r'\s+')
TCO = re.compile(r'https://t\.co/\w+')

def norm(s):
    s = html.unescape(s)
    s = unicodedata.normalize('NFC', s)
    s = WS.sub(' ', s).strip()
    s = s.rstrip('…').rstrip()
    return s

def cp_slice(s, a, b):
    return s[a:b]

def strip_media_urls(text, ents):
    for m in ents.get('media', []) or []:
        text = text.replace(m['url'], '')
    return text

def strip_leading_mentions(s):
    return re.sub(r'^(?:@\w+\s*)+', '', s)

def compare_text(exp, t, dtr, ents, note, note_has_text, quoted_id):
    """Return (text_match, rule, basis). First match wins; same order as prior pass."""
    body_t = cp_slice(t, dtr[0], dtr[1])
    vis_variants = {'full_text': t, 'display_range': body_t}
    N_exp = norm(exp)
    embed_trunc = note and not note_has_text
    tm = 'mismatch'
    rule = ''
    how = ''

    # R1 exact — raw string equality, no normalization
    for k, v in vis_variants.items():
        if v == exp:
            tm = 'exact'
            rule = 'R1 exact'
            how = f'raw equality ({k})'
            break

    # R2 exact_normalized — N1–N3 + N-media
    if tm != 'exact':
        for k, v in vis_variants.items():
            nv = norm(strip_media_urls(v, ents))
            if nv == N_exp:
                tm = 'exact_normalized'
                rule = 'R2 exact_normalized (N1–N3 + N-media)'
                how = f'normalized equality ({k})'
                break

    # N6: embed omits trailing quote-permalink t.co present in expected text
    if tm == 'mismatch' and quoted_id is not None:
        for k, v in vis_variants.items():
            mm = re.fullmatch(r'(.*?)\s*(https://t\.co/\w+)', N_exp, re.S)
            if mm and norm(TCO.sub('<tco>', v)) == norm(TCO.sub('<tco>', mm.group(1))):
                tm = 'exact_except_trailing_quote_url'
                rule = 'N6 exact_except_trailing_quote_url'
                how = (
                    f'N6: embed {k} equals expected minus its final t.co URL; '
                    f'embed returns quoted_tweet id {quoted_id} instead of that URL; '
                    f'URL token itself not confirmed'
                )
                break

    # R3 prefix
    if tm == 'mismatch':
        for k, v in vis_variants.items():
            nv = norm(strip_media_urls(v, ents))
            if nv and N_exp.startswith(nv):
                tm = 'partial_prefix'
                rule = 'R3 partial_prefix'
                how = (
                    f'embed {k} (normalized, {len(nv)} chars) is a prefix of expected '
                    f'({len(N_exp)} chars)'
                    + ('; embed text truncated (note_tweet id only, no note_tweet text)' if embed_trunc else '')
                )
                break
            if N_exp and nv.startswith(N_exp):
                tm = 'partial_expected_shorter'
                rule = 'R3 partial_expected_shorter'
                how = (
                    f'expected (normalized, {len(N_exp)} chars) is a prefix of embed {k} '
                    f'({len(nv)} chars)'
                )
                break

    # N5 leading mentions, then R2/R3 again
    if tm == 'mismatch':
        for k, v in vis_variants.items():
            nv = strip_leading_mentions(norm(strip_media_urls(v, ents)))
            ne = strip_leading_mentions(N_exp)
            if nv == ne:
                tm = 'exact_normalized'
                rule = 'N5 leading mentions + R2'
                how = f'normalized equality after leading-mention strip ({k})'
                break
            if nv and ne.startswith(nv):
                tm = 'partial_prefix'
                rule = 'N5 leading mentions + R3'
                how = (
                    f'prefix after leading-mention strip ({k})'
                    + ('; embed truncated' if embed_trunc else '')
                )
                break

    # N4 t.co placeholder
    if tm == 'mismatch':
        for k, v in vis_variants.items():
            nv = norm(TCO.sub('<tco>', strip_media_urls(v, ents)))
            ne = norm(TCO.sub('<tco>', exp))
            if nv == ne:
                tm = 'exact_normalized_tco_placeholder'
                rule = 'N4 t.co placeholder'
                how = (
                    f'N4: equal after t.co URLs replaced by placeholder ({k}); '
                    f'link tokens differ/not compared'
                )
                break
            if nv and ne.startswith(nv):
                tm = 'partial_prefix'
                rule = 'N4 t.co placeholder + R3'
                how = (
                    f'N4: embed {k} is a prefix of expected after t.co URLs replaced by placeholder; '
                    f't.co tokens differ between embed and expected'
                    + ('; embed text truncated (note_tweet id only)' if embed_trunc else '')
                )
                break

    # Downgrade any "exact" outcome if the embed shows note_tweet without text
    if tm.startswith('exact') and embed_trunc:
        how = (how + '; downgraded: embed indicates long-form note_tweet without returned text')
        tm = 'partial_prefix'
        rule = (rule + '; downgraded (note_tweet without text)') if rule else 'downgraded (note_tweet without text)'

    embed_text_normalized = norm(strip_media_urls(body_t, ents))
    return tm, rule, how, N_exp, embed_text_normalized


def embed_channel_status(exists, author_match, parent_match, text_match):
    """This pass's labels, embed channel only (methodology_note.txt)."""
    if exists == 'not_checked':
        return 'Not checked'  # should not occur; all 16 have captures
    if exists == 'inaccessible':
        return 'Inaccessible'
    if 'contradiction' in (author_match, parent_match) or text_match == 'mismatch':
        return 'Contradiction'
    # Complete text, no normalization
    if text_match == 'exact':
        return 'Exact confirmation'
    # Complete text only after documented normalization (N1–N3, N-media, N5 equality).
    # N4 and N6 do not confirm complete text (link tokens not compared / URL not confirmed)
    # and stay Partial, matching the prior-pass mapping.
    if text_match == 'exact_normalized':
        return 'Normalized confirmation'
    # Truncated prefix is not a contradiction
    return 'Partial confirmation'


def main():
    man = verify_raw_hashes()
    ledger_path = B / 'original_ledger.csv'
    ledger_sha_before = hashlib.sha256(ledger_path.read_bytes()).hexdigest()
    expected_sha = 'a30f9bfe4eb8db6b721d1a11c5951627975e44245539165c096370f3f68e06fa'
    if ledger_sha_before != expected_sha:
        raise SystemExit(f'original_ledger.csv sha256 {ledger_sha_before} != {expected_sha}')

    rows = list(csv.DictReader(open(ledger_path, encoding='utf-8-sig')))
    orig_cols = list(rows[0].keys())
    # Guard: never write expected columns; we do not rewrite this file at all.
    assert orig_cols[:10] == [
        'required_post_id', 'lookup_url', 'expected_author', 'expected_text_verbatim',
        'expected_parent_id', 'expected_created_at', 'expected_capture_time',
        'expected_capture_completeness', 'expected_record_status', 'existing_verification_status',
    ], orig_cols[:10]

    cap = {}
    for m in man:
        if m['endpoint'] == 'syndication' and m['phase'] == 'final16':
            cap[m['post_id']] = m  # last capture wins

    results = []
    disc = []
    for r in rows:
        pid = r['required_post_id']
        m = cap.get(pid)
        res = {'required_post_id': pid}
        exp = r['expected_text_verbatim']
        if not m:
            res.update(
                embed_exists='not_checked',
                embed_channel_status='Not checked',
                author_match='unverified',
                parent_match='unverified',
                text_outcome='unknown',
                comparison_rule_matched='',
            )
            results.append(res)
            continue

        res['embed_capture_id'] = m['local_capture_id']
        res['embed_capture_utc'] = m['response_received_utc']
        res['embed_capture_pt'] = utc_to_pt(m['response_received_utc'])
        res['embed_http_status'] = m['http_status']
        res['embed_body_sha256'] = m['body_sha256']
        body = (B / 'raw' / m['body_file']).read_bytes()
        # Confirm the body we parse is the manifested hash
        if hashlib.sha256(body).hexdigest() != m['body_sha256']:
            raise SystemExit(f'body hash drift while reading {m["body_file"]}')
        d = None
        try:
            d = json.loads(body) if body else None
        except Exception:
            d = None
        typ = (d or {}).get('__typename')
        if m['http_status'] != '200' or not d or typ != 'Tweet' or d.get('id_str') != pid:
            res.update(
                embed_exists='inaccessible',
                embed_typename=typ or '',
                embed_author='',
                embed_parent='',
                embed_text_original='',
                embed_text_normalized='',
                expected_text_normalized='',
                embed_note_tweet_present='unknown',
                author_match='unverified',
                parent_match='unverified',
                text_outcome='unknown',
                comparison_rule_matched='',
                embed_note=(
                    f"http {m['http_status']}; bytes {m['body_bytes']}; "
                    f"typename {typ}; id_str {(d or {}).get('id_str')}"
                ),
            )
            res['embed_channel_status'] = 'Inaccessible'
            results.append(res)
            disc.append({
                'required_post_id': pid,
                'embed_channel_status': 'Inaccessible',
                'note': res['embed_note'],
                'capture': res['embed_capture_id'],
            })
            continue

        res['embed_exists'] = 'yes'
        res['embed_typename'] = typ
        sn = d['user']['screen_name']
        res['embed_author'] = sn
        if sn == r['expected_author']:
            res['author_match'] = 'confirmed'
        elif sn.lower() == r['expected_author'].lower():
            res['author_match'] = 'confirmed'  # case-insensitive, same as prior pass
            res['author_match_note'] = f'case differs: expected={r["expected_author"]!r} embed={sn!r}'
        else:
            res['author_match'] = 'contradiction'

        par = d.get('in_reply_to_status_id_str') or ''
        res['embed_parent'] = par
        ep = r['expected_parent_id']
        if par == ep:
            res['parent_match'] = 'confirmed' if ep else 'confirmed_no_parent'
        else:
            res['parent_match'] = 'contradiction'

        t = d.get('text', '')
        res['embed_text_original'] = t  # byte-exact embed text; expected text is not altered
        dtr = d.get('display_text_range') or [0, len(t)]
        ents = d.get('entities', {}) or {}
        note = 'note_tweet' in d
        note_obj = d.get('note_tweet') or {}
        note_has_text = bool(note and note_obj.get('text'))
        res['embed_note_tweet_present'] = 'yes' if note else 'no'
        res['embed_note_tweet_text_returned'] = 'yes' if note_has_text else 'no'
        quoted_id = d['quoted_tweet'].get('id_str') if 'quoted_tweet' in d else None
        res['embed_quoted_tweet_id'] = quoted_id or ''

        tm, rule, how, N_exp, embed_norm = compare_text(
            exp, t, dtr, ents, note, note_has_text, quoted_id
        )
        res['expected_text_normalized'] = N_exp
        res['embed_text_normalized'] = embed_norm
        res['text_outcome'] = tm
        res['comparison_rule_matched'] = rule
        res['embed_text_match_basis'] = how
        res['embed_media_count'] = str(len(d.get('mediaDetails', []) or []))
        edits = (d.get('edit_control') or {}).get('edit_tweet_ids') or []
        res['embed_edit_ids'] = ';'.join(edits)
        res['embed_isEdited'] = str(d.get('isEdited'))

        st = embed_channel_status(res['embed_exists'], res['author_match'], res['parent_match'], tm)
        res['embed_channel_status'] = st

        if st in ('Contradiction', 'Inaccessible'):
            disc.append({
                'required_post_id': pid,
                'embed_channel_status': st,
                'author': f"expected={r['expected_author']} embed={res.get('embed_author','')} ({res.get('author_match')})",
                'parent': f"expected={ep or '(none)'} embed={par or '(none)'} ({res.get('parent_match')})",
                'text': f"{tm} {how}",
                'capture': res['embed_capture_id'],
                'note': res.get('embed_note', ''),
            })
        results.append(res)

    fieldnames = [
        'required_post_id',
        'embed_capture_id',
        'embed_capture_utc',
        'embed_capture_pt',
        'embed_http_status',
        'embed_body_sha256',
        'embed_exists',
        'embed_typename',
        'embed_author',
        'author_match',
        'embed_parent',
        'parent_match',
        'embed_text_original',
        'embed_text_normalized',
        'expected_text_normalized',
        'embed_note_tweet_present',
        'embed_note_tweet_text_returned',
        'comparison_rule_matched',
        'text_outcome',
        'embed_text_match_basis',
        'embed_channel_status',
        'embed_media_count',
        'embed_quoted_tweet_id',
        'embed_edit_ids',
        'embed_isEdited',
        'embed_note',
        'author_match_note',
    ]

    # jsonl
    jsonl_path = B / 'embed_results.jsonl'
    with open(jsonl_path, 'w', encoding='utf-8') as f:
        for res in results:
            f.write(json.dumps(res, ensure_ascii=False) + '\n')

    # csv (original and normalized text in separate columns; expected verbatim stays in the ledger only)
    csv_path = B / 'embed_results.csv'
    with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        w.writeheader()
        w.writerows(results)

    disc_path = B / 'embed_discrepancies.csv'
    if disc:
        with open(disc_path, 'w', newline='', encoding='utf-8-sig') as f:
            dw = csv.DictWriter(f, fieldnames=list(disc[0].keys()))
            dw.writeheader()
            dw.writerows(disc)
    else:
        with open(disc_path, 'w', newline='', encoding='utf-8-sig') as f:
            dw = csv.DictWriter(f, fieldnames=[
                'required_post_id', 'embed_channel_status', 'author', 'parent',
                'text', 'capture', 'note',
            ])
            dw.writeheader()

    # ledger must be unchanged
    ledger_sha_after = hashlib.sha256(ledger_path.read_bytes()).hexdigest()
    if ledger_sha_after != ledger_sha_before:
        raise SystemExit('original_ledger.csv was modified; abort')

    from collections import Counter
    counts = Counter(r['embed_channel_status'] for r in results)
    text_counts = Counter(r.get('text_outcome') for r in results)
    author_counts = Counter(r.get('author_match') for r in results)
    parent_counts = Counter(r.get('parent_match') for r in results)
    note_counts = Counter(r.get('embed_note_tweet_present') for r in results)
    print('embed_channel_status', dict(counts))
    print('text_outcome', dict(text_counts))
    print('author_match', dict(author_counts))
    print('parent_match', dict(parent_counts))
    print('note_tweet_present', dict(note_counts))
    print('discrepancies', len(disc))
    print('wrote', jsonl_path, csv_path, disc_path)
    print('original_ledger.csv unchanged', ledger_sha_after)


if __name__ == '__main__':
    main()
