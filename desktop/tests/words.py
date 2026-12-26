"""Single words in several voices, heard by both speech models."""
import threading,numpy as np
from localdive.voice.tts import load_tts
from localdive.voice.stt import load_stt
class K:
    def begin(s): s.c=[]; s.e=threading.Event()
    def enqueue(s,x,r): s.c.append(x); s.r=r
    def end(s): s.e.set()
    def drain(s): s.e.wait(30)
    def stop(s): pass
k=K(); st=load_tts('tts-supertonic-3',player=k,num_threads=2,language='en'); p=load_tts('tts-piper-amy',player=k,num_threads=2)
m={n:load_stt(n,language='en') for n in('stt-whisper-base','stt-moonshine-tiny-en')}; rng=np.random.default_rng(0)
for word in ('Yes.','No.','Stop.','Yes, go ahead.'):
    for name,v,sid in (('amy',p,0),('s0',st,0),('s3',st,3),('s6',st,6),('s8',st,8)):
        v.sid=sid; v.speak(word); x=np.concatenate(k.c); x=np.interp(np.arange(0,len(x),k.r/16000),np.arange(len(x)),x)*.6
        x=np.concatenate([np.zeros(6000),x,np.zeros(16000)]); x=(x+rng.normal(0,.0008,len(x))).astype(np.float32)
        print(word,name,[q.transcribe(x,16000) for q in m.values()],flush=True)
