import sys,json;sys.path.insert(0,'/workspace/grok-corpus/scripts')
from scope import *
C=Corpus();S=comparable(C)
st=json.load(open(ST/'cq.json'));EC=set(st['enriched_convs'])
need=set()
for pid in S['exchange']:
    if C.P[pid].get('conversation_id') in EC:
        ch,complete,stop=C.chain(pid)
        if not complete and stop and stop not in C.P: need.add(stop)
need-=set(C.notfound); print('still need',sorted(need))
print('ex',len(S['ex']),'exch',len(S['exchange']),'ctx',len(S['context']),'unres',len(S['unresolved']),'roots',len(S['roots']))
inc=sorted(S['exchange']|S['context'],key=int);json.dump(inc,open(ST/'p9_ids.json','w'));print('P9 ids',len(inc))
