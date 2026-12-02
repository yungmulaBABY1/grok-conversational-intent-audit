#!/usr/bin/env python3
"""Follow ONLY explicit in_reply_to_status_id_str links upward from the A1 nearest missing parent
(2123762185470185701) toward the stated actual root 2123753301305131155. Cap: 15 additional unique
lookups beyond the listed 15 IDs. No siblings, no replies, no search. Writes ancestor_walk_log.jsonl."""
import json, sys, time
sys.path.insert(0, '/workspace/comparable-verification/package/scripts')
from fetch_embed import fetch
P='/workspace/comparable-verification/package'
LISTED=set(open(f'{P}/listed15_ids.txt').read().split())
ROOT='2123753301305131155'; START='2123762185470185701'; CAP=15
start=json.load(open(f'{P}/raw/embed/C0001_syndication_{START}.body'))
nxt=start.get('in_reply_to_status_id_str'); used=[]; log=open(f'{P}/ancestor_walk_log.jsonl','w')
log.write(json.dumps({'step':0,'post_id':START,'source':'listed15 capture C0001','parent_link':nxt})+'\n')
result='incomplete'
while True:
    if nxt is None: result='incomplete_no_parent_link_returned'; break
    if nxt==ROOT: result='complete_reached_stated_root'; break
    if nxt in LISTED: result=f'reached_listed_id_{nxt}'; break
    if len(used)>=CAP: result='incomplete_cap_reached'; break
    back=5
    while True:
        rec,b=fetch(nxt,'ancestor')
        if rec['http_status']=='429': time.sleep(back); back=min(back*2,300); continue
        break
    used.append(nxt)
    try: d=json.loads(b); par=d.get('in_reply_to_status_id_str') if d.get('__typename')=='Tweet' and d.get('id_str')==nxt else None; ok=d.get('__typename')=='Tweet'
    except Exception: par=None; ok=False
    log.write(json.dumps({'step':len(used),'post_id':nxt,'capture':rec['local_capture_id'],'http_status':rec['http_status'],'tweet_returned':ok,'parent_link':par})+'\n')
    print(rec['local_capture_id'],nxt,rec['http_status'],'parent->',par,flush=True)
    if not ok: result='incomplete_ancestor_inaccessible'; break
    nxt=par
    time.sleep(1.1)
log.write(json.dumps({'result':result,'additional_unique_lookups_used':len(used),'cap':CAP,'ids':used})+'\n'); log.close()
print(result,len(used),used)
