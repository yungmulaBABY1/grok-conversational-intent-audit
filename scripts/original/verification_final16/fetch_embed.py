#!/usr/bin/env python3
"""Fetch X syndication embed JSON for post IDs; save raw bodies byte-exact + manifest line.
Usage: fetch_embed.py <phase> <id> [<id> ...]   (phase: captest|bulk|retry)"""
import sys, subprocess, hashlib, json, time, datetime, os, math
OUT='/workspace/grok-final16/raw'; MAN='/workspace/grok-final16/raw_manifest.jsonl'
def calc_token(i):
    x=(int(i)/1e15)*math.pi
    # base36 of float
    digits='0123456789abcdefghijklmnopqrstuvwxyz'
    ip=int(x); fp=x-ip; s=''
    while True:
        s=digits[ip%36]+s; ip//=36
        if ip==0: break
    s+='.'
    for _ in range(12):
        fp*=36; d=int(fp); s+=digits[d]; fp-=d
    return s.replace('0','').replace('.','')
def seq():
    n=0
    if os.path.exists(MAN):
        n=sum(1 for _ in open(MAN))
    return n
def fetch(pid, phase, kind='syndication', token='a'):
    n=seq(); vid=f'V{n:04d}'
    if kind=='syndication':
        url=f'https://cdn.syndication.twimg.com/tweet-result?id={pid}&token={token}'
    else:
        url=f'https://publish.x.com/oembed?url=https://x.com/i/status/{pid}&omit_script=1'
    fn=f'{OUT}/{vid}_{kind}_{pid}.body'; hn=f'{OUT}/{vid}_{kind}_{pid}.headers'
    t0=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
    r=subprocess.run(['curl','-s','-A','Mozilla/5.0','-D',hn,'-o',fn,'-w','%{http_code}','--max-time','30',url],capture_output=True,text=True)
    t1=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
    code=r.stdout.strip(); b=open(fn,'rb').read() if os.path.exists(fn) else b''
    rec={'local_capture_id':vid,'phase':phase,'post_id':pid,'endpoint':kind,'url':url,'request_started_utc':t0,
         'response_received_utc':t1,'http_status':code,'curl_exit':r.returncode,'body_file':os.path.basename(fn),
         'body_bytes':len(b),'body_sha256':hashlib.sha256(b).hexdigest(),
         'headers_file':os.path.basename(hn),'headers_sha256':hashlib.sha256(open(hn,'rb').read()).hexdigest() if os.path.exists(hn) else None}
    with open(MAN,'a') as f: f.write(json.dumps(rec)+'\n')
    return rec,b
if __name__=='__main__':
    phase=sys.argv[1]; kind='syndication'
    ids=sys.argv[2:]
    if ids and ids[0] in ('--oembed',): kind='oembed'; ids=ids[1:]
    for pid in ids:
        back=5
        while True:
            rec,b=fetch(pid,phase,kind)
            if rec['http_status']=='429':
                print('429 backoff',back,flush=True); time.sleep(back); back=min(back*2,300); continue
            break
        print(rec['local_capture_id'],pid,rec['http_status'],rec['body_bytes'],flush=True)
        time.sleep(1.1)
