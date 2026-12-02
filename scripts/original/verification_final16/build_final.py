#!/usr/bin/env python3
"""Build the final 16-record verification ledger, agreement table, and
discrepancies file. Never modifies original_ledger.csv. Columns 1-10 of the
new ledger are copied value-for-value from the original and re-checked after write.
"""
import csv, json, hashlib
from pathlib import Path

B = Path('/workspace/grok-final16')
ORIG_SHA = 'a30f9bfe4eb8db6b721d1a11c5951627975e44245539165c096370f3f68e06fa'
ORIG_COLS = [
    'required_post_id', 'lookup_url', 'expected_author', 'expected_text_verbatim',
    'expected_parent_id', 'expected_created_at', 'expected_capture_time',
    'expected_capture_completeness', 'expected_record_status', 'existing_verification_status',
]
VERIF_COLS = [
    'verification_status', 'observed_author', 'observed_text_verbatim', 'observed_parent_id',
    'author_match', 'full_text_match', 'parent_match', 'verification_method',
    'verification_capture_time', 'raw_capture_path', 'notes',
]
ADDED_COLS = [
    'observed_text_source',
    'full_text_confirmed_for_featured_evidence',
    'embed_capture_id', 'embed_capture_utc', 'embed_capture_pt', 'embed_http_status',
    'embed_body_sha256', 'embed_author', 'embed_parent', 'embed_text_original',
    'embed_note_tweet_present', 'embed_comparison_rule_matched', 'embed_text_outcome',
    'embed_author_match', 'embed_parent_match', 'embed_channel_status',
    'browser_capture_utc', 'browser_capture_pt', 'browser_screenshot_retake_utc',
    'browser_author', 'browser_parent_id', 'browser_parent_author',
    'browser_body_text', 'browser_title_text', 'browser_title_status',
    'browser_text_match', 'browser_comparison_rule', 'browser_text_basis',
    'browser_text_source', 'browser_mention_prefix_check', 'browser_channel_status',
    'browser_show_more_state', 'browser_screenshot_path', 'browser_screenshot_sha256',
    'browser_report_file', 'browser_report_sha256',
    'embed_browser_author_agree', 'embed_browser_parent_agree', 'embed_browser_text_agree',
]


def combine(e, b):
    """Final status per methodology_note.txt item 4 / requirement 4."""
    if e['embed_channel_status'] == 'Contradiction' or b['browser_channel_status'] == 'Contradiction':
        return 'Contradiction'
    if e.get('embed_exists') != 'yes' and b.get('browser_author') is None:
        return 'Inaccessible'
    author_ok = e['author_match'] == 'confirmed' and b['browser_author_match'] == 'confirmed'
    parent_ok = e['parent_match'] in ('confirmed', 'confirmed_no_parent') and b['browser_parent_match'] in (
        'confirmed', 'confirmed_no_parent_shown'
    )
    if not author_ok or not parent_ok:
        # should not happen if no contradiction already
        return 'Partial confirmation'
    embed_exact = e['text_outcome'] == 'exact' and e['embed_channel_status'] == 'Exact confirmation'
    brow_exact = b['browser_text_match'] == 'exact' and b['browser_channel_status'] == 'Exact confirmation'
    embed_norm = e['text_outcome'] in ('exact_normalized',) and e['embed_channel_status'] == 'Normalized confirmation'
    brow_norm = b['browser_text_match'] in ('exact_normalized',) and b['browser_channel_status'] == 'Normalized confirmation'
    if embed_exact or brow_exact:
        return 'Exact confirmation'
    if embed_norm or brow_norm:
        return 'Normalized confirmation'
    return 'Partial confirmation'


def text_agree(e, b):
    embed_complete_exact = e['text_outcome'] == 'exact'
    brow_complete_exact = b['browser_text_match'] == 'exact'
    if embed_complete_exact and brow_complete_exact:
        return 'agree (both exact)'
    if e['text_outcome'] == 'partial_prefix' and brow_complete_exact:
        return 'consistent (embed truncated prefix; browser full text exact)'
    if embed_complete_exact and b['browser_text_match'] in ('exact', 'exact_normalized'):
        return 'agree (both complete)'
    return 'DISAGREE/other'


def main():
    ledger_path = B / 'original_ledger.csv'
    raw = ledger_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ORIG_SHA:
        raise SystemExit('original_ledger.csv sha256 mismatch')
    orig = list(csv.DictReader(open(ledger_path, encoding='utf-8-sig')))
    assert list(orig[0].keys())[:10] == ORIG_COLS
    # verification columns in the original must still be empty
    for r in orig:
        for c in VERIF_COLS:
            if r.get(c):
                raise SystemExit(f'original verification column not empty: {r["required_post_id"]} {c}')

    EMB = {json.loads(l)['required_post_id']: json.loads(l) for l in open(B / 'embed_results.jsonl')}
    # re-read safely
    EMB = {}
    for l in open(B / 'embed_results.jsonl'):
        d = json.loads(l)
        EMB[d['required_post_id']] = d
    BR = {d['required_post_id']: d for d in json.load(open(B / 'browser_results.json'))}

    rows = []
    agree = []
    disc = []
    for o in orig:
        pid = o['required_post_id']
        e, b = EMB[pid], BR[pid]
        r = {c: o[c] for c in ORIG_COLS}
        st = combine(e, b)
        # observed complete text: prefer the complete exact source
        if b['browser_text_match'] == 'exact':
            observed_text = b['browser_complete_text']
            text_source = b['browser_text_source']
            full_tm = 'exact'
        elif e['text_outcome'] == 'exact':
            observed_text = e['embed_text_original']
            text_source = 'embed'
            full_tm = 'exact'
        elif b['browser_text_match'] == 'exact_normalized':
            observed_text = b['browser_complete_text']
            text_source = b['browser_text_source']
            full_tm = 'normalized'
        else:
            observed_text = e.get('embed_text_original', '')
            text_source = 'embed'
            full_tm = 'partial'
        if observed_text != o['expected_text_verbatim'] and st == 'Exact confirmation':
            raise SystemExit(f'observed text != expected for exact record {pid}')

        featured = 'yes' if st in ('Exact confirmation', 'Normalized confirmation') else 'no'
        author_match = 'confirmed' if e['author_match'] == 'confirmed' and b['browser_author_match'] == 'confirmed' else (
            'contradiction' if 'contradiction' in (e['author_match'], b['browser_author_match']) else 'unverified'
        )
        parent_match = 'confirmed' if e['parent_match'] in ('confirmed', 'confirmed_no_parent') and b['browser_parent_match'] in (
            'confirmed', 'confirmed_no_parent_shown'
        ) else (
            'contradiction' if 'contradiction' in (e['parent_match'], b['browser_parent_match']) else 'unverified'
        )
        # observed author/parent: both channels agree
        observed_author = b['browser_author'] if b['browser_author'] == e['embed_author'] else e['embed_author']
        observed_parent = b['browser_parent_id'] if b['browser_parent_id'] == e['embed_parent'] else e['embed_parent']

        cap_time = (
            f"embed {e['embed_capture_utc']} ({e['embed_capture_pt']}); "
            f"browser {b['browser_capture_utc']} ({b['browser_capture_pt']})"
        )
        if b.get('browser_screenshot_retake_utc'):
            cap_time += (
                f"; browser screenshot retaken {b['browser_screenshot_retake_utc']} "
                f"({b['browser_screenshot_retake_pt']})"
            )
        raw_path = (
            f"raw/{e['embed_capture_id']}_syndication_{pid}.body; "
            f"{b['browser_screenshot_path']}"
        )
        notes = (
            f"method=embed + logged-out browser; "
            f"embed capture {e['embed_capture_id']} at {e['embed_capture_utc']}; "
            f"browser {b['browser_capture_utc']}"
            f"{' (screenshot retaken ' + b['browser_screenshot_retake_utc'] + ')' if b.get('browser_screenshot_retake_utc') else ''}; "
            f"observed complete text source={text_source}; "
            f"embed text: {e.get('embed_text_match_basis')}; "
            f"browser text: {b['browser_text_basis']}; "
            f"show-more={b['browser_show_more_state']}; "
            f"title status={b['browser_title_status']}. "
            f"Limitations: both channels served by X; browser text relayed through an automated reader; "
            f"screenshots are primary visual evidence; logged-out view; leading mentions from page title where noted."
        )

        r['verification_status'] = st
        r['observed_author'] = observed_author
        r['observed_text_verbatim'] = observed_text
        r['observed_parent_id'] = observed_parent
        r['author_match'] = author_match
        r['full_text_match'] = full_tm
        r['parent_match'] = parent_match
        r['verification_method'] = 'embed + browser'
        r['verification_capture_time'] = cap_time
        r['raw_capture_path'] = raw_path
        r['notes'] = notes
        r['observed_text_source'] = text_source
        r['full_text_confirmed_for_featured_evidence'] = featured

        # embed_* 
        r['embed_capture_id'] = e['embed_capture_id']
        r['embed_capture_utc'] = e['embed_capture_utc']
        r['embed_capture_pt'] = e['embed_capture_pt']
        r['embed_http_status'] = e['embed_http_status']
        r['embed_body_sha256'] = e['embed_body_sha256']
        r['embed_author'] = e['embed_author']
        r['embed_parent'] = e['embed_parent']
        r['embed_text_original'] = e['embed_text_original']
        r['embed_note_tweet_present'] = e['embed_note_tweet_present']
        r['embed_comparison_rule_matched'] = e['comparison_rule_matched']
        r['embed_text_outcome'] = e['text_outcome']
        r['embed_author_match'] = e['author_match']
        r['embed_parent_match'] = e['parent_match']
        r['embed_channel_status'] = e['embed_channel_status']

        # browser_*
        for c in [
            'browser_capture_utc', 'browser_capture_pt', 'browser_screenshot_retake_utc',
            'browser_author', 'browser_parent_id', 'browser_parent_author',
            'browser_body_text', 'browser_title_text', 'browser_title_status',
            'browser_text_match', 'browser_comparison_rule', 'browser_text_basis',
            'browser_text_source', 'browser_mention_prefix_check', 'browser_channel_status',
            'browser_show_more_state', 'browser_screenshot_path', 'browser_screenshot_sha256',
            'browser_report_file', 'browser_report_sha256',
        ]:
            r[c] = b.get(c, '')

        aa = 'agree' if e['embed_author'] == b['browser_author'] else 'DISAGREE'
        pa = 'agree' if e['embed_parent'] == b['browser_parent_id'] else 'DISAGREE'
        ta = text_agree(e, b)
        r['embed_browser_author_agree'] = aa
        r['embed_browser_parent_agree'] = pa
        r['embed_browser_text_agree'] = ta

        agree.append({
            'required_post_id': pid,
            'author_embed': e['embed_author'],
            'author_browser': b['browser_author'],
            'author_agree': aa,
            'parent_embed': e['embed_parent'],
            'parent_browser': b['browser_parent_id'],
            'parent_agree': pa,
            'text_embed': e['text_outcome'],
            'text_embed_rule': e['comparison_rule_matched'],
            'text_browser': b['browser_text_match'],
            'text_browser_rule': b['browser_comparison_rule'],
            'text_browser_source': b['browser_text_source'],
            'text_agree': ta,
            'embed_channel_status': e['embed_channel_status'],
            'browser_channel_status': b['browser_channel_status'],
            'final_status': st,
        })
        if st == 'Contradiction' or e['embed_channel_status'] == 'Contradiction' or b['browser_channel_status'] == 'Contradiction':
            disc.append({
                'required_post_id': pid,
                'final_status': st,
                'embed_channel_status': e['embed_channel_status'],
                'browser_channel_status': b['browser_channel_status'],
                'author': f"expected={o['expected_author']} embed={e['embed_author']} browser={b['browser_author']}",
                'parent': f"expected={o['expected_parent_id']} embed={e['embed_parent']} browser={b['browser_parent_id']}",
                'text_embed': f"{e['text_outcome']} {e.get('embed_text_match_basis','')}",
                'text_browser': f"{b['browser_text_match']} {b['browser_text_basis']}",
            })
        rows.append(r)

    fields = ORIG_COLS + VERIF_COLS + ADDED_COLS
    out_path = B / 'verification_ledger.csv'
    with open(out_path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='raise')
        w.writeheader()
        w.writerows(rows)

    # verify columns 1-10 unchanged (value equality after round-trip)
    chk = list(csv.DictReader(open(out_path, encoding='utf-8-sig')))
    if len(chk) != 16:
        raise SystemExit(f'ledger row count {len(chk)}')
    for c, o in zip(chk, orig):
        for k in ORIG_COLS:
            if c[k] != o[k]:
                raise SystemExit(f'column {k} changed for {o["required_post_id"]!r}: {c[k]!r} vs {o[k]!r}')
    if hashlib.sha256(ledger_path.read_bytes()).hexdigest() != ORIG_SHA:
        raise SystemExit('original_ledger.csv was modified during build')

    with open(B / 'embed_vs_browser_agreement.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(agree[0].keys()))
        w.writeheader()
        w.writerows(agree)

    disc_fields = [
        'required_post_id', 'final_status', 'embed_channel_status', 'browser_channel_status',
        'author', 'parent', 'text_embed', 'text_browser',
    ]
    with open(B / 'confirmed_discrepancies.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=disc_fields)
        w.writeheader()
        if disc:
            w.writerows(disc)

    share_ledger = B / 'share' / 'verification_ledger_16.csv'
    share_ledger.write_bytes(out_path.read_bytes())

    from collections import Counter
    print('final', dict(Counter(r['verification_status'] for r in rows)))
    print('full_text_match', dict(Counter(r['full_text_match'] for r in rows)))
    print('featured', dict(Counter(r['full_text_confirmed_for_featured_evidence'] for r in rows)))
    print('source', dict(Counter(r['observed_text_source'] for r in rows)))
    print('agree author', dict(Counter(a['author_agree'] for a in agree)))
    print('agree parent', dict(Counter(a['parent_agree'] for a in agree)))
    print('agree text', dict(Counter(a['text_agree'] for a in agree)))
    print('disc', len(disc))
    print('ledger sha', hashlib.sha256(out_path.read_bytes()).hexdigest())
    print('cols 1-10 value-equal to original: yes')
    print('original_ledger.csv unchanged', ORIG_SHA)


if __name__ == '__main__':
    main()
