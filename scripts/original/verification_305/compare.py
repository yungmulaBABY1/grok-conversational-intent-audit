#!/usr/bin/env python3
"""Deterministic comparison of embed captures (phase=bulk, latest successful per post) vs ledger expected columns.
Never modifies original_ledger.csv. Writes verification_ledger_interim.csv, embed_results.jsonl, discrepancies.csv."""
import csv, json, html, unicodedata, re, os, random
B='/workspace/grok-verify'
rows=list(csv.DictReader(open(f'{B}/original_ledger.csv',encoding='utf-8-sig')))
orig_cols=list(rows[0].keys())
man=[json.loads(l) for l in open(f'{B}/raw_manifest.jsonl')]
cap={}
for m in man:
    if m['endpoint']=='syndication' and m['phase'] in ('bulk','retry'):
        cap[m['post_id']]=m   # last capture wins (retries after bulk)
WS=re.compile(r'\s+')
def norm(s):
    s=html.unescape(s)
    s=unicodedata.normalize('NFC',s)
    s=WS.sub(' ',s).strip()
    s=s.rstrip('…').rstrip()
    return s
def cp_slice(s,a,b): return s[a:b]
def strip_media_urls(text,ents):
    for m in ents.get('media',[]) or []:
        text=text.replace(m['url'],'')
    return text
def strip_leading_mentions(s):
    return re.sub(r'^(?:@\w+\s*)+','',s)
out=[];disc=[]
for r in rows:
    pid=r['post_id']; m=cap.get(pid); res={'post_id':pid}
    exp=r['expected_text']
    if not m:
        res.update(embed_exists='not_checked'); out.append((r,res)); continue
    res['embed_capture_id']=m['local_capture_id']; res['embed_capture_utc']=m['response_received_utc']
    res['embed_http_status']=m['http_status']; res['embed_body_sha256']=m['body_sha256']
    body=open(f"{B}/raw/{m['body_file']}",'rb').read()
    d=None
    try: d=json.loads(body) if body else None
    except Exception: d=None
    typ=(d or {}).get('__typename')
    if m['http_status']!='200' or not d or typ!='Tweet' or d.get('id_str')!=pid:
        res.update(embed_exists='inaccessible', embed_typename=typ or '', embed_author_match='unverified',
                   embed_text_match='unknown', embed_parent_match='unverified',
                   embed_note=f"http {m['http_status']}; bytes {m['body_bytes']}; typename {typ}; id_str {(d or {}).get('id_str')}")
        out.append((r,res)); continue
    res['embed_exists']='yes'; res['embed_typename']=typ
    sn=d['user']['screen_name']; res['embed_handle']=sn
    res['embed_author_match']='confirmed' if sn.lower()==r['expected_handle'].lower() else 'contradiction'
    par=d.get('in_reply_to_status_id_str') or ''
    res['embed_parent_id']=par
    ep=r['expected_parent_id']
    if par==ep: res['embed_parent_match']='confirmed' if ep else 'confirmed_no_parent'
    else: res['embed_parent_match']='contradiction'
    t=d.get('text',''); res['embed_text_original']=t
    dtr=d.get('display_text_range') or [0,len(t)]
    ents=d.get('entities',{}) or {}
    note='note_tweet' in d
    res['embed_note_tweet_present']='yes' if note else 'no'
    res['embed_note_tweet_text_returned']='yes' if (note and d['note_tweet'].get('text')) else 'no'
    edits=(d.get('edit_control') or {}).get('edit_tweet_ids') or []
    res['embed_edit_ids']=';'.join(edits); res['embed_isEdited']=str(d.get('isEdited'))
    body_t=cp_slice(t,dtr[0],dtr[1])
    vis_variants={'full_text':t,'display_range':body_t}
    N_exp=norm(exp)
    res['expected_text_normalized']=N_exp
    tm='mismatch'; how=''
    # exact raw
    for k,v in vis_variants.items():
        if v==exp: tm='exact'; how=f'raw equality ({k})'; break
    if tm!='exact':
        for k,v in vis_variants.items():
            nv=norm(strip_media_urls(v,ents))
            if nv==N_exp: tm='exact_normalized'; how=f'normalized equality ({k})'; break
    embed_trunc = note and not d['note_tweet'].get('text')
    TCO=re.compile(r'https://t\.co/\w+')
    if tm=='mismatch' and 'quoted_tweet' in d:
        # N6: embed text omits the trailing quote-permalink t.co present in expected text
        for k,v in vis_variants.items():
            nv=norm(strip_media_urls(v,ents)); m6=re.fullmatch(re.escape(nv)+r'\s*(https://t\.co/\w+)',N_exp) if nv else None
            mm=re.fullmatch(r'(.*?)\s*(https://t\.co/\w+)',N_exp,re.S)
            if mm and norm(TCO.sub('<tco>',v))==norm(TCO.sub('<tco>',mm.group(1))) :
                tm='exact_except_trailing_quote_url'; how=f'N6: embed {k} equals expected minus its final t.co URL; embed returns quoted_tweet id {d["quoted_tweet"].get("id_str")} instead of that URL; URL token itself not confirmed'; break
    if tm=='mismatch':
        for k,v in vis_variants.items():
            nv=norm(strip_media_urls(v,ents))
            if nv and N_exp.startswith(nv):
                tm='partial_prefix'; how=f'embed {k} (normalized, {len(nv)} chars) is a prefix of expected ({len(N_exp)} chars)'+('; embed text truncated (note_tweet id only, no note_tweet text)' if embed_trunc else ''); break
            if N_exp and nv.startswith(N_exp):
                tm='partial_expected_shorter'; how=f'expected (normalized, {len(N_exp)} chars) is a prefix of embed {k} ({len(nv)} chars)'; break
    if tm=='mismatch':
        # leading-mention-insensitive check (reported as normalized, documented rule N5)
        for k,v in vis_variants.items():
            nv=strip_leading_mentions(norm(strip_media_urls(v,ents))); ne=strip_leading_mentions(N_exp)
            if nv==ne: tm='exact_normalized'; how=f'normalized equality after leading-mention strip ({k})'; break
            if nv and ne.startswith(nv): tm='partial_prefix'; how=f'prefix after leading-mention strip ({k})'+('; embed truncated' if embed_trunc else ''); break
    if tm=='mismatch':
        # N4: t.co tokens replaced by placeholder (t.co wrappers can differ between text and note_tweet fields)
        for k,v in vis_variants.items():
            nv=norm(TCO.sub('<tco>',strip_media_urls(v,ents))); ne=norm(TCO.sub('<tco>',exp))
            if nv==ne: tm='exact_normalized_tco_placeholder'; how=f'N4: equal after t.co URLs replaced by placeholder ({k}); link tokens differ/not compared'; break
            if nv and ne.startswith(nv): tm='partial_prefix'; how=f'N4: embed {k} is a prefix of expected after t.co URLs replaced by placeholder; t.co tokens differ between embed and expected'+('; embed text truncated (note_tweet id only)' if embed_trunc else ''); break
    if tm.startswith('exact') and embed_trunc:
        # cannot be fully verified if embed indicates truncation
        tm='partial_prefix'; how+='; downgraded: embed indicates long-form note_tweet without returned text'
    res['embed_text_normalized']=norm(strip_media_urls(body_t,ents))
    res['embed_text_match']=tm; res['embed_text_match_basis']=how
    res['embed_media_count']=str(len(d.get('mediaDetails',[]) or []))
    out.append((r,res))
# combine
def status(res):
    if res.get('embed_exists')=='not_checked': return 'Not checked'
    if res['embed_exists']=='inaccessible': return 'Currently inaccessible'
    if 'contradiction' in (res['embed_author_match'],res['embed_parent_match']) or res['embed_text_match']=='mismatch':
        return 'Confirmed contradiction'
    if res['embed_text_match'] in ('exact','exact_normalized'): return 'Independently confirmed'
    if res['embed_text_match']=='mismatch': return 'Confirmed contradiction'
    return 'Partial confirmation'
mand={r['post_id'] for r in rows if 'mandatory' in r['sample_basis']}
nonmand=sorted(r['post_id'] for r in rows if 'mandatory' not in r['sample_basis'])
SEED=20261202
rnd=random.Random(SEED); rand10=sorted(rnd.sample(nonmand,10))
newcols=['embed_capture_id','embed_capture_utc','embed_http_status','embed_body_sha256','embed_exists','embed_typename','embed_handle',
 'embed_author_match','embed_parent_id','embed_parent_match','embed_text_match','embed_text_match_basis','embed_note_tweet_present',
 'embed_note_tweet_text_returned','embed_media_count','embed_edit_ids','embed_isEdited','embed_text_original','embed_text_normalized',
 'expected_text_normalized','embed_status','embed_note',
 'browser_required','browser_reason','browser_capture_utc','browser_exists','browser_author_match','browser_text_match','browser_parent_match','browser_status','browser_notes']
w=csv.DictWriter(open(f'{B}/verification_ledger_interim.csv','w',newline='',encoding='utf-8-sig'),fieldnames=orig_cols+newcols)
w.writeheader()
wl=[]; counts={}
for r,res in out:
    row=dict(r); pid=r['post_id']
    st=status(res); res['embed_status']=st; counts[st]=counts.get(st,0)+1
    reasons=[]
    if pid in mand: reasons.append('mandatory')
    if pid in rand10: reasons.append(f'random10(seed={SEED})')
    if st in ('Confirmed contradiction','Currently inaccessible','Not checked'): reasons.append('embed_discrepancy:'+st)
    res['browser_required']='yes' if reasons else 'no'; res['browser_reason']=';'.join(reasons)
    for c in newcols:
        if c.startswith('browser_') and c not in ('browser_required','browser_reason'): res[c]='pending' if reasons else 'not_selected'
    # original verification columns: combined result so far
    row['exists']={'yes':'yes','inaccessible':'currently_inaccessible','not_checked':'not_checked'}[res['embed_exists']]
    row['author_match']=res.get('embed_author_match','unverified')
    row['text_match']=res.get('embed_text_match','unknown')
    row['parent_match']=res.get('embed_parent_match','unverified')
    row['verification_status']=st+(' (embed; browser pending)' if reasons else ' (embed only)')
    row['notes']=f"method=X syndication embed endpoint; capture {res.get('embed_capture_id','-')} at {res.get('embed_capture_utc','-')}; text basis: {res.get('embed_text_match_basis','')}"+(f"; {res['embed_note']}" if res.get('embed_note') else '')
    for c in newcols: row[c]=res.get(c,'')
    w.writerow(row)
    with open(f'{B}/embed_results.jsonl','a') as f: f.write(json.dumps(res,ensure_ascii=False)+'\n')
    if reasons:
        wl.append({'post_id':pid,'browser_url':f'https://x.com/i/web/status/{pid}','selection_reason':res['browser_reason'],
          'expected_handle':r['expected_handle'],'expected_parent_id':r['expected_parent_id'],
          'expected_text_first120':r['expected_text'][:120],'expected_text_length':len(r['expected_text']),
          'embed_status':st,'embed_handle':res.get('embed_handle',''),'embed_parent_id':res.get('embed_parent_id',''),'embed_text_match':res.get('embed_text_match','')})
    if st in ('Confirmed contradiction','Currently inaccessible'):
        disc.append({'post_id':pid,'embed_status':st,'author':f"expected={r['expected_handle']} embed={res.get('embed_handle','')} ({res.get('embed_author_match')})",
          'parent':f"expected={r['expected_parent_id'] or '(none)'} embed={res.get('embed_parent_id','') or '(none)'} ({res.get('embed_parent_match')})",
          'text':f"{res.get('embed_text_match')} {res.get('embed_text_match_basis','')}",'capture':res.get('embed_capture_id',''),'note':res.get('embed_note','')})
cw=csv.DictWriter(open(f'{B}/browser_worklist.csv','w',newline='',encoding='utf-8-sig'),fieldnames=list(wl[0].keys())); cw.writeheader(); cw.writerows(wl)
if disc:
    dw=csv.DictWriter(open(f'{B}/embed_discrepancies.csv','w',newline='',encoding='utf-8-sig'),fieldnames=list(disc[0].keys())); dw.writeheader(); dw.writerows(disc)
json.dump({'seed':SEED,'method':'random.Random(seed).sample(sorted non-mandatory post_ids, 10)','population':len(nonmand),'selected':rand10},open(f'{B}/random10_selection.json','w'),indent=1)
print(counts, 'worklist',len(wl),'disc',len(disc))
from collections import Counter
print(Counter(res.get('embed_text_match') for _,res in out)); print(Counter(res.get('embed_parent_match') for _,res in out)); print(Counter(res.get('embed_author_match') for _,res in out))
