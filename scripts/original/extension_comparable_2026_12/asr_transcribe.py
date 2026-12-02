#!/usr/bin/env python3
"""AUTOMATED speech-to-text of downloaded root-post video audio (faster-whisper). Output is an
AUTOMATED transcript, NOT human-verified; it is not author text and does not verify the video."""
import sys, json, hashlib, datetime, subprocess, numpy as np, importlib.metadata as md
from faster_whisper import WhisperModel
P='/workspace/comparable-verification/package'; MODEL='small'
m=WhisperModel(MODEL, device='cpu', compute_type='int8')
for case,pid in [('A1','2123753301305131155'),('A2','2121706653355503805'),('A3','2123507336253743234')]:
    f=f'{P}/raw/media/{case}_{pid}_video.mp4'
    pcm=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','16000','-f','s16le','-'],capture_output=True,check=True).stdout
    audio=np.frombuffer(pcm,np.int16).astype(np.float32)/32768.0
    segs,info=m.transcribe(audio, beam_size=5, vad_filter=False, temperature=0)
    segs=list(segs)
    out={'label':'AUTOMATED TRANSCRIPT - faster-whisper, NOT human-verified; not author text; does not verify the video',
         'case':case,'post_id':pid,'media_file':f'raw/media/{case}_{pid}_video.mp4','media_sha256':hashlib.sha256(open(f,'rb').read()).hexdigest(),
         'tool':f'faster-whisper {md.version("faster-whisper")}','model':MODEL,'compute_type':'int8','language_detected':info.language,
         'language_probability':info.language_probability,'run_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
         'segments':[{'start':round(s.start,2),'end':round(s.end,2),'text':s.text,'avg_logprob':round(s.avg_logprob,3),'no_speech_prob':round(s.no_speech_prob,3)} for s in segs]}
    json.dump(out,open(f'{P}/derived/asr/{case}_{pid}_asr.json','w'),ensure_ascii=False,indent=1)
    with open(f'{P}/derived/asr/{case}_{pid}_asr.txt','w') as t:
        t.write(out['label']+'\n'+f"{out['tool']} model={MODEL} lang={info.language} ({info.language_probability:.2f}) media_sha256={out['media_sha256']}\n\n")
        for s in out['segments']: t.write(f"[{s['start']:6.2f}-{s['end']:6.2f}] {s['text'].strip()}\n")
    print(case,len(segs),flush=True)
