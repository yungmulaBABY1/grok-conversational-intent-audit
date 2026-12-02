"""Shared loading + mechanical rules (v2 2.9 / v3). No interpretation."""
import sys,json
sys.path.insert(0,'/workspace/grok-corpus/scripts')
from ids import load
from pathlib import Path
R=Path('/workspace/grok-corpus');ST=R/'state'
G='1720665183188922368';ROOT='2127705002428735877';ANCHOR='2127937058551337235'
T_GATE='2026-12-02T05:55:57'
LOOKUP=('get_posts_by_ids','get_posts_by_id')
def norm(p):
    """normalized copy: field-name normalisation only (raw kept separately)"""
    q=dict(p)
    if 'referenced_posts' in q and 'referenced_tweets' not in q: q['referenced_tweets']=q.pop('referenced_posts')
    if 'edit_history_post_ids' in q and 'edit_history_tweet_ids' not in q: q['edit_history_tweet_ids']=q.pop('edit_history_post_ids')
    if 'note_post' in q and 'note_tweet' not in q: q['note_tweet']=q.pop('note_post')
    return q
def refs(p): return p.get('referenced_tweets') or []
def parent(p):
    for r in refs(p):
        if r.get('type')=='replied_to': return r['id']
def quoted(p):
    for r in refs(p):
        if r.get('type')=='quoted': return r['id']
def mentions(p): return [m.get('username') for m in ((p.get('entities') or {}).get('mentions') or [])]
def mentions_grok(p): return any((u or '').lower()=='grok' for u in mentions(p))
class Corpus:
    def __init__(s):
        s.man=[json.loads(l) for l in open(R/'raw_manifest.jsonl')]
        s.tool={m['call_id']:m['tool'] for m in s.man}
        s.cat={};s.query={}
        for l in open(ST/'calls.tsv'):
            f=l.rstrip('\n').split('\t'); s.cat[f[0]]=f[1]; s.query[f[0]]=f[4]
        s.rlog={}
        for l in open(R/'retrieval_log.jsonl'):
            d=json.loads(l); s.rlog.setdefault(d['call_id'],d)
        s.versions={}   # pid -> list of version dicts in call order
        s.hits=[]       # (cid, pid, rank)
        s.users={};s.media={};s.errors={};s.notfound={};s.meta={}
        for m in s.man:
            c=m['call_id'];o=load(int(c[1:]))
            d=o.get('data') or [];d=[d] if isinstance(d,dict) else d
            inc=o.get('includes') or {}
            s.meta[c]=o.get('meta') or {}
            for u in inc.get('users') or []: s.users.setdefault(u['id'],u['username'])
            for x in inc.get('media') or []: s.media.setdefault(x['media_key'],x)
            s.errors[c]=o.get('errors') or []
            for e in s.errors[c]:
                if e.get('resource_type') in ('post','tweet'):
                    s.notfound.setdefault(e.get('resource_id') or e.get('value'),[]).append((c,e.get('parameter'),e.get('title')))
            for i,p in enumerate(d):
                s.versions.setdefault(p['id'],[]).append(dict(cid=c,tool=s.tool[c],source='data',rank=i+1,raw=p,n=norm(p)))
                if s.tool[c] not in LOOKUP: s.hits.append((c,p['id'],i+1))
            for p in (inc.get('posts') or [])+(inc.get('tweets') or []):
                s.versions.setdefault(p['id'],[]).append(dict(cid=c,tool=s.tool[c],source='includes',rank=None,raw=p,n=norm(p)))
        s.chosen={}
        for pid,vs in s.versions.items():
            pri=lambda v:(0 if (v['tool'] in LOOKUP and v['source']=='data') else 1 if v['tool'] in LOOKUP else 2 if v['source']=='data' else 3)
            s.chosen[pid]=sorted(vs,key=lambda v:(pri(v),int(v['cid'][1:])))[0]
        s.P={pid:v['n'] for pid,v in s.chosen.items()}
        s.children={}
        for pid,p in s.P.items():
            pp=parent(p)
            if pp: s.children.setdefault(pp,[]).append(pid)
    def enriched(s,pid): return s.chosen[pid]['tool'] in LOOKUP and s.chosen[pid]['source']=='data'
    def chain(s,pid):
        """ancestor ids from immediate parent upward; returns (list, complete, stop_id)"""
        out=[];cur=s.P.get(pid);seen=set()
        while cur is not None:
            pp=parent(cur)
            if pp is None: return out,True,None
            if pp in seen: return out,False,pp
            seen.add(pp);out.append(pp)
            if pp not in s.P: return out,False,pp
            cur=s.P[pp]
        return out,False,None
    def handle(s,pid):
        p=s.P.get(pid)
        return s.users.get(p.get('author_id')) if p else None
    def exchanges(s,scope):
        """scope(pid)->bool. returns dict G->H for GROK_REPLY(G,H) with H qualifying, plus diagnostics"""
        ex={};diag={'grok_parent_grok':[],'parent_unretrieved':[],'parent_not_qualifying':[]}
        for gid,g in s.P.items():
            if g.get('author_id')!=G or not scope(gid): continue
            h=parent(g)
            if h is None: continue
            if h not in s.P: diag['parent_unretrieved'].append(gid);continue
            H=s.P[h]
            if H.get('author_id')==G: diag['grok_parent_grok'].append(gid);continue
            hp=s.P.get(parent(H) or '')
            if mentions_grok(H) or H.get('in_reply_to_user_id')==G or (hp is not None and hp.get('author_id')==G): ex[gid]=h
            else: diag['parent_not_qualifying'].append(gid)
        return ex,diag
