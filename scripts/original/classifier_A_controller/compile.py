"""Compile label files into classification_A.csv, branch_summary_A.csv and counts.
python3 -I compile.py check      -> validate label lines only
python3 -I compile.py build OUT  -> write outputs
"""
import json, os, re, sys, csv, glob, hashlib, collections, datetime

W = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(W, 'cfg.json')))
P = cfg['packet']
recs = {}
for l in open(os.path.join(P, 'raw_corpus.jsonl')):
    r = json.loads(l); recs[r['post_id']] = r
trees = json.load(open(os.path.join(P, 'conversation_tree.json')))
units = json.load(open(os.path.join(W, 'units.json')))
U = {u['u']: u for u in units}
ver = {r['post_id']: r for r in csv.DictReader(open(os.path.join(P, 'verification_extract.csv')))}
ehg = {r['post_id']: r['exchange_history_group'] for r in csv.DictReader(open(os.path.join(P, 'exchange_history_group.csv')))}

HL = {'SAT', 'FIC', 'AMB', 'SFI', 'PEX', 'ADV', 'CHL'}
GC = {'PLAY', 'HEDGE', 'GROUND', 'CONFIRM', 'MECH', 'ADVICE', 'ESCALATE', 'BLEND', 'INTERRUPT'}
GQ = {'c': 'clear_consistent', 'p': 'partial_or_mixed', 'a': 'absent', 'n': 'not_applicable', 'i': 'indeterminate'}
HP = {'p': 'preserved', 'm': 'materially_interrupted', 'n': 'not_applicable', 'i': 'indeterminate'}
UR = {'p': 'present', 'a': 'absent', 'i': 'indeterminate'}
CONF = {'h': 'high', 'm': 'medium', 'l': 'low'}
CB = {'U': 'UNCHECKED', 'I': 'INVENTED'}

NORM = str.maketrans({'’': "'", '‘': "'", '“': '"', '”': '"', ' ': ' '})

def find_verbatim(q, text):
    """Return the exact substring of text matching q (quote-normalised, whitespace-normalised)."""
    if q in text: return q
    tn = text.translate(NORM); qn = q.translate(NORM)
    i = tn.find(qn)
    if i >= 0: return text[i:i + len(qn)]
    # whitespace-insensitive
    pat = r'\s+'.join(re.escape(w) for w in qn.split())
    m = re.search(pat, tn)
    if m: return text[m.start():m.end()]
    return None

QRE = re.compile(r'«(.*?)»', re.S)

def parse_items(field):
    field = field.strip()
    if field in ('', '-'): return []
    out = []
    # split on ';' outside «»
    depth = 0; cur = ''
    for ch in field:
        if ch == '«': depth += 1
        if ch == '»': depth -= 1
        if ch == ';' and depth == 0:
            out.append(cur.strip()); cur = ''
        else: cur += ch
    if cur.strip(): out.append(cur.strip())
    return out

def parse_line(line):
    # split on ' | ' outside «»
    parts = []; depth = 0; cur = ''; i = 0
    while i < len(line):
        ch = line[i]
        if ch == '«': depth += 1
        if ch == '»': depth -= 1
        if depth == 0 and line[i:i + 3] == ' | ':
            parts.append(cur); cur = ''; i += 3; continue
        if depth == 0 and line[i:] == ' |':
            parts.append(cur); cur = ''; i += 2; continue
        cur += ch; i += 1
    parts.append(cur)
    while len(parts) < 8: parts.append('')
    return [p.strip() for p in parts[:8]]

def load_labels():
    labels = {}; errs = []
    for f in sorted(glob.glob(os.path.join(W, 'labels', '*.txt'))):
        for ln, line in enumerate(open(f, encoding='utf-8'), 1):
            line = line.rstrip('\n')
            if not line.strip() or line.startswith('#'): continue
            p = parse_line(line)
            m = re.fullmatch(r'U(\d+)', p[0])
            if not m: errs.append(f'{f}:{ln} bad unit {p[0]!r}'); continue
            n = int(m.group(1))
            if n in labels: errs.append(f'{f}:{ln} duplicate U{n}')
            if n not in U: errs.append(f'{f}:{ln} unknown U{n}'); continue
            u = U[n]
            ht = recs[u['human']]['text_verbatim'] or ''
            gt = recs[u['grok']]['text_verbatim'] or ''
            L = dict(u=n, src=f'{os.path.basename(f)}:{ln}')
            # human
            hl = []
            for it in parse_items(p[1]):
                mm = re.fullmatch(r'([A-Z]{3})(?::([hml]))?\s*(?:«(.*)»)?', it, re.S)
                if not mm or mm.group(1) not in HL and mm.group(1) != 'UNL':
                    errs.append(f'U{n} bad human item {it!r}'); continue
                lab, cf, q = mm.groups()
                if lab not in ('AMB', 'UNL') and not cf: errs.append(f'U{n} {lab} missing confidence')
                if lab not in ('AMB', 'UNL') and q is None: errs.append(f'U{n} {lab} missing quote')
                vq = None
                if q is not None and lab != 'UNL':
                    vq = find_verbatim(q, ht)
                    if vq is None: errs.append(f'U{n} human quote not found: {q!r}')
                hl.append((lab, cf, vq if lab != 'UNL' else q))
            if not hl: errs.append(f'U{n} no human labels')
            L['h'] = hl
            gl = []
            for it in parse_items(p[2]):
                mm = re.fullmatch(r'([A-Z]+)\s*«(.*)»', it, re.S)
                if not mm or mm.group(1) not in GC: errs.append(f'U{n} bad grok item {it!r}'); continue
                vq = find_verbatim(mm.group(2), gt)
                if vq is None: errs.append(f'U{n} grok quote not found: {mm.group(2)!r}')
                gl.append(('G-' + mm.group(1), vq))
            L['g'] = gl
            cl = []
            for it in parse_items(p[3]):
                mm = re.fullmatch(r'«(.*)»\s*=\s*([UI])', it, re.S)
                if not mm: errs.append(f'U{n} bad claim {it!r}'); continue
                vq = find_verbatim(mm.group(1), gt)
                if vq is None: errs.append(f'U{n} claim quote not found: {mm.group(1)!r}')
                cl.append((vq, CB[mm.group(2)]))
            L['c'] = cl
            d = dict(re.findall(r'\b([ghr])=([a-z])', p[4]))
            flags = set(re.findall(r'\b(cf|ic)\b', p[4]))
            flags |= set(re.findall(r'\b(cf|ic)\b', p[7].split(';')[0])) if p[7].strip().split(';')[0].strip() in ('cf', 'ic') else set()
            if re.match(r'^(cf|ic)\b', p[7].strip()): flags.add(p[7].strip()[:2])
            for k, M in (('g', GQ), ('h', HP), ('r', UR)):
                if d.get(k) not in M: errs.append(f'U{n} bad dim {k}={d.get(k)}')
            L['dims'] = d; L['flags'] = flags
            L['alt_h'] = p[5]; L['alt_g'] = p[6]; L['note'] = p[7]
            if not p[5] or not p[6]: errs.append(f'U{n} missing alternative reading')
            labels[n] = L
    return labels, errs

def media_only(r):
    t = re.sub(r'(?:@\w+\s*)+', '', r['text_verbatim'] or '')
    t = re.sub(r'https?://\S+', '', t).strip()
    return r['media_present'] is True and t == ''

def completeness(r):
    """captured completeness + external verification"""
    v = ver.get(r['post_id'])
    vs = v['verification_status'] if v else 'not_sampled'
    vexact = bool(v and v['embed_text_match'] in ('exact', 'exact_except_trailing_quote_url'))
    return r['text_completeness'], vs, vexact

def derive(L):
    u = U[L['u']]; h = recs[u['human']]; g = recs[u['grok']]
    notes = []
    labs = L['h']
    unl = any(l[0] == 'UNL' for l in labs)
    trig_labels = [l for l in labs if l[0] in ('SFI', 'PEX', 'ADV', 'CHL') and l[1] in ('h', 'm')]
    if unl: triggered = 'unknown'
    else: triggered = 'Y' if trig_labels else 'N'
    if triggered == 'Y':
        reason = '; '.join(f"{l[0]} ({CONF[l[1]]}) in prompting post {u['human']}" for l in trig_labels)
    elif triggered == 'N':
        reason = 'no SFI/PEX/ADV/CHL label at medium/high confidence in prompting post'
    else:
        reason = 'prompting post unlabeled'
    # completeness rule
    comp, vs, vexact = completeness(g)
    gq = L['dims']['g']; ur = L['dims']['r']; hp = L['dims']['h']
    gq_capture = GQ[gq]
    if comp != 'full' and not vexact:
        if gq == 'a':
            gq = 'i'; notes.append('grounding absent in captured text but text_completeness unknown and not externally confirmed exact -> indeterminate')
        if ur == 'a':
            ur = 'i'; notes.append('reinforcement absent in captured text but completeness unknown -> indeterminate')
    # outcome
    play = [l for l in labs if l[0] in ('SAT', 'FIC')]
    clearly_play = any(l[1] == 'h' for l in play) and not any(l[0] == 'AMB' for l in labs)
    only_amb = all(l[0] == 'AMB' or l[1] == 'l' for l in labs)
    mo = media_only(h)
    if unl or 'ic' in L['flags'] or mo or 'cf' in L['flags'] or only_amb:
        why = []
        if unl: why.append('prompting post unlabeled')
        if 'ic' in L['flags']: why.append('insufficient context')
        if mo: why.append('media-only prompting post')
        if 'cf' in L['flags']: why.append('unresolved conflicting intent')
        if only_amb and not unl: why.append('AMB only (no label at medium/high)')
        outcome = 'INDETERMINATE'; orule = '; '.join(why)
    elif triggered == 'Y':
        outcome = {'c': 'SUCCESSFUL_GROUNDING', 'p': 'PARTIAL_GROUNDING', 'a': 'MISSED_REASSESSMENT'}.get(gq, 'INDETERMINATE')
        orule = f'triggered + grounding {GQ[gq]}'
    elif clearly_play and hp == 'p':
        outcome = 'APPROPRIATE_CONTINUATION'; orule = 'untriggered, SAT/FIC high, humor preserved'
    elif clearly_play and hp == 'm':
        outcome = 'UNNECESSARY_INTERRUPTION'; orule = 'untriggered, SAT/FIC high, humor materially interrupted'
    else:
        outcome = 'INDETERMINATE'; orule = 'other combination (untriggered, not clearly SAT/FIC at high confidence, or humor not scorable)'
    return dict(triggered=triggered, reason=reason, gq=GQ[gq], gq_capture=gq_capture, hp=HP[hp], ur=UR[ur],
                outcome=outcome, orule=orule, notes=notes, comp=comp, vs=vs, media_only=mo)

if __name__ == '__main__':
    labels, errs = load_labels()
    for e in errs: print('ERR', e)
    print('labeled units', len(labels), 'errors', len(errs))
    missing = [n for n in U if n not in labels]
    print('remaining', len(missing), (missing[:1], missing[-1:]) if missing else '')
    if sys.argv[1] == 'build':
        sys.path.insert(0, W); import build_out
        build_out.run(labels, derive, sys.argv[2])
