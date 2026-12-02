#!/usr/bin/env python3
"""Download root-post media (highest-bitrate MP4 variant + poster) exactly as listed in the embed response.
Raw bytes + headers saved; UTC timestamps; sha256 in media_manifest.jsonl. No transcoding of the originals."""
import json, subprocess, hashlib, datetime, os, sys
P='/workspace/comparable-verification/package'; OUT=f'{P}/raw/media'; MAN=f'{P}/media_manifest.jsonl'
ROOTS={'A1':('C0000','2123753301305131155'),'A2':('C0005','2121706653355503805'),'A3':('C0008','2123507336253743234')}
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
m=open(MAN,'a')
for case,(cap,pid) in ROOTS.items():
    d=json.load(open(f'{P}/raw/embed/{cap}_syndication_{pid}.body'))
    for md in d.get('mediaDetails') or []:
        mp4=[v for v in md['video_info']['variants'] if v['content_type']=='video/mp4']
        best=max(mp4,key=lambda v:v.get('bitrate',0))
        for kind,url in (('video',best['url']),('poster',md['media_url_https'])):
            ext='mp4' if kind=='video' else 'jpg'
            fn=f'{OUT}/{case}_{pid}_{kind}.{ext}'; hn=fn+'.headers'
            t0=now(); r=subprocess.run(['curl','-sL','-A','Mozilla/5.0','-D',hn,'-o',fn,'-w','%{http_code}','--max-time','120',url],capture_output=True,text=True); t1=now()
            rec={'case':case,'post_id':pid,'source_capture':cap,'kind':kind,'media_type':md['type'],'url':url,
                 'variant_bitrate':best.get('bitrate') if kind=='video' else None,'duration_millis':md['video_info'].get('duration_millis'),
                 'ext_media_availability':md.get('ext_media_availability'),'request_started_utc':t0,'response_received_utc':t1,
                 'http_status':r.stdout.strip(),'file':os.path.relpath(fn,P),'bytes':os.path.getsize(fn) if os.path.exists(fn) else 0,
                 'sha256':sha(fn) if os.path.exists(fn) else None,'headers_file':os.path.relpath(hn,P),'headers_sha256':sha(hn) if os.path.exists(hn) else None}
            m.write(json.dumps(rec)+'\n'); print(case,kind,rec['http_status'],rec['bytes'],rec['sha256'])
