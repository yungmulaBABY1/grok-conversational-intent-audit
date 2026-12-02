import sys,json;sys.path.insert(0,'/workspace/grok-corpus/scripts')
from ids import load,data
n=int(sys.argv[1]);tgt=sys.argv[2];TG='2026-12-02T05:55:57'
o=load(n);q=[];other=0;late=0
for p in data(o):
    rs=p.get('referenced_tweets') or p.get('referenced_posts') or []
    if any(r.get('type')=='quoted' and r.get('id')==tgt for r in rs):
        if p['created_at'][:19]>=TG: late+=1
        else: q.append((p['id'],p.get('conversation_id'),(p.get('public_metrics') or {}).get('reply_count'),p.get('author_id')))
    else: other+=1
print(json.dumps({'n':len(data(o)),'quotes_in_window':len(q),'not_quote':other,'after_TGATE':late,'next':(o.get('meta') or {}).get('next_token')}))
for x in q: print(x)
