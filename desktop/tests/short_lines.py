"""How often short spoken replies come out wrong: each line made by the natural voice, judged by Whisper and Parakeet, the backup voice as the yardstick. python short_lines.py serena|ember"""
import pathlib,re,sys,threading,time
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(HERE.parent/'engine'))
import voice as V, natural as N
class Keep:
    def begin(s): s.c=[]; s.r=24000; s.t=time.time(); s.first=0; s.e=threading.Event()
    def enqueue(s,x,r): s.first=s.first or time.time()-s.t; s.c.append(np.asarray(x)); s.r=r
    def drain(s): s.e.wait(40)
    def end(s): s.e.set()
    def stop(s): s.e.set()
LINES=['Done.','Okay.','Yes, it is ready.','One moment.','Let me look.','Okay, give me a second.','I am here.','First sentence.','Second sentence.','The first one is open.','You have no meetings today.','I sent it.','It is saved.','Do you want me to open it?','I need your OK.','Notepad is open.','It is Friday.','Nothing new.','That did not work.','Good evening.','Sure.','All done.','I found two files.','The folder is open.','No, not yet.','That worked.','Your video is ready.','I stopped.','Try again later.','Thank you.']
from localdive.voice import models
from localdive.voice.stt import SherpaSTT, build_recognizer
own=N.load_ears(.6); i=models.get('stt-whisper-base'); ears=SherpaSTT(build_recognizer(i,models.ensure_model(i.key),num_threads=4),partial_interval=.6)
words=lambda t: re.findall(r'\w+',t.lower().replace('okay','ok'))
def run(name,v,k):
    bad=[]; first=[]
    for line in LINES:
        v.speak(line); first.append(k.first); x=np.concatenate(k.c); z=np.pad(np.interp(np.arange(0,len(x),k.r/16000),np.arange(len(x)),x).astype(np.float32),8000); y,p=ears.transcribe(z,16000),own.transcribe(z,16000)
        if words(y)!=words(line) or words(p)!=words(line): bad.append((line,y,p))
    print(name,len(bad),'of',len(LINES),'heard differently, first sound middle %.2f worst %.2f s'%(sorted(first)[len(first)//2],max(first)),bad,flush=True)
which=sys.argv[1]; k=Keep(); v=V.load(which,k); h=V.HELPER_VOICE; t=time.time()
while which=='serena' and not h.ready and time.time()-t<60: time.sleep(.2)
run(which,v,k); h.close()
