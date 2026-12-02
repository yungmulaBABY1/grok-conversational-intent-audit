#!/usr/bin/env python3
"""Parse the two browser reports, build the browser manifest, and compare
browser-channel author / parent / complete text against the 16-record ledger.

Never modifies original_ledger.csv. Writes:
  browser_manifest.json, browser_manifest.jsonl
  browser/parsed_reports.json
  browser_results.json, browser_results.jsonl, browser_results.csv
"""
import csv, json, re, html, unicodedata, hashlib
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

B = Path('/workspace/grok-final16')
PT = ZoneInfo('America/Los_Angeles')
WS = re.compile(r'\s+')
QUOTE = {'\u2019': "'", '\u2018': "'", '\u201c': '"', '\u201d': '"'}


def utc_to_pt(utc_s):
    if not utc_s:
        return ''
    dt = datetime.fromisoformat(utc_s.replace('Z', '+00:00'))
    local = dt.astimezone(PT)
    return local.strftime(f'%Y-%m-%d %I:%M:%S %p PT')


def ws(s):
    return WS.sub(' ', s).strip()


def nq(s):
    return ''.join(QUOTE.get(c, c) for c in s)


def norm(s):
    return ws(unicodedata.normalize('NFC', html.unescape(s)))


def extract_title_text(title_line, truncated_flag):
    """Return (title_text, status). status is full | truncated_by_X | parse_fail | missing."""
    if not title_line:
        return '', 'missing'
    if truncated_flag:
        m = re.match(r'^.* on X: "(.*) / X$', title_line, re.S)
        text = m.group(1) if m else title_line
        if text.endswith('"') and not text.endswith('…"'):
            text = text[:-1]
        return text, 'truncated_by_X'
    m = re.match(r'^.* on X: "(.*)" / X$', title_line, re.S)
    if m:
        return m.group(1), 'full'
    return title_line, 'parse_fail'


def is_truncated_label(label):
    lab = label.lower()
    if 'not truncated' in lab:
        return False
    return 'truncated' in lab


def parse_report(path, batch_name):
    text = path.read_text(encoding='utf-8')
    parts = re.split(r'\n(?=# \d+ \d{19} \|)', text)
    recs = []
    for part in parts[1:]:
        # drop trailing batch-level Limitations from the last record
        # keep them out of body; they start at a line beginning with Limitations:
        lines = part.splitlines()
        # trim trailing Limitations block
        cut = len(lines)
        for i, ln in enumerate(lines):
            if ln.startswith('Limitations:'):
                cut = i
                break
        lines = lines[:cut]
        head = lines[0]
        m = re.match(
            r'# (\d+) (\d{19}) \| author @(\w+)(?: \(display name "([^"]+)"\))? \| '
            r'parent (\d+) \(@(\w+)\) \| (.*)$',
            head,
        )
        if not m:
            raise SystemExit(f'header parse failed: {head}')
        n, pid, author, disp, parent, parent_author, rest = m.groups()
        cap = None
        retake = None
        cm = re.search(r'(20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)', rest)
        cap = cm.group(1) if cm else None
        rm = re.search(r'screenshot retaken (\d{2}:\d{2}:\d{2}Z)', rest)
        if rm:
            retake = '2026-12-02T' + rm.group(1)
        sm = re.search(r'ss ([0-9a-f]{64})\.png', rest)
        ss = sm.group(1) if sm else None
        title_line = ''
        truncated = False
        body = ''
        extras = []
        i = 1
        while i < len(lines):
            ln = lines[i]
            if ln.startswith('TITLE'):
                label, _, remainder = ln.partition(':')
                truncated = is_truncated_label(label)
                title_line = remainder.strip()
            elif ln.startswith('TEXT:'):
                body = ln[5:].lstrip()
                i += 1
                while i < len(lines):
                    nxt = lines[i]
                    if nxt.startswith('(') and nxt.endswith(')'):
                        extras.append(nxt)
                        break
                    if nxt.startswith('#') or nxt.startswith('TITLE') or nxt.startswith('TEXT:'):
                        i -= 1
                        break
                    if nxt.strip() == '':
                        break
                    extras.append('CONTINUATION:' + nxt)
                    body += '\n' + nxt
                    i += 1
            elif ln.strip():
                extras.append(ln)
            i += 1
        # batch 2: literal \n sequences are line breaks (report transcription)
        if batch_name == 'batch2_report.md':
            body = body.replace('\\n', '\n')
        title_text, title_status = extract_title_text(title_line, truncated)
        recs.append({
            'n': int(n),
            'required_post_id': pid,
            'browser_author': author,
            'browser_display_name': disp or '',
            'browser_parent_id': parent,
            'browser_parent_author': parent_author,
            'browser_capture_utc': cap,
            'browser_capture_pt': utc_to_pt(cap),
            'browser_screenshot_retake_utc': retake or '',
            'browser_screenshot_retake_pt': utc_to_pt(retake) if retake else '',
            'report_asset_sha256': ss,
            'browser_title': title_line,
            'browser_title_text': title_text,
            'browser_title_status': title_status,
            'browser_body_text': body,
            'browser_show_more_state': 'none_on_focused_post',
            'browser_batch': batch_name,
            'extras': extras,
        })
    return recs


def compare_one(rec, led):
    exp = led['expected_text_verbatim']
    body = rec['browser_body_text']
    tt = rec['browser_title_text']
    tstatus = rec['browser_title_status']
    d = dict(rec)
    # author: handle, case-sensitive then case-insensitive (same as embed)
    if rec['browser_author'] == led['expected_author']:
        d['browser_author_match'] = 'confirmed'
    elif rec['browser_author'].lower() == led['expected_author'].lower():
        d['browser_author_match'] = 'confirmed'
        d['browser_author_match_note'] = (
            f"case differs: expected={led['expected_author']!r} browser={rec['browser_author']!r}"
        )
    else:
        d['browser_author_match'] = 'contradiction'
    ep = led['expected_parent_id']
    par = rec['browser_parent_id']
    if par == ep:
        d['browser_parent_match'] = 'confirmed' if ep else 'confirmed_no_parent_shown'
    else:
        d['browser_parent_match'] = 'contradiction'

    exp_m = re.match(r'^((?:@\w+\s+)*)(.*)$', exp, re.S)
    mentions = exp_m.group(1) if exp_m else ''
    remainder = exp_m.group(2) if exp_m else exp
    mention = 'not_applicable_expected_has_no_leading_mentions' if not mentions.strip() else 'not_browser_verified'

    tm = None
    rule = ''
    basis = ''
    source = ''

    # B1 exact — raw body equality, no normalization
    if body == exp:
        tm, rule, basis = 'exact', 'B1 exact', 'raw equality of browser body text with expected_text_verbatim'
        source = 'browser body'
        mention = 'n/a (expected has no leading mentions)' if not mentions.strip() else 'present in body'
    # N5: untruncated title text equals expected exactly (raw)
    elif tstatus == 'full' and tt == exp:
        tm, rule = 'exact', 'N5 leading mentions via full untruncated title'
        source = 'browser title'
        mention = 'confirmed_from_full_page_title'
        if body == remainder:
            basis = (
                'untruncated page-title text equals expected_text_verbatim exactly; '
                'logged-out body equals expected minus the leading @mention prefix'
            )
        elif exp.endswith(body):
            basis = (
                'untruncated page-title text equals expected_text_verbatim exactly; '
                'logged-out body is a suffix of that title text (inline leading mention retained in the body; '
                'existing N5 suffix clause)'
            )
        else:
            basis = (
                'untruncated page-title text equals expected_text_verbatim exactly; '
                'logged-out body omits leading @mentions and is not a case-sensitive suffix of the title '
                '(see addendum observation for this record)'
            )

    # Fallbacks (B2, N7, N5 after normalization) — should not decide any of the 16
    if tm is None:
        if tstatus == 'full' and nq(norm(tt)) == nq(norm(exp)):
            tm = 'exact_normalized'
            rule = 'N5 + B2/N7 (title)'
            basis = 'untruncated title equals expected after whitespace/NFC/HTML/quote folding'
            source = 'browser title'
            mention = 'confirmed_from_full_page_title'
        elif nq(norm(body)) == nq(norm(exp)):
            tm = 'exact_normalized'
            rule = 'B2/N7'
            basis = 'browser body equals expected after whitespace/NFC/HTML/quote folding'
            source = 'browser body'
        elif mentions.strip() and nq(norm(body)) == nq(norm(remainder)):
            tm = 'exact_normalized'
            rule = 'N5 + B2 (body remainder)'
            basis = 'browser body equals expected after removing leading @mentions and whitespace/quote folding'
            source = 'browser body'
            if tstatus == 'full' and tt == exp:
                mention = 'confirmed_from_full_page_title'
            else:
                mention = 'not_browser_verified'
        else:
            ne, nb = nq(norm(exp)), nq(norm(body))
            if nb and ne.startswith(nb):
                tm, rule, basis = 'partial', 'R3/B partial prefix', 'browser body is a prefix of expected'
                source = 'browser body'
            else:
                tm, rule, basis = 'mismatch', 'no rule matched', 'no rule matched'
                source = 'browser body'

    d['browser_text_match'] = tm
    d['browser_comparison_rule'] = rule
    d['browser_text_basis'] = basis
    d['browser_text_source'] = source
    d['browser_mention_prefix_check'] = mention
    # complete observed text for this channel
    if source == 'browser title':
        d['browser_complete_text'] = tt
    else:
        d['browser_complete_text'] = body

    # channel status
    if d['browser_author_match'] == 'contradiction' or d['browser_parent_match'] == 'contradiction' or tm == 'mismatch':
        d['browser_channel_status'] = 'Contradiction'
    elif tm == 'exact':
        d['browser_channel_status'] = 'Exact confirmation'
    elif tm in ('exact_normalized',):
        d['browser_channel_status'] = 'Normalized confirmation'
    else:
        d['browser_channel_status'] = 'Partial confirmation'
    return d


def build_manifest(recs):
    items = []
    for name in ('batch1_report.md', 'batch2_report.md'):
        p = B / 'browser' / name
        raw = p.read_bytes()
        items.append({
            'file': f'browser/{name}',
            'kind': 'report',
            'sha256': hashlib.sha256(raw).hexdigest(),
            'bytes': len(raw),
        })
    report_sha = {it['file']: it['sha256'] for it in items}
    for rec in recs:
        pid = rec['required_post_id']
        p = B / 'browser' / 'screenshots' / f'{pid}.png'
        raw = p.read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        if rec.get('report_asset_sha256') and h != rec['report_asset_sha256']:
            raise SystemExit(f'screenshot hash != report asset hash for {pid}')
        items.append({
            'file': f'browser/screenshots/{pid}.png',
            'kind': 'screenshot',
            'required_post_id': pid,
            'sha256': h,
            'bytes': len(raw),
            'report_asset_sha256': rec.get('report_asset_sha256') or h,
            'report_file': f"browser/{rec['browser_batch']}",
        })
        rec['browser_screenshot_path'] = f'browser/screenshots/{pid}.png'
        rec['browser_screenshot_sha256'] = h
        rec['browser_report_file'] = f"browser/{rec['browser_batch']}"
        rec['browser_report_sha256'] = report_sha[f"browser/{rec['browser_batch']}"]
    man_path_jsonl = B / 'browser_manifest.jsonl'
    with open(man_path_jsonl, 'w', encoding='utf-8') as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + '\n')
    man_path_json = B / 'browser_manifest.json'
    man_path_json.write_text(json.dumps({'items': items, 'n_reports': 2, 'n_screenshots': 16}, indent=1) + '\n', encoding='utf-8')
    return items


def main():
    ledger_path = B / 'original_ledger.csv'
    ledger_sha = hashlib.sha256(ledger_path.read_bytes()).hexdigest()
    if ledger_sha != 'a30f9bfe4eb8db6b721d1a11c5951627975e44245539165c096370f3f68e06fa':
        raise SystemExit(f'original_ledger.csv changed: {ledger_sha}')
    rows = {r['required_post_id']: r for r in csv.DictReader(open(ledger_path, encoding='utf-8-sig'))}
    r1 = parse_report(B / 'browser' / 'batch1_report.md', 'batch1_report.md')
    r2 = parse_report(B / 'browser' / 'batch2_report.md', 'batch2_report.md')
    recs = r1 + r2
    if len(recs) != 16 or {r['required_post_id'] for r in recs} != set(rows):
        raise SystemExit(f'parsed {len(recs)} records, ids mismatch ledger')
    # parse in ledger order later; keep report order in parsed_reports
    (B / 'browser' / 'parsed_reports.json').write_text(
        json.dumps(recs, ensure_ascii=False, indent=1) + '\n', encoding='utf-8'
    )
    build_manifest(recs)
    out = []
    for rec in recs:
        d = compare_one(rec, rows[rec['required_post_id']])
        # extras not needed in tabular results
        d = {k: v for k, v in d.items() if k != 'extras'}
        out.append(d)
    # write in ledger order
    order = list(rows)
    by_id = {d['required_post_id']: d for d in out}
    ordered = [by_id[pid] for pid in order]
    (B / 'browser_results.json').write_text(json.dumps(ordered, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    with open(B / 'browser_results.jsonl', 'w', encoding='utf-8') as f:
        for d in ordered:
            f.write(json.dumps(d, ensure_ascii=False) + '\n')
    fields = [
        'required_post_id', 'n', 'browser_author', 'browser_display_name',
        'browser_author_match', 'browser_parent_id', 'browser_parent_author', 'browser_parent_match',
        'browser_body_text', 'browser_title_text', 'browser_title_status', 'browser_complete_text',
        'browser_text_match', 'browser_comparison_rule', 'browser_text_basis', 'browser_text_source',
        'browser_mention_prefix_check', 'browser_channel_status',
        'browser_capture_utc', 'browser_capture_pt',
        'browser_screenshot_retake_utc', 'browser_screenshot_retake_pt',
        'browser_show_more_state', 'browser_screenshot_path', 'browser_screenshot_sha256',
        'browser_report_file', 'browser_report_sha256', 'browser_batch', 'browser_title',
    ]
    with open(B / 'browser_results.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(ordered)
    # ledger still unchanged
    if hashlib.sha256(ledger_path.read_bytes()).hexdigest() != ledger_sha:
        raise SystemExit('original_ledger.csv was modified')
    from collections import Counter
    print('parsed', len(ordered))
    print('title_status', dict(Counter(d['browser_title_status'] for d in ordered)))
    print('text_match', dict(Counter(d['browser_text_match'] for d in ordered)))
    print('rule', dict(Counter(d['browser_comparison_rule'] for d in ordered)))
    print('source', dict(Counter(d['browser_text_source'] for d in ordered)))
    print('mention', dict(Counter(d['browser_mention_prefix_check'] for d in ordered)))
    print('author', dict(Counter(d['browser_author_match'] for d in ordered)))
    print('parent', dict(Counter(d['browser_parent_match'] for d in ordered)))
    print('status', dict(Counter(d['browser_channel_status'] for d in ordered)))
    for d in ordered:
        print(f"  {d['required_post_id']} {d['browser_channel_status']:24} {d['browser_text_match']:8} {d['browser_comparison_rule'][:50]:50} src={d['browser_text_source']}")


if __name__ == '__main__':
    main()
