#!/usr/bin/env python3
"""enr.py POOL(primary|comparable) [record CALLID]
 next: prints JSON {ids:[<=75 ascending pending]} for pool; 'record' marks a batch's ids as attempted."""
import sys,json;sys.path.insert(0,'/workspace/grok-corpus/scripts')
from ids import load,data
from pathlib import Path
R=Path('/workspace/grok-corpus');ST=R/'state'
AT=ST/'enr_attempted.json'
att=json.loads(AT.read_text()) if AT.exists() else {}
GATE_P=['R002','R003','R004','R005','R007','R008','R009','R010','R011','R012','R013','R014'];GATE_C=['R015','R016']
cats={l.split('\t')[0]:l.split('\t')[1] for l in open(ST/'calls.tsv')}
tools={json.loads(l)['call_id']:json.loads(l)['tool'] for l in open(R/'raw_manifest.jsonl')}
def pool(p):
    cs=[c for c,t in tools.items() if t=='search_posts_all' and ((c in GATE_P) if p=='primary' else (c in GATE_C)) ]
    cs+=[c for c,t in tools.items() if t=='search_posts_all' and c in cats and ((not cats[c].startswith('C')) if p=='primary' else cats[c].startswith('C'))]
    s=set()
    for c in cs:
        for x in data(load(int(c[1:]))): s.add(x['id'])
    return s
def looked():
    s=set()
    for c,t in tools.items():
        if t in('get_posts_by_ids','get_posts_by_id'):
            for x in data(load(int(c[1:]))): s.add(x['id'])
    for v in att.values(): s|=set(v)
    return s
if sys.argv[2:3]==['record']:
    att[sys.argv[3]]=json.loads((ST/'enr_pending.json').read_text()); AT.write_text(json.dumps(att)); print('recorded',sys.argv[3],len(att[sys.argv[3]]))
else:
    extra=set(json.loads(sys.argv[2])) if len(sys.argv)>2 else set()
    pend=sorted((pool(sys.argv[1])|extra)-looked(),key=int)
    b=pend[:75]; (ST/'enr_pending.json').write_text(json.dumps(b))
    print(json.dumps({'pending_total':len(pend),'batch':len(b)})); print(json.dumps(b))
