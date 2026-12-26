"""Silence before a spoken line for each number of passes, and whether Whisper understands it."""
import time,threading,numpy as np
from localdive.voice.tts import load_tts
from localdive.voice.stt import load_stt
class K:
    def begin(s): s.t=time.time(); s.f=0; s.c=[]; s.e=threading.Event()
    def enqueue(s,x,r): s.f=s.f or time.time()-s.t; s.c.append(x); s.r=r
    def end(s): s.e.set()
    def drain(s): s.e.wait(30)
    def stop(s): pass
k=K(); v=load_tts('tts-supertonic-3',player=k,num_threads=2,language='en'); w=load_stt('stt-whisper-base',language='en'); print('steps set by localdive:',v.num_steps)
for steps in (8,5,4,3,2):
    v.num_steps=steps
    for l in ('Yes, I opened the folder for you.','I need your approval to run this command on your computer.'):
        v.speak(l); f=k.f; x=np.concatenate(k.c); print(steps,'%.2fs'%f,'loud %.3f'%x.std(),'|',w.transcribe(np.interp(np.arange(0,len(x),k.r/16000),np.arange(len(x)),x).astype(np.float32),16000),flush=True)
