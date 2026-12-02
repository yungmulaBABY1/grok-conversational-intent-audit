"""Deterministic builder: raw captures -> corpus outputs (v3). Mechanical rules only; no content judgement."""
import sys,json,re,collections
sys.path.insert(0,'/workspace/grok-corpus/scripts')
from model import *
from scope import primary,comparable,WS,WE
from ids import load
OUT=R/'corpus_outputs'
C=Corpus()
man={m['call_id']:m for m in C.man}
TS={c:m['utc_timestamp_before_call'] for c,m in man.items()}
cid_n=lambda c:int(c[1:])
calls=sorted(man,key=cid_n)
# per-call users / media maps (handle must come from the same call as the chosen version)
UB={};MB={};RAWO={}
for c in calls:
    o=load(cid_n(c));RAWO[c]=o
    inc=o.get('includes') or {}
    UB[c]={u['id']:u['username'] for u in inc.get('users') or []}
    MB[c]={m['media_key']:m for m in inc.get('media') or []}
P=primary(C);S=comparable(C)
cq=json.load(open(ST/'cq.json'));ENRC=set(cq['enriched_convs'])
qs=P['quotes']
def desc_of(q):
    out={q};st=[q]
    while st:
        x=st.pop()
        for ch in C.children.get(x,[]):
            if ch not in out: out.add(ch);st.append(ch)
    return out
QDESC={q:desc_of(q) for q in P['kept_q']}
# ---- membership
role={};trees={}
for pid in P['exchange']: role[pid]='exchange'
for pid in P['context']: role.setdefault(pid,'context_only')
for pid in P['unresolved']: role.setdefault(pid,'unresolved')
for pid,t in P['tree_ids'].items():
    tt=set()
    for x in t:
        if x.startswith('quote_'):
            if pid in QDESC.get(x[6:],()): tt.add(x)
        else: tt.add(x)
    if pid in role: trees.setdefault(pid,set()).update(tt)
PRIM_IDS=set(role)
for pid in S['exchange']: role[pid]='exchange'
for pid in S['context']: role.setdefault(pid,'context_only')
for pid in S['unresolved']: role.setdefault(pid,'unresolved')
for pid,t in S['tree_ids'].items(): trees.setdefault(pid,set()).update(t)
COMP_IDS=set(S['exchange'])|S['context']|S['unresolved']
assert not (set(P['exchange'])|P['context'])&(set(S['exchange'])|S['context']),'primary/comparable overlap'
# comparable tree roots observed only as conversation_id
root_obs={}
for g in S['ex']:
    r=C.P[g].get('conversation_id')
    if r not in C.P: root_obs.setdefault(r,set()).add(g)
for r in root_obs:
    role.setdefault(r,'unresolved');trees.setdefault(r,set()).add('comparable_'+r)
EXALL=dict(P['ex']);EXALL.update(S['ex'])
# ---- references observed for unresolved ids
refby=collections.defaultdict(set);refcall=collections.defaultdict(set)
for pid,vs in C.versions.items():
    for v in vs:
        for r in (v['n'].get('referenced_tweets') or []):
            refby[r['id']].add((pid,r.get('type')));refcall[r['id']].add(v['cid'])
        cv=v['n'].get('conversation_id')
        if cv and cv!=pid: refcall.setdefault(cv,set());
# ---- requested ids per lookup call
REQ={}
for c in calls:
    if C.tool[c] not in LOOKUP: continue
    q=C.rlog[c]['query_or_operation']
    if c=='R017': REQ[c]=json.load(open(R/'step1/g17_ids.json'));continue
    try:
        a=json.loads(q.split(' ',1)[1]); REQ[c]=a['ids'] if 'ids' in a else [a['id']]
    except Exception: REQ[c]=None
lookup_returned={pid for pid,vs in C.versions.items() if any(v['tool'] in LOOKUP and v['source']=='data' for v in vs)}
id_errors={}
for c in calls:
    for e in C.errors[c]:
        if e.get('parameter') in ('ids','id'): id_errors.setdefault(e.get('resource_id') or e.get('value'),[]).append((c,e.get('title'),e.get('detail')))
requested=collections.defaultdict(list)
for c,ids in REQ.items():
    for i in ids or []: requested[i].append(c)
REFETCH=[c for c in calls if C.cat.get(c) in ('P6','P9') or (C.cat.get(c)=='CS' and c=='R322')]
FIRST_LOOK={}
for pid,cs in requested.items():
    FIRST_LOOK[pid]=sorted(cs,key=cid_n)
def media_urls(v):
    keys=((v['n'].get('attachments') or {}).get('media_keys')) or []
    out=[];miss=[]
    for k in keys:
        m=MB[v['cid']].get(k)
        if not m: miss.append(k);continue
        for f in ('url','preview_image_url'):
            if m.get(f) and m[f] not in out: out.append(m[f])
        for vv in m.get('variants') or []:
            if vv.get('url') and vv['url'] not in out: out.append(vv['url'])
    return keys,out,miss
DIFF_FIELDS=None
def diff(a,b):
    ka=set(a)-{'id'};kb=set(b)-{'id'};out=[]
    for k in sorted(ka|kb):
        if a.get(k,'<absent>')!=b.get(k,'<absent>'): out.append(k)
    return out
records=[];supp=[];changed_refetch=[];access_changed=[];enr_failed=[]
def is_grok(p): return p.get('author_id')==G
for pid in sorted(role,key=int):
    tid=sorted(trees.get(pid,()))
    if pid not in C.P:
        notes=[]
        if pid in refby: notes.append('observed as referenced_tweets id in: '+', '.join('%s(%s)'%(a,b) for a,b in sorted(refby[pid])))
        if pid in root_obs: notes.append('observed as conversation_id of: '+', '.join(sorted(root_obs[pid])))
        if pid in C.notfound: notes.append('tool errors: '+'; '.join(sorted({'%s %s'%(c,t) for c,_,t in C.notfound[pid]})))
        if pid in requested: notes.append('requested by lookup: '+','.join(requested[pid])+' ; not returned')
        records.append(dict(post_id=pid,url=None,author_handle=None,author_is_grok=None,created_at=None,captured_at=None,
            in_reply_to_post_id=None,in_reply_to_source='not_returned',conversation_id=None,quoted_post_id=None,text_verbatim=None,
            text_completeness='unknown',observed_edit_status='unknown',media_present='unknown',media_urls=[],retrieval_call_ids=[],
            status='referenced_not_retrieved',retrieval_notes=' | '.join(notes),post_role='unresolved',tree_ids=tid))
        continue
    vs=C.versions[pid];ch=C.chosen[pid];p=ch['n'];raw=ch['raw'];c=ch['cid']
    h=UB[c].get(p.get('author_id'))
    notes=['chosen version: %s %s %s'%(c,ch['tool'],ch['source'])]
    if h is None: notes.append('author handle not present in includes.users of chosen call')
    if p.get('url') is None: notes.append('url not returned in chosen version')
    if p.get('conversation_id') is None: notes.append('conversation_id not returned in chosen version')
    lookup_v=ch['tool'] in LOOKUP
    r_role=role[pid]
    if not lookup_v:
        if pid in requested: notes.append('enrichment failed: '+('; '.join('%s %s'%(a,b) for a,b,_ in id_errors[pid]) if pid in id_errors else 'absent from lookup data[] of '+','.join(requested[pid])))
        else: notes.append('not enriched')
        if r_role=='exchange': r_role='unresolved'
    elif ch['source']=='includes': notes.append('returned as referenced object (includes) of lookup call; not itself requested' if pid not in requested else 'returned in includes; requested id not in data[]')
    nt=(p.get('note_tweet') or {}).get('text')
    keys,mu,miss=media_urls(ch)
    if miss: notes.append('attachments.media_keys without includes.media for: '+','.join(miss))
    eh=p.get('edit_history_tweet_ids')
    es='unknown' if eh is None else ('edited' if len(eh)>1 else 'not_indicated')
    par=parent(p)
    # later versions
    later=[v for v in vs if v is not ch and cid_n(v['cid'])>cid_n(c) and v['tool'] in LOOKUP and v['source']=='data']
    for v in later:
        d=[k for k in diff(p,v['n']) if k!='public_metrics']
        if d:
            changed_refetch.append((pid,c,v['cid'],d));notes.append('later lookup %s differs in: %s'%(v['cid'],','.join(d)))
    for rc in REFETCH:
        if pid in (REQ.get(rc) or []) and not any(v['cid']==rc and v['source']=='data' for v in vs):
            access_changed.append((pid,rc));notes.append('access_changed: requested in %s, not returned'%rc)
    if pid in (P['diag']['parent_unretrieved']+S['diag']['parent_unretrieved']): notes.append('replied_to parent not retrieved')
    if r_role!='unresolved' and pid in S['exchange'] and C.P[pid].get('conversation_id') not in ENRC: notes.append('conversation not enriched (beyond first 4 per query): conversation search not run; ancestors only as returned in includes')
    first=min(vs,key=lambda v:cid_n(v['cid']))
    rcids=sorted({v['cid'] for v in vs},key=cid_n)
    records.append(dict(post_id=pid,url=p.get('url'),author_handle=h,author_is_grok=is_grok(p),
        created_at=p.get('created_at'),captured_at=TS[c],in_reply_to_post_id=par,in_reply_to_source='tool_field' if par else 'not_returned',
        conversation_id=p.get('conversation_id'),quoted_post_id=quoted(p),text_verbatim=nt if nt is not None else p.get('text'),
        text_completeness='full' if nt is not None else 'unknown',observed_edit_status=es,
        media_present=True if 'attachments' in p else False,media_urls=mu,retrieval_call_ids=rcids,status='retrieved',
        retrieval_notes=' | '.join(notes),post_role=r_role,tree_ids=tid))
    supp.append(dict(post_id=pid,chosen_call_id=c,chosen_endpoint=ch['tool'],chosen_source=ch['source'],first_observed_call_id=first['cid'],first_observed_at=TS[first['cid']],
        author_id=p.get('author_id'),text_field_original=p.get('text'),note_tweet_text=nt,entities_mentions=(p.get('entities') or {}).get('mentions'),
        display_text_range=p.get('display_text_range'),edit_controls=p.get('edit_controls'),edit_history_ids=eh,public_metrics_at_capture=p.get('public_metrics'),
        referenced_tweets_raw=raw.get('referenced_posts',raw.get('referenced_tweets')),in_reply_to_user_id=p.get('in_reply_to_user_id'),media_keys=keys,
        text_completeness_basis='note_tweet.text present in chosen version' if nt is not None else 'no note_tweet in chosen version; completeness not established by returned fields'))
    if not lookup_v and pid in requested: enr_failed.append(pid)
REC={r['post_id']:r for r in records}
def dump(name,rows):
    with open(OUT/name,'w') as f:
        for r in rows: f.write(json.dumps(r,ensure_ascii=False,sort_keys=False)+'\n')
dump('raw_corpus.jsonl',records);dump('raw_corpus_supplement.jsonl',supp)
# ---- post_versions + discrepancies (all observed posts)
nv=0
with open(OUT/'post_versions.jsonl','w') as f, open(OUT/'discrepancies.jsonl','w') as g:
    nd=0
    for pid in sorted(C.versions,key=int):
        vs=sorted(C.versions[pid],key=lambda v:(cid_n(v['cid']),v['source']))
        ch=C.chosen[pid]
        for v in vs:
            f.write(json.dumps(dict(post_id=pid,call_id=v['cid'],endpoint=v['tool'],source=v['source'],rank=v['rank'],call_timestamp=TS[v['cid']],
                author_handle_same_call=UB[v['cid']].get(v['n'].get('author_id')),chosen=v is ch,raw_field_names=sorted(v['raw']),raw=v['raw'],normalized=v['n']),ensure_ascii=False)+'\n');nv+=1
        for v in vs:
            if v is ch: continue
            for k in diff(ch['n'],v['n']):
                a=ch['n'].get(k,'<absent>');b=v['n'].get(k,'<absent>')
                g.write(json.dumps(dict(post_id=pid,field=k,call_id_a=ch['cid'],source_a=ch['source'],value_a=a,call_id_b=v['cid'],source_b=v['source'],value_b=b,
                    in_corpus=pid in REC),ensure_ascii=False)+'\n');nd+=1
# ---- hit log
QTC={c for c in calls if C.tool[c]=='get_posts_quoted_posts'}
qt_target={}
for c in QTC:
    q=C.rlog[c]['query_or_operation']
    m=re.search(r'"id"\s*:\s*"(\d+)"',q);qt_target[c]=m.group(1) if m else None
CCALLS={c for c,k in C.cat.items() if k.startswith('C') and k!='CS'}|{'R015','R016'}
hits=[];included_seen=set();miss_lines=[]
def qstr(c): return C.rlog[c]['query_or_operation']
for (c,pid,rank) in sorted(C.hits,key=lambda x:(cid_n(x[0]),x[2])):
    p=C.P[pid];v=next(v for v in C.versions[pid] if v['cid']==c and v['source']=='data')
    cv=v['n'].get('conversation_id') or p.get('conversation_id')
    pool='comparable' if c in CCALLS else 'primary'
    disp=None;reason=None
    if c in QTC:
        t=qt_target[c]
        if quoted(v['n'])!=t: disp,reason='excluded_not_quote','referenced_tweets has no type=quoted with id == target %s'%t
        elif (v['n'].get('created_at') or '')[:19]>T_GATE: disp,reason='excluded_outside_window','created_at > T_GATE %sZ'%T_GATE
    if disp is None and pid in REC and REC[pid]['status']=='retrieved' and REC[pid]['post_role']!='unresolved' and ((pool=='primary' and pid in PRIM_IDS) or (pool=='comparable' and pid in COMP_IDS)):
        if pid in included_seen: disp,reason='duplicate_already_included','post already logged as included by an earlier hit'
        else:
            included_seen.add(pid)
            disp,reason=('included_exchange','GROK_REPLY rule (v3 2.9)') if REC[pid]['post_role']=='exchange' else ('included_context_only','on replied_to chain of an included Grok reply')
    if disp is None:
        if pool=='comparable' and cv in S['prim']: disp,reason='belongs_to_primary','conversation_id %s is ROOT or a primary quote-tree conversation'%cv
        elif pool=='primary' and not P['trees_of'](pid): disp,reason='excluded_other_conversation','conversation_id %s != ROOT and post not in a primary quote tree'%cv
        elif pool=='comparable' and not (WS<=(p.get('created_at') or '')[:19]<WE): disp,reason='excluded_outside_window','created_at outside comparable window'
        elif pool=='comparable' and cv not in ENRC and not C.enriched(pid): disp,reason='not_enriched_budget','conversation %s beyond first 4 conversations of its query; post not looked up'%cv
        elif is_grok(p):
            par=parent(p)
            if par is None: disp,reason='excluded_no_grok_reply_retrieved','Grok post with no replied_to reference'
            elif par not in C.P: disp,reason='unresolved','replied_to parent %s not retrieved'%par
            elif is_grok(C.P[par]): disp,reason='excluded_grok_to_grok','replied_to parent author_id is Grok'
            else: disp,reason='excluded_human_to_human','replied_to parent fails MENTIONS_GROK and REPLIES_TO_GROK'
        else:
            hp=C.P.get(parent(p) or '')
            q=mentions_grok(p) or p.get('in_reply_to_user_id')==G or (hp is not None and is_grok(hp))
            if q: disp,reason='excluded_no_grok_reply_retrieved','no retrieved Grok post with replied_to == this post'
            else: disp,reason='excluded_human_to_human','fails MENTIONS_GROK and REPLIES_TO_GROK'
    hits.append(dict(call_id=c,post_id=pid,rank=rank,pool=pool,disposition=disp,reason=reason))
    if not disp.startswith('included') and disp!='duplicate_already_included':
        miss_lines.append((pid,c,qstr(c).split(' ',1)[1] if ' ' in qstr(c) else qstr(c),disp+': '+reason))
dump('hit_log.jsonl',hits)
# ---- trees
TREES=[]
tlist=['primary']+['quote_'+q for q in sorted(P['kept_q'],key=int)]+['comparable_'+r for r in sorted(S['roots'],key=int)]
bn=0
def handle_of(pid): return REC[pid]['author_handle'] if pid in REC else None
for t in tlist:
    nodes=sorted([pid for pid in REC if t in REC[pid]['tree_ids']],key=int)
    root=ROOT if t=='primary' else t.split('_',1)[1]
    ns=set(nodes)
    edges=[];kids=collections.defaultdict(list);haspar=set()
    for n in nodes:
        par=REC[n]['in_reply_to_post_id']
        if par and par in ns and n!=root: edges.append(dict(parent=par,child=n,edge_source='tool_field'));kids[par].append(n);haspar.add(n)
    orphans=[n for n in nodes if n!=root and n not in haspar]
    chain_complete=root in REC and REC[root]['status']=='retrieved' and not orphans
    br=[]
    for leaf in nodes:
        if kids.get(leaf): continue
        path=[leaf];cur=leaf
        while cur in haspar:
            cur=REC[cur]['in_reply_to_post_id'];path.append(cur)
        path.reverse()
        gr=[]
        for gid in path:
            if gid in EXALL and EXALL[gid] in path:
                chn,comp,stop=C.chain(gid)
                pc=None;h=C.P[EXALL[gid]].get('author_id')
                for a in chn[1:]:
                    if a not in C.P: pc=None;break
                    if not is_grok(C.P[a]): pc=(C.P[a].get('author_id')!=h);break
                gr.append(dict(grok_post_id=gid,reconstructed_ancestor_chain=list(reversed(chn)),ancestor_chain_complete=comp,actual_model_context='unknown',
                    prompting_human=handle_of(EXALL[gid]),participant_changed=pc))
        if gr:
            bn+=1;br.append(dict(branch_id='B%04d'%bn,tree=t,post_ids_in_order=path,grok_replies=gr))
    TREES.append(dict(tree=t,root_post_id=root,chain_complete=chain_complete,nodes=nodes,edges=edges,orphans=orphans,branches=br))
json.dump(TREES,open(OUT/'conversation_tree.json','w'),indent=1,ensure_ascii=False)
# ---- unique post index
ret=[r['post_id'] for r in records if r['status']=='retrieved'];unr=[r['post_id'] for r in records if r['status']!='retrieved']
gr_ids=sorted({g for g in EXALL if REC.get(g,{}).get('post_role')=='exchange'},key=int)
def scope_of(pid): return 'primary' if pid in PRIM_IDS else 'comparable'
summ=[dict(tree=T['tree'],nodes=len(T['nodes']),edges=len(T['edges']),orphans=len(T['orphans']),branches=len(T['branches']),
    unique_grok_replies_in_branches=len({g['grok_post_id'] for b in T['branches'] for g in b['grok_replies']}),chain_complete=T['chain_complete']) for T in TREES]
bc=collections.Counter(T['tree'].split('_')[0] for T in TREES for b in T['branches'])
idx=dict(note='post ids are platform ids from tool output; call ids (R###) are local capture ids',ordering='ascending numeric post_id',
    all_post_ids=[r['post_id'] for r in records],retrieved_post_ids=ret,referenced_not_retrieved_post_ids=unr,unique_grok_reply_ids=gr_ids,
    counts=dict(unique_posts_retrieved=len(ret),posts_referenced_not_retrieved=len(unr),unique_grok_replies=len(gr_ids),
        unique_grok_replies_primary=len([g for g in gr_ids if g in PRIM_IDS]),unique_grok_replies_comparable=len([g for g in gr_ids if g not in PRIM_IDS]),
        branches_primary=bc['primary'],branches_quote=bc['quote'],branches_comparable=bc['comparable'],independent_comparable_roots=len(S['roots']),
        enriched_comparable_roots=len(S['roots']&ENRC),
        role_counts={k:dict(collections.Counter(r['post_role'] for r in records if scope_of(r['post_id'])==k)) for k in ('primary','comparable')}),
    tree_summaries=summ)
json.dump(idx,open(OUT/'unique_post_index.json','w'),indent=1)
# ---- retrieval log (final)
firstret={};firstref={}
for c in calls:
    o=RAWO[c]
for pid,vs in C.versions.items():
    firstret[pid]=min((v['cid'] for v in vs),key=cid_n)
for u in unr:
    cs=sorted(refcall.get(u,set())|{v['cid'] for k in root_obs.get(u,()) for v in C.versions[k]},key=cid_n)
    if cs: firstref[u]=cs[0]
with open(OUT/'retrieval_log.jsonl','w') as f:
    for c in calls:
        d=dict(C.rlog[c])
        got={v_pid for v_pid,vs in C.versions.items() for v in vs if v['cid']==c}
        incl=sorted([p for p in got if p in REC and REC[p]['status']=='retrieved' and REC[p]['post_role']!='unresolved'],key=int)
        d['new_qualifying_post_ids']=[p for p in incl if firstret[p]==c]
        d['duplicate_post_ids']=[p for p in incl if firstret[p]!=c]
        d['unresolved_post_ids']=sorted([u for u,fc in firstref.items() if fc==c],key=int)
        d['limitations']=(d.get('limitations') or '')+' new_qualifying = included posts first returned by this call; duplicate = included posts returned earlier; unresolved = referenced_not_retrieved ids first referenced here.'
        f.write(json.dumps(d,ensure_ascii=False)+'\n')
# ---- quote_count>0 Grok replies with no quoted lookup
qt_targets=set(qt_target.values())
qc_unlooked=sorted([g for g in P['ex'] if ((C.P[g].get('public_metrics') or {}).get('quote_count') or 0)>0 and g not in qt_targets],key=int)
# ---- next tokens left
used_tokens=set(re.findall(r'"pagination_token"\s*:\s*"([^"]+)"',' '.join(C.rlog[c]['query_or_operation'] for c in calls)))
tok_left=[(c,C.meta[c].get('next_token')) for c in calls if C.meta[c].get('next_token') and C.meta[c]['next_token'] not in used_tokens]
json.dump(dict(changed_refetch=changed_refetch,access_changed=access_changed,enr_failed=enr_failed,qc_unlooked=qc_unlooked,tok_left=tok_left,
    miss_lines=len(miss_lines),versions=nv,discrepancies=nd,counts=idx['counts'],id_errors=id_errors,
    disp={'%s|%s'%k:v for k,v in collections.Counter((h['pool'],h['disposition']) for h in hits).most_common()}),open(ST/'build_stats.json','w'),indent=1,default=list)
with open(OUT/'missing_or_unverified.txt','w') as f:
    f.write('# missing_or_unverified.txt  (tab-separated: post_id_or_call, query_or_operation, reason). Call ids R### are LOCAL capture ids.\n')
    f.write('\n## 1. Excluded hits (every hit not included; from hit_log.jsonl)\n')
    for pid,c,q,r in miss_lines: f.write('%s\t%s [%s]\t%s\n'%(pid,q,c,r))
    f.write('\n## 2. referenced_not_retrieved (in raw_corpus.jsonl with status referenced_not_retrieved)\n')
    for u in unr: f.write('%s\t-\treferenced_not_retrieved; %s\n'%(u,REC[u]['retrieval_notes']))
    f.write('\n## 3. enrichment_failed\n')
    for p in enr_failed: f.write('%s\t-\tenrichment_failed; %s\n'%(p,REC[p]['retrieval_notes']))
    for p,l in id_errors.items(): f.write('%s\t%s\tlookup error on requested id: %s\n'%(p,','.join(x[0] for x in l),'; '.join('%s %s'%(x[1],x[2]) for x in l)))
    f.write('\n## 4. Pagination tokens left unused (results beyond the page cap not retrieved)\n')
    for c,t in tok_left: f.write('%s\t%s\tnext_token left: %s\n'%(c,qstr(c).split(' ',1)[1][:300],t))
    f.write('\n## 5. Budget-not-run items\n')
    h5=json.load(open(ST/'p5_handles.json'))
    for i,h in enumerate(h5[50:],51): f.write('%s\tfrom:%s @grok (P5 handle %d)\tpass5_not_run_budget\n'%(h,h,i))
    f.write('-\tP1 conversation_id:ROOT pagination\t13 of 40 approved P1 calls unused (P1 used 25+gate pages; see collection_notes)\n')
    for g in qc_unlooked: f.write('%s\tget_posts_quoted_posts (not run)\tGrok reply with public_metrics.quote_count > 0; quoted-post lookup not run (cap 8/8 used)\n'%g)
    f.write('\n## 6. Re-fetch changes (P6/P9) and access_changed\n')
    for pid,a,b,d in changed_refetch: f.write('%s\t%s vs %s\tchanged_at_refetch: %s\n'%(pid,a,b,','.join(d)))
    for pid,rc in access_changed: f.write('%s\t%s\taccess_changed: requested at re-fetch, not returned; original capture kept\n'%(pid,rc))
    f.write('\n## 7. Comparable conversations not enriched (beyond first 4 per query): pair evidence only, ancestors not fetched\n')
    ne=sorted({C.P[g].get('conversation_id') for g in S['ex'] if C.P[g].get('conversation_id') not in ENRC},key=int)
    for r in ne: f.write('%s\t-\tnot_enriched_budget: conversation search not run; root %s\n'%(r,'referenced_not_retrieved' if r not in C.P else 'retrieved via includes/hit'))
print(json.dumps(dict(records=len(records),counts=idx['counts'],versions=nv,discrepancies=nd,hits=len(hits),miss=len(miss_lines),
    changed=len(changed_refetch),access=len(access_changed),enr_failed=len(enr_failed),qc=len(qc_unlooked),tok=len(tok_left)),indent=0))
