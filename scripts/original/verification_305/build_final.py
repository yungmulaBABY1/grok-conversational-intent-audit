#!/usr/bin/env python3
import csv,json,hashlib,collections,re
B='/workspace/grok-verify'
orig=list(csv.DictReader(open(f'{B}/original_ledger.csv',encoding='utf-8-sig')))
orig_cols=list(orig[0].keys())
interim=list(csv.DictReader(open(f'{B}/verification_ledger_interim.csv',encoding='utf-8-sig')))
BR=json.load(open(f'{B}/browser_results.json'))
SS={json.loads(l)['post_id']:json.loads(l) for l in open(f'{B}/browser_manifest.jsonl')}
RH={f:hashlib.sha256(open(f'{B}/browser/{f}','rb').read()).hexdigest() for f in ('batch1_report.md','batch2_report.md','batch3_report.md')}
EMB={json.loads(l)['post_id']:json.loads(l) for l in open(f'{B}/embed_results.jsonl')}
W={r['post_id']:r for r in csv.DictReader(open(f'{B}/browser_worklist.csv',encoding='utf-8-sig'))}
embcols=[c for c in interim[0].keys() if c.startswith('embed_') or c=='expected_text_normalized']
bcols=['browser_required','browser_reason','browser_capture_utc','browser_exists','browser_author_match','browser_text_match','browser_parent_match','browser_status','browser_notes',
 'browser_capture_window_pt','browser_handle','browser_parent_id','browser_text','browser_title_text','browser_title_status','browser_mention_prefix_check','browser_text_basis','browser_media','browser_screenshot','browser_screenshot_sha256','browser_report_file','browser_report_sha256']
extra=['verification_method','verification_capture_time','final_text_basis']
fields=orig_cols+extra+embcols+bcols
OK_TEXT={'exact','exact_normalized'}
def bstatus(b):
    if 'contradiction' in (b['browser_author_match'],b['browser_parent_match']) or b['browser_text_match']=='mismatch': return 'Confirmed contradiction'
    if b['browser_text_match'] in OK_TEXT and b['mention_prefix_check']!='not_browser_verified': return 'Independently confirmed'
    return 'Partial confirmation'
rows=[];agree=[];final=[]
for o,i in zip(orig,interim):
    pid=o['post_id']; e=EMB[pid]; r=dict(i)
    for c in orig_cols[:10]: assert r[c]==o[c]
    r['verification_method']='embed only'; 
    r['verification_capture_time']=f"embed {e['embed_capture_utc']} UTC"
    est=e['embed_status']; tm=e['embed_text_match']; basis=f"embed: {e['embed_text_match_basis']}"
    st=est; note=[f"embed capture {e['embed_capture_id']}"]
    for c in bcols: r[c]=''
    r['browser_required']='no'; r['browser_reason']=''
    for c in ['browser_exists','browser_author_match','browser_text_match','browser_parent_match','browser_status']: r[c]='not_selected'
    r['browser_capture_utc']='not_selected'; r['browser_notes']='not selected for browser verification'
    if pid in BR:
        b=BR[pid]; s=SS[pid]
        r['browser_required']='yes'; r['browser_reason']=W[pid]['selection_reason']
        r['browser_capture_utc']='approx (see browser_capture_window_pt); system clock not visible'
        r['browser_exists']='yes'; r['browser_author_match']=b['browser_author_match']; r['browser_text_match']=b['browser_text_match']; r['browser_parent_match']=b['browser_parent_match']
        bs=bstatus(b); r['browser_status']=bs
        r['browser_notes']=f"logged-out read-only; body innerText + screenshot; title status {b['browser_title_status']}; mention check {b['mention_prefix_check']}; {b['browser_text_basis']}; media {b['browser_media']}; relayed via a model"
        r['browser_capture_window_pt']=b['browser_capture_window_pt']+' PT'
        r['browser_handle']=b['browser_handle']; r['browser_parent_id']=b['browser_parent_id']; r['browser_text']=b['browser_text']; r['browser_title_text']=b['browser_title_text']
        r['browser_title_status']=b['browser_title_status']; r['browser_mention_prefix_check']=b['mention_prefix_check']; r['browser_text_basis']=b['browser_text_basis']; r['browser_media']=b['browser_media']
        r['browser_screenshot']=s['screenshot_file'].replace('browser/','browser/'); r['browser_screenshot_sha256']=s['sha256']; r['browser_report_file']=b['browser_batch']; r['browser_report_sha256']=RH[b['browser_batch']]
        r['verification_method']='embed + browser'
        r['verification_capture_time']+=f"; browser approx {r['browser_capture_window_pt']}"
        # combine
        if bs=='Confirmed contradiction' or 'contradiction' in (e['embed_author_match'],e['embed_parent_match']): st='Confirmed contradiction'
        else:
            embed_ok= tm in OK_TEXT
            brow_ok= b['browser_text_match'] in OK_TEXT
            if embed_ok or brow_ok: st='Independently confirmed'
            else: st='Partial confirmation'
        if tm=='partial_prefix' and b['browser_text_match']=='exact':
            tm='exact (browser full text; embed alone was partial_prefix)'; basis=f"browser: {b['browser_text_basis']}; embed: truncated prefix consistent"; note.append('upgraded by browser: long-form full text confirmed')
        elif b['mention_prefix_check']=='not_browser_verified':
            basis=f"embed exact (incl. leading mentions); browser body confirmed, leading-mention prefix NOT browser-verified (title truncated)"; note.append('leading mentions confirmed by embed only')
        else: basis=f"embed: {e['embed_text_match_basis']}; browser: {b['browser_text_basis']}"
        # agreement
        ea=e['embed_author_match']; 
        agree.append({'post_id':pid,'sample_basis':o['sample_basis'],
          'author_embed':e['embed_handle'],'author_browser':b['browser_handle'],'author_agree':'agree' if e['embed_handle']==b['browser_handle'] else 'DISAGREE',
          'parent_embed':e['embed_parent_id'],'parent_browser':b['browser_parent_id'],'parent_agree':'agree' if e['embed_parent_id']==b['browser_parent_id'] else 'DISAGREE',
          'text_embed':e['embed_text_match'],'text_browser':b['browser_text_match'],
          'text_agree':('agree (both exact)' if e['embed_text_match'] in OK_TEXT and b['browser_text_match'] in OK_TEXT else ('consistent (embed truncated prefix; browser full)' if e['embed_text_match']=='partial_prefix' and b['browser_text_match'] in OK_TEXT else 'DISAGREE/other'))})
    r['exists']='yes'; r['author_match']='confirmed'; r['parent_match']=e['embed_parent_match'] if pid not in BR else (BR[pid]['browser_parent_match']+' + embed '+e['embed_parent_match'])
    r['text_match']=tm; r['final_text_basis']=basis
    r['verification_status']=st
    r['notes']=f"{r['verification_method']}; {'; '.join(note)}; text: {basis}. Limitations: embed long-form text truncated; t.co link targets not verified; parent = explicit field/href; browser transcription relayed via a model; see limitations file."
    rows.append(r); final.append(r)
with open(f'{B}/verification_ledger.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
with open(f'{B}/embed_vs_browser_agreement.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(agree[0].keys())); w.writeheader(); w.writerows(agree)
# verify unchanged
chk=list(csv.DictReader(open(f'{B}/verification_ledger.csv',encoding='utf-8-sig')))
assert len(chk)==305 and all(c[k]==o[k] for c,o in zip(chk,orig) for k in orig_cols[:10])
raw_orig=open(f'{B}/original_ledger.csv','rb').read(); print('orig sha',hashlib.sha256(raw_orig).hexdigest())
C=collections.Counter
print('overall',C(r['verification_status'] for r in rows))
print('by basis',sorted(C((r['sample_basis'],r['verification_status']) for r in rows).items()))
print('by method',sorted(C((r['verification_method'],r['verification_status']) for r in rows).items()))
print('text_match',C(r['text_match'] for r in rows))
print('agree author',C(a['author_agree'] for a in agree),'parent',C(a['parent_agree'] for a in agree),'text',C(a['text_agree'] for a in agree))
print('browser status',C(r['browser_status'] for r in rows if r['browser_required']=='yes'))
print('mention',C(r['browser_mention_prefix_check'] for r in rows if r['browser_required']=='yes'))
print('browser text',C(r['browser_text_match'] for r in rows if r['browser_required']=='yes'))
print('browser parent',C(r['browser_parent_match'] for r in rows if r['browser_required']=='yes'))
print('contradictions',[r['post_id'] for r in rows if r['verification_status']=='Confirmed contradiction'])
