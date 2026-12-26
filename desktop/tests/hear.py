"""Compares two speech models on the same recordings: words and time. python hear.py MODEL"""
import sys, time, wave, numpy as np
from localdive.voice.stt import load_stt
def read(p):
    w=wave.open(p); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,w.getnchannels())[:,0]/32768
    n=int(len(a)*16000/w.getframerate()); return np.interp(np.linspace(0,len(a)-1,n),np.arange(len(a)),a).astype(np.float32)
s=load_stt(sys.argv[1],language='en',partial_interval=0.6)
rng=np.random.default_rng(1)
for p in ['D:/Projects/refs/personaplex/assets/test/input_assistant.wav','D:/Projects/refs/personaplex/assets/test/input_service.wav']:
    a=read(p)[:16000*20]
    for name,x in (('clean',a),('noisy',a+rng.normal(0,abs(a).std()*0.3,len(a)).astype(np.float32))):
        t=time.time(); text=s.transcribe(x,16000); print(sys.argv[1],p[-14:-4],name,'%.1fs of audio in %.2fs'%(len(x)/16000,time.time()-t),'|',text)
