#!/usr/bin/env python3
import json,csv,re,html,unicodedata
B='/workspace/grok-verify'
P=json.load(open(f'{B}/browser/parsed_reports.json'))
L={r['post_id']:r for r in csv.DictReader(open(f'{B}/original_ledger.csv',encoding='utf-8-sig'))}
E={json.loads(l)['post_id']:json.loads(l) for l in open(f'{B}/embed_results.jsonl')}
def ws(s): return re.sub(r'\s+',' ',s).strip()
QUOTE={'\u2019':"'",'\u2018':"'",'\u201c':'"','\u201d':'"'}
def nq(s): return ''.join(QUOTE.get(c,c) for c in s)
def norm(s): return ws(unicodedata.normalize('NFC',html.unescape(s)))
out={}
for pid,r in P.items():
    meta=r['meta']; led=L[pid]
    m=re.search(r'https://x\.com/([^/]+)/status/',meta); handle=m.group(1)
    pm=re.search(r'parent (\d{15,}|null)',meta); par=pm.group(1) if pm else None
    par='' if par=='null' else par
    text=(r['text'] or '').replace('\\n','\n')
    title=r['title']; tt=None; trunc='truncated' in meta.lower() or 'truncated' in ' '.join(r['extra']).lower()
    if title:
        mm=re.match(r'^.* on X: "(.*)" / X$',title,re.S); tt=mm.group(1) if mm else None
    exp=led['expected_text']
    d={'post_id':pid,'browser_handle':handle,'browser_parent_id':par,'browser_text':text,'browser_title_text':tt or '','browser_title_truncated':'yes' if (title is None or trunc) else 'no',
       'browser_media':re.search(r'media ([^|]*)',meta).group(1).strip() if re.search(r'media ([^|]*)',meta) else '',
       'browser_capture_window_pt':{'batch1_report.md':'2026-12-02 00:20-00:30','batch2_report.md':'2026-12-02 00:21-00:35','batch3_report.md':'2026-12-02 00:23-00:40'}[r['batch']],
       'browser_screenshot':f'browser/screenshots/{pid}.png','browser_batch':r['batch']}
    d['browser_author_match']='confirmed' if handle==led['expected_handle'] else 'contradiction'
    ep=led['expected_parent_id']
    if par==ep: d['browser_parent_match']='confirmed' if ep else 'confirmed_no_parent_shown'
    else: d['browser_parent_match']='contradiction'
    # title text from report meta (batch 1 gives it inline)
    tm_=re.search(r'title (prefix )?"([^"]*)"',meta)
    title_prefix_only=False
    if tm_:
        if tm_.group(1): title_prefix_only=True; d['browser_title_prefix']=tm_.group(2)
        else: tt=tm_.group(2)
    d['browser_title_text']=tt or ''
    d['browser_title_status']=('full' if (tt is not None and not trunc) else ('prefix_only_as_relayed' if title_prefix_only else ('truncated_by_X' if trunc else 'not_recorded')))
    d['browser_title_truncated']='yes' if d['browser_title_status']!='full' else 'no'
    exp_m=re.match(r'^((?:@\w+\s+)*)(.*)$',exp,re.S); M=norm(exp_m.group(1)); R=exp_m.group(2)
    TCO=re.compile(r'\s*https://t\.co/\w+\s*$')
    body=text
    nobody = body.startswith('(no text')
    if nobody: body=''
    def eq(x,y): return nq(norm(x))==nq(norm(y))
    tm=None; basis=''; mention='not_applicable_expected_has_no_leading_mentions' if not M else 'not_browser_verified'
    if text==exp: tm,basis='exact','raw equality of browser body text with expected_text'; mention='n/a (expected has no leading mentions)' if not M else 'present in body'
    else:
        # candidates: expected with/without trailing t.co media link
        Rn=TCO.sub('',R); en=TCO.sub('',exp); had_tco=(Rn!=R)
        if d['browser_title_status']=='full' and eq(tt,en):
            tm='exact_normalized'; basis='page-title text equals expected_text'+(' minus trailing t.co (N8)' if had_tco else '')+'; title carries leading @mentions (N5); body text '+('(none; GIF only)' if nobody else 'omits them')
            if not nobody and not (eq(body,Rn) or nq(norm(en)).endswith(nq(norm(body)))): tm=None
            mention='confirmed_from_full_page_title'
            if tm is None: mention='not_browser_verified'
        if tm is None and eq(body,Rn):
            tm='exact_normalized'; basis='browser body equals expected after '+('removing leading @mentions (N5)' if M else 'whitespace/quote folding')+(' and trailing t.co (N8)' if had_tco else '')
            if M:
                pref=d.get('browser_title_prefix'); 
                if tt is not None and d['browser_title_status']=='full' and eq(tt,M+' '+body): mention='confirmed_from_full_page_title'
                elif pref is not None and eq(pref,M): mention='confirmed_from_title_prefix_as_relayed'
                elif tt is not None and tt.startswith(M[:10]) and eq(tt[:len(M)],M): mention='confirmed_from_title_start'
                else: mention='not_browser_verified'
        elif nobody and eq(tt or '',en): tm='exact_normalized'; basis='GIF-only; title equals expected minus t.co (N8)'
    if tm is None:
        ne=nq(norm(R)); nb=nq(norm(body))
        if nb and ne.startswith(nb): tm,basis='partial','browser body is prefix of expected'
        else: tm,basis='mismatch','no rule matched'
    d['mention_prefix_check']=mention
    d['browser_text_match']=tm; d['browser_text_basis']=basis
    out[pid]=d
json.dump(out,open(f'{B}/browser_results.json','w'),ensure_ascii=False,indent=1)
for pid,d in out.items():
    led=L[pid]; print(pid,d['mention_prefix_check'],d['browser_title_status'],d['browser_author_match'],d['browser_parent_match'],d['browser_text_match'],'|',d['browser_text_basis'],'| trunc',d['browser_title_truncated'],'| emb',E[pid]['embed_text_match'])
