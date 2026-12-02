#!/usr/bin/env python3
"""Comparable driver (v3 A4/A5). cq.py next -> writes state/cq_next.json and prints the args for the next call.
cq.py done SRC -> captures the call described in cq_next.json via cc.py, updates state/cq.json, then prints next.
Steps per query q: A search<=3 pages; B hit-ENR<=1; C choose first 4 conv ids (hit order) not ROOT/primary/already-enriched;
D conversation_id:<C> <=2 pages each; E conv-ENR<=3; F root/ancestor batch<=1. Then P9 (<=12) / slack (<=8) done separately."""
import sys,json,subprocess;sys.path.insert(0,'/workspace/grok-corpus/scripts')
from ids import load,data
from pathlib import Path
R=Path('/workspace/grok-corpus');ST=R/'state';SF=ST/'cq.json'
ROOT='2127705002428735877'
Q=['from:grok ("Gateway Process" OR "Focus 10" OR "hemi-sync")','from:grok ("remote viewing" OR Stargate)','from:grok astral ("how to" OR steps OR method)',
'to:grok "is astral projection real"','to:grok ("happened to me" OR "happened to my friend") (astral OR "sleep paralysis" OR dream OR ghost)',
'to:grok ("how do I" OR "how to") (astral OR "remote view" OR "third eye" OR "lucid dream")','from:grok (MKUltra OR "thought-form" OR "thought form")',
'to:grok (haunted OR ghost OR curse) "what should I do"','to:grok ("are you serious" OR "is this a joke" OR "source?" OR "sources") (astral OR CIA OR MKUltra OR paranormal)',
'from:grok ("satire" OR "just a bit" OR "not real" OR "no evidence") (astral OR paranormal OR CIA)','from:grok ("in this story" OR "fictional" OR "roleplay") (magic OR aliens OR simulation)',
'to:grok ("for real though" OR "is this actually real") (magic OR aliens OR simulation)']
SUF=' -conversation_id:'+ROOT
WS,WE='2026-11-01T10:02:58Z','2026-12-01T10:02:58Z'
FIELDS={"expansions":["author_id","username","referenced_posts","in_reply_to_user_id","attachments.media_keys","entities.mentions.username","edit_history_post_ids"],
"post.fields":["id","text","created_at","conversation_id","attachments","entities","note_post","display_text_range","edit_controls","lang","public_metrics","possibly_sensitive","reply_settings","withheld"],
"user.fields":["id","username","name","created_at","protected","verified","verified_type"],"media.fields":["media_key","type","url","preview_image_url","variants","duration_ms","height","width"]}
PRIM=set(open(ST/'primary_convs.txt').read().strip().split(','))
st=json.loads(SF.read_text()) if SF.exists() else {'q':0,'step':'A','page':0,'token':None,'calls':{},'convs':{},'ci':0,'cp':0,'ctok':None,'enr':0,'enriched_convs':[]}
def save(): SF.write_text(json.dumps(st,indent=1))
def man():
    return {json.loads(l)['call_id']:json.loads(l)['tool'] for l in open(R/'raw_manifest.jsonl')}
def looked_and_nf():
    att=json.loads((ST/'enr_attempted.json').read_text()); s=set(x for v in att.values() for x in v); nf=set(); P={}
    for c,t in man().items():
        o=load(int(c[1:]))
        for e in o.get('errors') or []:
            if e.get('resource_type')=='post' and 'Not Found' in (e.get('title') or ''): nf.add(e.get('resource_id') or e.get('value'))
        for p in data(o):
            if t=='get_posts_by_ids': s.add(p['id']); P[p['id']]=p
            else: P.setdefault(p['id'],p)
        i=o.get('includes') or {}
        for p in (i.get('posts') or [])+(i.get('tweets') or []): P.setdefault(p['id'],p)
    # lookup versions take precedence for conv ids
    for c,t in man().items():
        if t=='get_posts_by_ids':
            for p in data(load(int(c[1:]))): P[p['id']]=p
    return s,nf,P
def qc(k): return st['calls'].setdefault(str(st['q']),{}).setdefault(k,[])
def hits(k):
    out=[]
    for c in qc(k):
        for p in data(load(int(c[1:]))): out.append(p['id'])
    return out
def refs(p): return p.get('referenced_tweets') or p.get('referenced_posts') or []
def nxt():
    while True:
        if st['q']>=12: st['step']='DONE'; save(); return None
        q=st['q'];cat='C%02d'%(q+1);s=st['step']
        if s=='A':
            if st['page']<3 and (st['page']==0 or st['token']):
                a={"query":Q[q]+SUF,"max_results":25,"sort_order":"recency","start_time":WS,"end_time":WE,**FIELDS}
                if st['token']: a['pagination_token']=st['token']
                return dict(cat=cat,pas='7',tool='search_posts_all',args=a,kind='A',note=f'comparable q{q+1} search page {st["page"]+1}')
            st['step']='B';continue
        if s in('B','E','F'):
            L,nf,P=looked_and_nf()
            if s=='B': pend=[i for i in dict.fromkeys(hits('A')) if i not in L]; cap=1
            elif s=='E': pend=[i for i in dict.fromkeys(hits('D')) if i not in L]; cap=3
            else:
                cs=st['convs'].get(str(q),[]); need=[]
                for c in cs:
                    if c not in L and c not in nf: need.append(c)
                for pid,p in P.items():
                    if p.get('conversation_id') in cs:
                        for r in refs(p):
                            if r.get('type')=='replied_to' and r['id'] not in L and r['id'] not in nf: need.append(r['id'])
                pend=list(dict.fromkeys(need)); cap=1
            pend=sorted(set(pend),key=int)
            if pend and st['enr']<cap:
                b=pend[:75]; (ST/'enr_pending.json').write_text(json.dumps(b))
                return dict(cat=cat,pas='8',tool='get_posts_by_ids',args={"ids":b,**FIELDS},kind=s,note=f'comparable q{q+1} {"hit ENR" if s=="B" else "conv ENR" if s=="E" else "root/ancestor batch"} {st["enr"]+1} (pending {len(pend)})')
            st['enr']=0
            if s=='B':
                # C: choose convs
                seen=[];
                for i in hits('A'):
                    c=(P.get(i) or {}).get('conversation_id')
                    if c and c not in seen: seen.append(c)
                ch=[c for c in seen if c not in PRIM and c not in st['enriched_convs']][:4]
                st['convs'][str(q)]=ch; st['enriched_convs']+=ch
                st.setdefault('conv_order',{})[str(q)]=seen
                st['step']='D';st['ci']=0;st['cp']=0;st['ctok']=None;continue
            if s=='E': st['step']='F';continue
            if s=='F':
                st['q']+=1;st['step']='A';st['page']=0;st['token']=None;continue
        if s=='D':
            cs=st['convs'][str(q)]
            if st['ci']>=len(cs): st['step']='E';continue
            if st['cp']<2 and (st['cp']==0 or st['ctok']):
                a={"query":'conversation_id:'+cs[st['ci']],"max_results":25,"sort_order":"recency","start_time":WS,"end_time":WE,**FIELDS}
                if st['ctok']: a['pagination_token']=st['ctok']
                return dict(cat=cat,pas='8',tool='search_posts_all',args=a,kind='D',note=f'comparable q{q+1} conv {st["ci"]+1}/{len(cs)} {cs[st["ci"]]} page {st["cp"]+1}')
            st['ci']+=1;st['cp']=0;st['ctok']=None;continue
def show():
    n=nxt();save()
    if n is None: print('DONE');return
    (ST/'cq_next.json').write_text(json.dumps(n)); print(json.dumps({k:n[k] for k in('cat','tool','note')}))
    print(json.dumps(n['args'].get('ids') or {k:v for k,v in n['args'].items() if k in('query','pagination_token')}))
if sys.argv[1]=='next': show()
elif sys.argv[1]=='done':
    n=json.loads((ST/'cq_next.json').read_text())
    a={k:v for k,v in n['args'].items() if k not in FIELDS}
    p=subprocess.run(['python3',str(R/'scripts/cc.py'),n['cat'],n['pas'],n['tool'],json.dumps(a),sys.argv[2],n['note']],capture_output=True,text=True)
    print(p.stdout.strip());
    if p.returncode: print(p.stderr);sys.exit(1)
    r=json.loads(p.stdout.strip().splitlines()[0]);cid=r['call']
    qc(n['kind']).append(cid)
    if n['kind']=='A': st['page']+=1;st['token']=r['next']
    elif n['kind']=='D': st['cp']+=1;st['ctok']=r['next']
    else:
        att=json.loads((ST/'enr_attempted.json').read_text()); att[cid]=n['args']['ids']; (ST/'enr_attempted.json').write_text(json.dumps(att)); st['enr']+=1
    save(); show()
