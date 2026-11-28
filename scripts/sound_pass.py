#!/usr/bin/env python3
"""Build an event-timed stereo SFX stem from licensed recordings; no generation API."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
from scipy.io import wavfile

SR = 48000

def decode(path):
    data = subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-ar',str(SR),'-ac','2','-f','f32le','pipe:1'])
    return np.frombuffer(data,np.float32).reshape(-1,2).astype(np.float64)

def peaking_eq(audio, frequency=2600, q=.8, gain_db=-5):
    a=10**(gain_db/40);w=2*np.pi*frequency/SR;alpha=np.sin(w)/(2*q)
    b=np.array([1+alpha*a,-2*np.cos(w),1-alpha*a]);den=np.array([1+alpha/a,-2*np.cos(w),1-alpha/a])
    return signal.lfilter(b/den[0],den/den[0],audio,axis=0)

def render(cue_path, output, duration, report_path):
    config=json.loads(cue_path.read_text());stem=np.zeros((round(duration*SR),2),np.float64);reports=[]
    for cue in config['cues']:
        file=(cue_path.parent/cue['asset']).resolve()
        audio=decode(file)
        if 'duration' in cue:
            audio=signal.resample(audio,max(16,round(cue['duration']*SR)),axis=0)
        role=cue['type'];hp=70 if role=='impact' else 180;lp=2500 if role=='impact' else 7200
        sos=signal.butter(2,[hp,lp],btype='bandpass',fs=SR,output='sos');audio=signal.sosfilt(sos,audio,axis=0)
        audio=peaking_eq(audio,gain_db=cue.get('speech_notch_db',-4))
        fadein=min(round((.0005 if role in ['click','tick'] else .003)*SR),len(audio)//4)
        fadeout=min(round((.003 if role=='tick' else .02)*SR),len(audio)//3)
        audio[:fadein]*=np.linspace(0,1,fadein)[:,None];audio[-fadeout:]*=np.linspace(1,0,fadeout)[:,None]
        peak=np.abs(audio).max()
        if not peak>1e-8:raise ValueError(f'Silent SFX: {file}')
        audio*=10**(cue['peak_dbfs']/20)/peak
        # Keep modest recorded stereo width; never remove the sound in mono.
        pan=float(cue.get('pan',0));audio[:,0]*=min(1,1-pan);audio[:,1]*=min(1,1+pan)
        env=np.sqrt(np.maximum(0,uniform_filter1d(np.mean(audio**2,axis=1),max(1,round(.006*SR)),mode='constant')))
        anchor=int(env.argmax()) if cue.get('align','onset')=='peak' else 0
        start=round(cue['time']*SR)-anchor
        lo=max(0,start);hi=min(len(stem),start+len(audio))
        if hi<=lo:raise ValueError(f'Cue outside body: {cue}')
        stem[lo:hi]+=audio[lo-start:hi-start]
        reports.append({**cue,'asset_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'start':start/SR,'peak_at':(start+int(env.argmax()))/SR,'end':(start+len(audio))/SR,'alignment_error_ms':((start+anchor)/SR-cue['time'])*1000,'source_sample_count':len(audio)})
    assert np.isfinite(stem).all()
    if abs(stem).max()>=1:raise ValueError('SFX stem clips; reduce cue gains')
    output.parent.mkdir(parents=True,exist_ok=True);wavfile.write(output,SR,stem.astype(np.float32))
    result={'sample_rate':SR,'duration':duration,'peak_dbfs':float(20*np.log10(max(1e-12,np.abs(stem).max()))),'cues':reports,'note':'Recorded-file edits measured only; no subjective listening or model classification.'}
    report_path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'cues':len(reports),'stem':str(output),'peak_dbfs':round(result['peak_dbfs'],2)}))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cues',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--duration',type=float,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    render(a.cues.resolve(),a.out.resolve(),a.duration,a.report.resolve())
