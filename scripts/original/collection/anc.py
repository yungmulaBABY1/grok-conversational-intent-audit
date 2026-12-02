#!/usr/bin/env python3
"""anc.py [pool primary|comparable] -> computes missing ancestor ids; writes state/enr_pending.json (<=75)"""
import sys,json;sys.path.insert(0,'/workspace/grok-corpus/scripts')
from ids import load,data
from pathlib import Path
R=Path('/workspace/grok-corpus');ST=R/'state'
tools={json.loads(l)['call_id']:json.loads(l)['tool'] for l in open(R/'raw_manifest.jsonl')}
cats={l.split('\t')[0]:l.split('\t')[1] for l in open(ST/'calls.tsv')}
def refs(p): return p.get('referenced_tweets') or p.get('referenced_posts') or []
def inc(o):
    i=o.get('includes') or {}; return (i.get('posts') or [])+(i.get('tweets') or [])
looked={};incl={};notfound=set();searchseen={}
for c,t in tools.items():
    o=load(int(c[1:]))
    for e in o.get('errors') or []:
        if e.get('resource_type')=='post' and 'Not Found' in (e.get('title') or ''): notfound.add(e.get('resource_id') or e.get('value'))
    for p in data(o):
        (looked if t in('get_posts_by_ids','get_posts_by_id') else searchseen)[p['id']]=p
    for p in inc(o): incl[p['id']]=p
att=json.loads((ST/'enr_attempted.json').read_text())
attempted=set(x for v in att.values() for x in v)
known={**incl,**searchseen,**looked}
conv=set(sys.argv[1].split(',')) if len(sys.argv)>1 else None
need=set();viainc=set()
for pid,p in known.items():
    if conv and p.get('conversation_id') not in conv: continue
    for r in refs(p):
        if r.get('type')=='replied_to':
            q=r['id']
            if q in looked or q in attempted or q in notfound: continue
            if q in incl: viainc.add(q)
            else: need.add(q)
# also parents of include-only objects chain naturally via known
print(json.dumps({'looked':len(looked),'includes_only_parents':len(viainc),'unknown_parents':len(need),'notfound':len(notfound)}))
pend=sorted(need|viainc,key=int)
(ST/'anc_all.json').write_text(json.dumps({'need':sorted(need,key=int),'viainc':sorted(viainc,key=int)}))
(ST/'enr_pending.json').write_text(json.dumps(pend[:75])); print(len(pend)); print(json.dumps(pend[:75]))
