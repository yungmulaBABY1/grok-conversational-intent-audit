#!/usr/bin/env python3
"""Fetch X syndication embed JSON (cdn.syndication.twimg.com/tweet-result) for post IDs.
Adapted unchanged in method from /workspace/grok-final16/scripts/fetch_embed.py (paths and capture-ID prefix only).
Raw body + headers saved byte-exact; UTC timestamps; sha256 recorded in raw_manifest.jsonl.
Usage: fetch_embed.py <phase> <id> [<id> ...]   phases: listed15 | ancestor | media"""
import sys, subprocess, hashlib, json, time, datetime, os
P='/workspace/comparable-verification/package'
OUT=f'{P}/raw/embed'; MAN=f'{P}/raw_manifest.jsonl'
def seq():
    return sum(1 for _ in open(MAN)) if os.path.exists(MAN) else 0
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
def fetch(pid, phase, token='a'):
    vid=f'C{seq():04d}'
    url=f'https://cdn.syndication.twimg.com/tweet-result?id={pid}&token={token}'
    fn=f'{OUT}/{vid}_syndication_{pid}.body'; hn=f'{OUT}/{vid}_syndication_{pid}.headers'
    t0=now()
    r=subprocess.run(['curl','-s','-A','Mozilla/5.0','-D',hn,'-o',fn,'-w','%{http_code}','--max-time','30',url],capture_output=True,text=True)
    t1=now()
    b=open(fn,'rb').read() if os.path.exists(fn) else b''
    rec={'local_capture_id':vid,'channel':'embed_syndication','phase':phase,'post_id':pid,'url':url,
         'request_started_utc':t0,'response_received_utc':t1,'http_status':r.stdout.strip(),'curl_exit':r.returncode,
         'body_file':'raw/embed/'+os.path.basename(fn),'body_bytes':len(b),'body_sha256':hashlib.sha256(b).hexdigest(),
         'headers_file':'raw/embed/'+os.path.basename(hn),
         'headers_sha256':hashlib.sha256(open(hn,'rb').read()).hexdigest() if os.path.exists(hn) else None}
    with open(MAN,'a') as f: f.write(json.dumps(rec)+'\n')
    return rec,b
if __name__=='__main__':
    phase=sys.argv[1]
    for pid in sys.argv[2:]:
        back=5
        while True:
            rec,b=fetch(pid,phase)
            if rec['http_status']=='429':
                print('429 backoff',back,flush=True); time.sleep(back); back=min(back*2,300); continue
            break
        print(rec['local_capture_id'],pid,rec['http_status'],rec['body_bytes'],flush=True)
        time.sleep(1.1)
