"""Speed and clearness of Ember's voices: time to the first sound, and what Whisper hears. No sound is played."""
import sys,time,threading,numpy as np
sys.path.insert(0,'D:/Projects/jumplite-voice/engine')
import voice as V
from localdive.voice.stt import load_stt
class Keep:
    def begin(s): s.c=[]; s.t=time.time(); s.first=0; s.e=threading.Event()
    def enqueue(s,x,r): s.first=s.first or time.time()-s.t; s.c.append(x); s.r=r
    def drain(s): s.e.wait(30)
    def end(s): s.e.set()
    def stop(s): pass
stt=load_stt('stt-whisper-base',language='en',partial_interval=.6)
from itertools import product
lines=["Hi, I'm Ember. You can hear me.","Your video about strong passwords is ready, and it is in the projects folder.","You have three meetings on Friday, the first one at 9:30 AM."]
for w in V.VOICES:
    k=Keep(); v=V.load(w,k); v.speak('Ready.')
    if w=='natural' and len(sys.argv)>1: sids=range(10)
    else: sids=[v.sid]
    for sid,l in product(sids,lines[:1] if len(sids)>1 else lines):
        v.sid=sid; v.speak(l); x=np.concatenate(k.c); y=np.interp(np.arange(0,len(x),k.r/16000),np.arange(len(x)),x).astype(np.float32)
        f=np.abs(np.fft.rfft(x*np.hanning(len(x)))); ac=np.correlate(x[k.r//2:k.r//2+4096],x[k.r//2:k.r//2+4096],'full')[4095:]; lo,hi=k.r//320,k.r//75
        print(w,sid,'first %.2fs'%k.first,'audio %.1fs'%(len(x)/k.r),'peak %.2f rms %.3f'%(abs(x).max(),np.sqrt((x**2).mean())),'pitch~%d'%(k.r/(lo+ac[lo:hi].argmax())),'|',stt.transcribe(y,16000),flush=True)
