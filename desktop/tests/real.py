"""The real microphone, speaker and keys of this PC. Keeps no recording. Ember says two lines aloud."""
import sys,time,threading,numpy as np
sys.path.insert(0,'D:/Projects/jumplite-voice/engine')
import app as A
import voice as V
from localdive.hotkeys import GlobalHotkeys
ins,outs=A.devices('input'),A.devices('output'); print(ins,outs)
for name in ['']+ins:
    lv=[]; m=V.SteadyMicrophone(lambda b:lv.append(float(np.sqrt((b**2).mean()))),name); m.open(); t=time.time()
    while len(lv)<60 and time.time()-t<9: time.sleep(.1)
    m.close()
    print('PASS' if len(lv)>35 and max(lv)>0 else 'FAIL','microphone',name or 'default',len(lv),'blocks, loudness %.5f to %.5f'%(min(lv or [0]),max(lv or [0])))
import subprocess,datetime
from collections import Counter
ps=subprocess.Popen(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','D:/Projects/jumplite-voice/tools/meter.ps1','20'],stdout=subprocess.PIPE,text=True); ps.stdout.readline()
got=[]                                       # Ember at normal loudness, with the microphone open, against what Windows says reaches the speaker
m=V.SteadyMicrophone(lambda b:None,''); m.open()
p=V.SteadyPlayer('',lambda b,r:got.append((datetime.datetime.now(),float(abs(b).max())))); v=V.Voice('ember',p)
time.sleep(.5); print('ways',p.ways()); v.warm(); v.speak(A.TEST); time.sleep(.6); v.speak('Tell me what you need, and I will get it done.'); out=ps.communicate()[0]; m.close(); p.close()
day=datetime.date.today(); rows=[l.split() for l in out.split('\n') if len(l.split())==2]
lv=np.array([float(x[1].replace(',','.')) for x in rows]); at=[datetime.datetime.combine(day,datetime.datetime.strptime(x[0],'%H:%M:%S.%f').time()) for x in rows]
def played(t,lag): return max([q for w,q in got if 0<=(t-w).total_seconds()-lag<.13] or [0])
best=max((np.corrcoef(lv,[played(t,l) for t in at])[0,1],l) for l in np.arange(-.1,.5,.05))
on=np.array([played(t,best[1])>.05 for t in at]); print('PASS' if lv[on].mean()>.03 and best[0]>.5 else 'FAIL','Ember reaches',p.playing_on,'| loudness while speaking %.3f, otherwise %.3f, agreement %.2f'%(lv[on].mean(),lv[~on].mean(),best[0]))
h=GlobalHotkeys(ptt=A.KEYS['talk'],textbox=A.KEYS['show'],on_ptt_press=print,on_textbox=print); print('keys',h.start(),h.active); h.stop()
