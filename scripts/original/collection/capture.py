#!/usr/bin/env python3
"""Capture helper. Copies a tool-output file byte-exact into raw/, hashes it, appends manifest,
retrieval_log and rate_limit_log entries, prints a compact summary. Never edits raw bytes."""
import sys, json, re, hashlib, shutil, datetime, os
from pathlib import Path
ROOT=Path('/workspace/grok-corpus'); RAW=ROOT/'raw'
def utcnow(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
def parse(b):
    s=b.decode('utf-8')
    i=s.find('{'); 
    obj,end=json.JSONDecoder(strict=False).raw_decode(s[i:])
    return obj, s[i+end:]
def footer(tail):
    m=re.search(r'X reads left for this user: (\d+) of (\d+) this minute \(resets at ([^)]+)\), (\d+) of (\d+) today \(resets at ([^)]+)\)',tail)
    if not m: return None
    return dict(minute_left=int(m[1]),minute_limit=int(m[2]),minute_reset=m[3],day_left=int(m[4]),day_limit=int(m[5]),day_reset=m[6])
def main():
    call_id,pass_no,method,tool,args_json,src,before_ts,limitations=sys.argv[1:9]
    src=Path(src); b=src.read_bytes(); stub=None
    m=re.search(rb'Full text: (/[^\s]+?\.txt)', b)
    if m and b'omitted' in b:
        full=Path(m.group(1).decode())
        if full.exists():
            stub=src; (RAW/f'{call_id}.stub.txt').write_bytes(b); src=full; b=src.read_bytes()
    dst=RAW/f'{call_id}.json'; shutil.copyfile(src,dst); assert dst.read_bytes()==b
    sha=hashlib.sha256(b).hexdigest()
    mt=datetime.datetime.fromtimestamp(src.stat().st_mtime,datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
    obj,tail=parse(b); ft=footer(tail)
    data=obj.get('data'); 
    items=data if isinstance(data,list) else ([data] if isinstance(data,dict) else [])
    ids=[d.get('id') for d in items]
    meta=obj.get('meta',{})
    errs=obj.get('errors')
    man=dict(call_id=call_id,id_scope='local',path=str(dst),bytes=len(b),sha256=sha,namespace='x',tool=tool,
             arguments_sha256=hashlib.sha256(args_json.encode()).hexdigest(),utc_timestamp_before_call=before_ts,
             source_file_mtime_utc=mt,source_store_path=str(src),truncated_display_stub=(str(RAW/f'{call_id}.stub.txt') if stub else None),truncated_display_stub_sha256=(hashlib.sha256((RAW/f'{call_id}.stub.txt').read_bytes()).hexdigest() if stub else None))
    with open(ROOT/'raw_manifest.jsonl','a') as f: f.write(json.dumps(man)+'\n')
    log=dict(call_id=call_id,pass_number=int(pass_no),timestamp=before_ts,method=method,
             query_or_operation=f'{tool} '+args_json,raw_output=str(dst),result_count=len(items),
             new_qualifying_post_ids=[],duplicate_post_ids=[],unresolved_post_ids=[e.get('value') or e.get('resource_id') for e in (errs or []) if isinstance(e,dict)],
             limitations='call_id is a local capture ID, not a platform call ID. '+limitations+(' Host notes in raw output: '+' | '.join(l.strip() for l in tail.split('\n') if l.strip() and not l.strip().startswith('</cursor') and not l.strip().startswith('X reads left')) if [l for l in tail.split('\n') if l.strip() and not l.strip().startswith('</cursor') and not l.strip().startswith('X reads left')] else ''))
    with open(ROOT/'retrieval_log.jsonl','a') as f: f.write(json.dumps(log)+'\n')
    rl=dict(call_id=call_id,footer=ft,source_file_mtime_utc=mt)
    with open(ROOT/'rate_limit_log.jsonl','a') as f: f.write(json.dumps(rl)+'\n')
    print(json.dumps(dict(call_id=call_id,bytes=len(b),sha256=sha,result_count=len(items),first_ids=ids[:3],last_id=ids[-1] if ids else None,
          meta=meta,errors=errs,footer=ft,top_keys=list(obj.keys()))))
if __name__=='__main__': main()
