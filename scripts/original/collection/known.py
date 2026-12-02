import sys,json;sys.path.insert(0,'/workspace/grok-corpus/scripts')
from ids import load,data
from pathlib import Path
R=Path('/workspace/grok-corpus')
G='1720665183188922368'
tools={json.loads(l)['call_id']:json.loads(l)['tool'] for l in open(R/'raw_manifest.jsonl')}
def refs(p): return p.get('referenced_tweets') or p.get('referenced_posts') or []
def parent(p):
    for r in refs(p):
        if r.get('type')=='replied_to': return r['id']
def mentions_grok(p): return any((m.get('username') or '').lower()=='grok' for m in ((p.get('entities') or {}).get('mentions') or []))
def lookups():
    L={}
    for c in sorted(tools):
        if tools[c] in('get_posts_by_ids','get_posts_by_id'):
            for p in data(load(int(c[1:]))): L.setdefault(p['id'],p)   # earliest lookup version
    return L
def included_grok(L,conv=None):
    out=[]
    for i,g in L.items():
        if g.get('author_id')!=G: continue
        if conv and g.get('conversation_id')!=conv: continue
        h=L.get(parent(g) or '')
        if not h or h.get('author_id')==G: continue
        hp=L.get(parent(h) or '')
        if mentions_grok(h) or h.get('in_reply_to_user_id')==G or (hp and hp.get('author_id')==G): out.append(i)
    return out
