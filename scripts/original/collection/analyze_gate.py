#!/usr/bin/env python3
"""Mechanical evaluation of Pass 0 criteria from raw/*.json only. Prints a JSON result."""
import json, re, datetime
from pathlib import Path
R=Path('/workspace/grok-corpus')
GROK='1720665183188922368'; ROOT='2127705002428735877'
def load(c):
    s=(R/'raw'/f'{c}.json').read_text()
    i=s.find('{'); o,_=json.JSONDecoder(strict=False).raw_decode(s[i:]); return o
def blob(p):
    nt=(p.get('note_tweet') or {}).get('text') or ((B17.get(p['id']) or {}).get('note_tweet') or {}).get('text') or ''
    return ((p.get('text') or '')+' '+nt).lower()
def norm(t): return t.replace('-',' ')
D={c:load(c) for c in ['R%03d'%i for i in range(0,18)]}
B17={q['id']:q for q in D['R017']['data']}
def data(c):
    d=D[c].get('data'); return d if isinstance(d,list) else ([d] if d else [])
def ids(c): return [p['id'] for p in data(c)]
def users(c): return {u['id']:u for u in D[c].get('includes',{}).get('users',[])}
def has(p,t): return norm(t.lower()) in norm(blob(p))
def byid(c): return {p['id']:p for p in data(c)}
POOL={}
for _c,_o in D.items():
    for _p in (_o.get('data') if isinstance(_o.get('data'),list) else [_o.get('data')] if _o.get('data') else [])+_o.get('includes',{}).get('tweets',[]):
        POOL.setdefault(_p['id'],_p)
CONV17={q['id']:q.get('conversation_id') for q in (D['R017']['data'])}
def conv(p):
    if not p.get('conversation_id') and CONV17.get(p['id']): return CONV17[p['id']],'R017_field'
    # returned conversation_id if present; otherwise trace explicit replied_to links through retrieved posts (tool fields only)
    if p.get('conversation_id'): return p['conversation_id'],'field'
    cur=p; seen=0
    while seen<60:
        seen+=1
        refs=[r for r in (cur.get('referenced_tweets') or []) if r['type']=='replied_to']
        if not refs: return cur['id'],'trace'
        nid=refs[0]['id']
        if nid==ROOT: return ROOT,'trace'
        nxt=POOL.get(nid)
        if nxt is None: return None,'unresolved'
        if nxt.get('conversation_id'): return nxt['conversation_id'],'trace'
        cur=nxt
    return None,'unresolved'
out={}
T_GATE='2026-12-02T05:55:57Z'
# ---- G1
g1={p['id']:p for p in data('R001')}; u1=users('R001')
root=g1[ROOT]
out['G1']=dict(root_author=u1[root['author_id']]['username'],root_created_at=root['created_at'],root_conv=root['conversation_id'],root_has_replied_to=bool(root.get('referenced_tweets')),
  parent_replied_to=g1['2127936985859805659'].get('referenced_tweets'),anchor_replied_to=g1['2127937058551337235'].get('referenced_tweets'),
  authors={i:u1[p['author_id']]['username'] for i,p in g1.items()},footer_note='see rate table')
ce=datetime.datetime.strptime(root['created_at'],'%Y-%m-%dT%H:%M:%S.000Z')
out['comparable_window']=dict(start=(ce-datetime.timedelta(days=30)).strftime('%Y-%m-%dT%H:%M:%SZ'),end=ce.strftime('%Y-%m-%dT%H:%M:%SZ'))
# ---- generic per-call checks
def ts(p): return p['created_at']
gen={}
for c in ['R%03d'%i for i in range(2,17)]:
    d=data(c)
    if not d: gen[c]=dict(n=0); continue
    idl=[int(p['id']) for p in d]
    gen[c]=dict(n=len(d),desc=idl==sorted(idl,reverse=True),max_created=max(ts(p) for p in d),min_created=min(ts(p) for p in d),
      meta=D[c].get('meta'),n_note_tweet=sum(1 for p in d if p.get('note_tweet')),n_attach=sum(1 for p in d if p.get('attachments')),
      n_inc_media=len(D[c].get('includes',{}).get('media',[])),n_includes_tweets=len(D[c].get('includes',{}).get('tweets',[])),
      text_len_gt280_no_note=sum(1 for p in d if len(p.get('text',''))>280 and not p.get('note_tweet')))
out['generic']=gen
# end_time compliance (end_time per call)
endt={c:'2026-12-02T05:55:57.999Z' for c in ['R%03d'%i for i in range(2,17)]}
endt['R007']='2026-12-01T12:00:00.000Z'; endt['R015']='2026-12-01T10:02:58.000Z'; endt['R016']='2026-12-01T10:02:58.000Z'
startt={c:'2026-11-30T00:00:00.000Z' for c in endt}; startt['R007']='2026-12-01T00:00:00.000Z'; startt['R015']=startt['R016']='2026-11-01T10:02:58.000Z'
tw={}
for c in endt:
    if c=='R006': continue
    d=data(c); 
    if not d: continue
    over=[p['id'] for p in d if ts(p)>endt[c]]; under=[p['id'] for p in d if ts(p)<startt[c]]
    tw[c]=dict(n_after_end=len(over),n_before_start=len(under),ex_after=over[:3])
out['time_bounds']=tw
# ---- G2/G3 pagination
g2,g3=set(ids('R002')),set(ids('R003'))
out['G2']=dict(all_root_by_trace=all(conv(p)[0]==ROOT for p in data('R002')),n=len(g2),conv_field_present=sum(1 for p in data('R002') if p.get('conversation_id')),unresolved=[p['id'] for p in data('R002') if conv(p)[0] is None])
out['G3']=dict(n=len(g3),disjoint_from_G2=g2.isdisjoint(g3),max_G3_lt_min_G2=max(map(int,g3))<min(map(int,g2)),same_direction=gen['R003']['desc'],
   G3_all_root=all(conv(p)[0]==ROOT for p in data('R003')),next_token_present_G3='next_token' in D['R003']['meta'])
# ---- G4 / G5
def recall(sub,sup_posts,pred):
    mn=min(map(int,ids(sub))); expect={p['id'] for p in sup_posts if pred(p) and int(p['id'])>mn}
    return sorted(expect-set(ids(sub))), len(expect)
sup=data('R002')+data('R003')
u2={**users('R002'),**users('R003')}
g4p=all(p['author_id']==GROK and conv(p)[0]==ROOT for p in data('R004'))
miss4,ex4=recall('R004',sup,lambda p:p['author_id']==GROK)
g5p=all(any(m['username'].lower()=='grok' for m in (p.get('entities') or {}).get('mentions',[])) or '@grok' in blob(p) for p in data('R005'))
g5root=all(conv(p)[0]==ROOT for p in data('R005'))
miss5,ex5=recall('R005',sup,lambda p:any(m['username'].lower()=='grok' for m in (p.get('entities') or {}).get('mentions',[])))
out['G4']=dict(n=len(ids('R004')),precision=g4p,recall_missing=miss4,recall_expected_n=ex4)
out['G5']=dict(n=len(ids('R005')),precision_mentions=g5p,all_root=g5root,recall_missing=miss5,recall_expected_n=ex5)
# ---- G6
q6=data('R006')
out['G6']=dict(n=len(q6),all_quote_anchor=all(any(r['type']=='quoted' and r['id']=='2127937058551337235' for r in (p.get('referenced_tweets') or p.get('referenced_posts') or [])) for p in q6),
  quoted_anchor_n=sum(1 for p in q6 if any(r['type']=='quoted' and r['id']=='2127937058551337235' for r in (p.get('referenced_tweets') or p.get('referenced_posts') or []))),reposted_ref_n=sum(1 for p in q6 if any(r['type']=='reposted' for r in (p.get('referenced_tweets') or p.get('referenced_posts') or []))),max_created=max(ts(p) for p in q6),has_next=('next_token' in D['R006']['meta']))
# ---- G7
import collections
out['fields_returned']={c:dict(collections.Counter(k for p in data(c) for k in p)) for c in ['R001','R002','R006','R010']}
out['text_len']={c:max((len(p.get('text','')) for p in data(c)),default=0) for c in ['R002','R003','R004','R005','R008','R009','R010','R011','R012','R013','R014','R015','R016']}
out['unresolved_conv']={c:sum(1 for p in data(c) if conv(p)[0] is None) for c in ['R008','R009','R010','R011','R012','R013','R014']}
out['G7']=dict(n=len(data('R007')),all_in_range=all('2026-12-01T00:00:00.000Z'<=ts(p)<'2026-12-01T12:00:00.000Z' for p in data('R007')),authors_grok=all(p['author_id']==GROK for p in data('R007')))
# ---- OR tests
A,B,U,PA=byid('R008'),byid('R009'),byid('R010'),byid('R011')
def contains_any(p,terms): return any(has(p,t) for t in terms)
def or_eval(U,A,B,ta,tb):
    r={}
    r['n']=len(U); r['precision']=all(contains_any(p,[ta,tb]) for p in U.values())
    S=set(A)|set(B); mnU=min(map(int,U))
    r['recall_missing']=sorted(i for i in S if int(i)>mnU and i not in U)
    L=max(min(map(int,A)),min(map(int,B)))
    r['converse_unexplained']=sorted(i for i in U if int(i)>=L and i not in S)
    r['only_a']=sum(1 for p in U.values() if has(p,ta) and not has(p,tb))
    r['only_b']=sum(1 for p in U.values() if has(p,tb) and not has(p,ta))
    r['both']=sum(1 for p in U.values() if has(p,ta) and has(p,tb))
    r['ids_equal_top_k_of_union']=sorted(U)==sorted(sorted(S,key=int,reverse=True)[:len(U)],key=int) 
    r['L_boundary']=L
    return r
out['G8']=dict(n=len(A),all_astral=all(has(p,'astral') for p in A.values()),all_grok=all(p['author_id']==GROK for p in A.values()))
out['G9']=dict(n=len(B),all_projection=all(has(p,'projection') for p in B.values()),n_with_astral=sum(1 for p in B.values() if has(p,'astral')))
out['G10']=or_eval(U,A,B,'astral','projection'); out['G10']['n_root_conv']=sum(1 for p in U.values() if conv(p)[0]==ROOT)
out['G10']['ids_equal_G8_union_G9_all']=(set(U)==set(A)|set(B))
terms4=['astral','projection','projector','projecting']
out['G11']=dict(n=len(PA),precision=all(contains_any(p,terms4) for p in PA.values()),ids_equal_G10=(set(PA)==set(U)),
   recall_missing_vs_union=sorted(i for i in set(A)|set(B) if int(i)>min(map(int,PA)) and i not in PA),
   per_term_any={t:sum(1 for p in PA.values() if has(p,t)) for t in terms4},
   per_term_exclusive={t:sum(1 for p in PA.values() if has(p,t) and not any(has(p,o) for o in terms4 if o!=t)) for t in terms4})
# G12
C=byid('R012'); 
out['G12']=dict(n=len(C),n_with_astral=sum(1 for p in C.values() if has(p,'astral')),all_projection=all(has(p,'projection') for p in C.values()),
   G9_n_with_astral=out['G9']['n_with_astral'],
   recall_missing=sorted(i for i,p in B.items() if not has(p,'astral') and int(i)>min(map(int,C)) and i not in C),
   converse_unexplained=sorted(i for i in C if int(i)>=min(map(int,B)) and i not in B),
   G9_astral_ids_absent_from_G12=sorted(i for i,p in B.items() if has(p,'astral') and i not in C))
# G13
E=byid('R013')
out['G13']=dict(n=len(E),n_root=sum(1 for p in E.values() if conv(p)[0]==ROOT),G10_n_root=out['G10']['n_root_conv'],
   precision_terms=all(contains_any(p,['astral','projection']) for p in E.values()),
   recall_missing=sorted(i for i,p in U.items() if conv(p)[0]!=ROOT and int(i)>min(map(int,E)) and i not in E),
   converse_unexplained=sorted(i for i in E if int(i)>=min(map(int,U)) and i not in U),
   G10_root_ids_absent_from_G13=sorted(i for i,p in U.items() if conv(p)[0]==ROOT and i not in E))
# G14
P=byid('R014'); t14=['thought-form','mkultra','sigil','sigils','astral firewall','perimeter']
out['G14']=dict(n=len(P),precision=all(contains_any(p,t14) for p in P.values()),per_term_any={t:sum(1 for p in P.values() if has(p,t)) for t in t14},all_grok=all(p['author_id']==GROK for p in P.values()),
   no_term=[i for i,p in P.items() if not contains_any(p,t14)])
# G15/G16
def grouped(c,g1,g2):
    d=data(c); 
    return dict(n=len(d),precision_g1=all(contains_any(p,g1) for p in d),precision_g2=all(contains_any(p,g2) for p in d),
      to_precision=all(p.get('in_reply_to_user_id')==GROK for p in d),in_window=all('2026-11-01T10:02:58.000Z'<=ts(p)<'2026-12-01T10:02:58.000Z' for p in d),
      g1_terms_seen={t:sum(1 for p in d if has(p,t)) for t in g1},g2_terms_seen={t:sum(1 for p in d if has(p,t)) for t in g2},
      violating=[p['id'] for p in d if not (contains_any(p,g1) and contains_any(p,g2))])
out['G15']=grouped('R015',['how do i','how to'],['astral','remote view','third eye','lucid dream'])
out['G16']=grouped('R016',['are you serious','is this a joke','source?','sources'],['astral','cia','mkultra','paranormal'])
# rate deltas
rl=[json.loads(l) for l in open(R/'rate_limit_log.jsonl')]
prev=None; dl=[]
for r in rl:
    f=r['footer']
    if prev is not None and f: dl.append((r['call_id'],f['day_left'],prev-f['day_left']))
    if f: prev=f['day_left']
n_res={c:len(data(c)) for c in D}
out['cost']=dict(per_call=[(c,left,delta,n_res.get(c)) for c,left,delta in dl])
b17={q['id']:q for q in D['R017']['data']}
import collections
out['R017']=dict(n=len(b17),fields=dict(collections.Counter(k for q in b17.values() for k in q)),n_note_tweet=sum(1 for q in b17.values() if q.get('note_tweet')),
  all_have_conversation_id=all(q.get('conversation_id') for q in b17.values()))
# search text vs batch text
cmp=collections.Counter(); ex=[]
for c in ['R002','R003','R004','R005','R007','R008','R009','R010','R011','R012','R013','R014','R015','R016']:
    for q in data(c):
        b=b17.get(q['id'])
        if not b: continue
        lean=not q.get('note_tweet') and 'display_text_range' not in q
        same=(q['text']==b['text'])
        cmp[(c,'search_text_equals_batch_text' if same else 'differs')]+=1
        if b.get('note_tweet'):
            cmp[('note_in_batch', 'search_had_note' if q.get('note_tweet') else 'search_lacked_note')]+=1
            if not q.get('note_tweet') and len(ex)<3: ex.append(dict(id=q['id'],search_len=len(q['text']),batch_text_len=len(b['text']),batch_note_len=len(b['note_tweet']['text']),call=c))
out['text_compare']={str(k):v for k,v in cmp.items()}; out['text_compare_examples']=ex
# truncation: batch text vs note_tweet
out['batch_text_truncated_vs_note']=sum(1 for q in b17.values() if q.get('note_tweet') and q['text']!=q['note_tweet']['text'])
out['batch_text_prefix_of_note_or_includes_mentions']=sum(1 for q in b17.values() if q.get('note_tweet') and q['note_tweet']['text'] in q['text'])
print(json.dumps(out,indent=1,default=str))
