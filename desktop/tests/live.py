"""The whole app with the real microphone and speaker open together, which is how a person uses it. Claude is not
asked anything. Ember greets and says one line aloud."""
import sys,time,threading,tempfile,pathlib,os,shutil
sys.path.insert(0,'D:/Projects/jumplite-voice/engine')
import logging; logging.basicConfig(level=logging.WARNING)
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer,Qt
import app as A,voice as V
T=time.time(); L=lambda *a:print('%5.1f'%(time.time()-T),*a,flush=True)
class NoClaude:
    session=''; model='best'; switch=A.Autonomy(pathlib.Path(tempfile.mkdtemp(dir='D:/ClaudeTemp')))
    def start(s):pass
    def close(s):pass
data=pathlib.Path(tempfile.mkdtemp(dir='D:/ClaudeTemp')); q=QApplication(sys.argv); a=A.App(claude=NoClaude(),data=data,hotkeys=False)
a.window.setAttribute(Qt.WA_ShowWithoutActivating); a.window.move(-4000,40)
mic=[]; d0=V.SteadyMicrophone._data
def d(s,x): mic.append(time.time()); d0(s,x)
V.SteadyMicrophone._data=d
loud=[]; e0=a._event; stopped=[]
def ev(k,x):
    e0(k,x)
    if k=='response.audio.stopped': stopped.append(time.time())
    if k in('hint','notice','response.audio.started','response.audio.stopped'): L(k,x.get('text') or x.get('message') or x.get('reason',''))
a._event=ev
a._warmed=0
def step():
    p=a.session._speaker._player if a.session._speaker else None; t=time.time()-T
    if p and not a._warmed and not a.session._muted is False: a._warmed=1; w=p._on_play; p._on_play=lambda b,r:(loud.append((time.time(),float(abs(b).max()))),w(b,r)); L('Start talking'); a.on_message({'type':'control','action':'start'})
    if a._warmed==1 and len(stopped)==1 and mic and time.time()-mic[-1]<.5: a._warmed=2; a.session.say('Now I am listening and speaking at the same time.')
    if (a._warmed==2 and len(stopped)==2) or t>70:
        now=time.time(); s=[x for x,l in loud if l>.05 and x>stopped[0]] if len(stopped)>1 else []
        L('PASS' if s else 'FAIL','Ember speaks on',p.playing_on); L('PASS' if s and sum(s[0]<x<s[-1] for x in mic)>20 else 'FAIL','the microphone hears during that')
        timer.stop(); a.close()
timer=QTimer(); timer.timeout.connect(step); timer.start(100); a.start(); threading.Timer(80,lambda:os._exit(3)).start(); q.exec(); L('closed'); shutil.rmtree(data,ignore_errors=True); os._exit(0)
