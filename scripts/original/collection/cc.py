#!/usr/bin/env python3
"""cc.py CAT PASS TOOL ARGS_JSON SRC_BASENAME [NOTE]
Auto-assigns next local call id, captures raw byte-exact (via capture.py), records category budget usage,
prints compact summary, paces 3 s, writes pace timestamp, prints HALT flags."""
import sys, json, subprocess, time, datetime, re
from pathlib import Path
R=Path('/workspace/grok-corpus'); ST=R/'state'
ASSETS='/cursor/stores/user/grok-bot/agents/f7da730b-da8f-4a67-a877-29f468d857d2/assets/'
cat,pas,tool,args,src=sys.argv[1:6]; note=sys.argv[6] if len(sys.argv)>6 else ''
ids=[json.loads(l)['call_id'] for l in open(R/'raw_manifest.jsonl')]
cid='R%03d'%(max(int(i[1:]) for i in ids)+1)
before=(ST/'last_pace.txt').read_text().strip()
method={'search_posts_all':'x_search','get_posts_by_ids':'other (get_posts_by_ids batch lookup)','get_posts_quoted_posts':'other (get_posts_quoted_posts)'}.get(tool,'other')
a=json.loads(args); a['fields']='section 2.5 set (v3 A1)'
lim=f"[{cat}] {note} Before-call timestamp = pacing timestamp printed before the call."
p=subprocess.run(['python3',str(R/'scripts/capture.py'),cid,pas,method,tool,json.dumps(a),ASSETS+src,before,lim],capture_output=True,text=True)
if p.returncode: print('CAPTURE_ERROR',p.stderr[-800:]); sys.exit(1)
o=json.loads(p.stdout.strip().splitlines()[-1])
nt=(o.get('meta') or {}).get('next_token')
ft=o.get('footer') or {}
with open(ST/'calls.tsv','a') as f: f.write('\t'.join([cid,cat,pas,tool,a.get('query',a.get('id','batch')),str(o['result_count']),nt or '',str(ft.get('day_left'))])+'\n')
# budget usage per category
use={}
for l in open(ST/'calls.tsv'):
    c=l.split('\t')[1]; use[c]=use.get(c,0)+1
errs=o.get('errors')
print(json.dumps(dict(call=cid,cat=cat,n=o['result_count'],next=nt,day=ft.get('day_left'),min=ft.get('minute_left'),err=(len(errs) if errs else 0),used_cat=use[cat],total_bulk=sum(use.values()))))
if ft.get('day_left') is not None and ft['day_left']<150: print('HALT: daily reserve')
if ft.get('minute_left') is not None and ft['minute_left']<=3:
    reset=datetime.datetime.strptime(ft['minute_reset'][:19],'%Y-%m-%dT%H:%M:%S').replace(tzinfo=datetime.timezone.utc)
    w=max(0,(reset-datetime.datetime.now(datetime.timezone.utc)).total_seconds())+2; time.sleep(w)
time.sleep(3)
ts=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'); (ST/'last_pace.txt').write_text(ts); print('pace',ts)
