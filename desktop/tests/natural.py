"""The natural voice and the new ears, without sound: backup while it loads, words, speed, stop, a crash, and no helper left behind."""
import pathlib,re,subprocess,sys,threading,time
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(HERE.parent/'engine'))
import voice as V, natural as N
bad=0
def ok(name,v,note=''):
    global bad; bad+=not v; print('PASS' if v else 'FAIL',name,note,flush=True)
class Keep:
    def begin(s): s.c=[]; s.r=set(); s.t=time.time(); s.first=0; s.e=threading.Event()
    def enqueue(s,x,r): s.first=s.first or time.time()-s.t; s.c.append(np.asarray(x)); s.r.add(r)
    def drain(s): s.e.wait(40)
    def end(s): s.e.set()
    def stop(s): s.e.set()
ears=N.load_ears(.6); ok('Parakeet loads',ears is not None)
def heard(k): x=np.concatenate(k.c); return ears.transcribe(np.interp(np.arange(0,len(x),1.5),np.arange(len(x)),x).astype(np.float32),16000)
words=lambda t: re.findall(r'\w+',t.lower())
k=Keep(); v=V.load('serena',k); h=V.HELPER_VOICE
v.speak('Good morning. I can hear you.'); ok('the backup speaks while the voice loads',not h.ready and words(heard(k))==words('Good morning I can hear you'),heard(k)); ok('at one sound rate',k.r=={24000})
t=time.time()
while not h.ready and time.time()-t<60: time.sleep(.2)
ok('the natural voice gets ready',h.ready,'%.0f s'%(time.time()-t))
for line in ('You have three meetings tomorrow.','JumpLite Tech helps the community with technology.','Your video is in the projects folder.'):
    v.speak(line); ok('says it right, first sound %.2f s'%k.first,words(heard(k))==words(line) and k.first<1.5,heard(k))
v.speak(iter(['First sentence.','Second sentence.'])); ok('two sentences in a row',words(heard(k))==words('First sentence second sentence'),heard(k))
long='This is a very long sentence that keeps going so that there is enough time to stop it. '*4
w=threading.Thread(target=v.speak,args=(long,)); w.start(); time.sleep(1.2); t=time.time(); v.stop(); w.join(5); v._worker.join(5); ok('stop ends it at once',time.time()-t<1.5 and h.ready,'%.2f s'%(time.time()-t))
v.speak('I am back.'); ok('speaks again after stop',words(heard(k))==words('I am back') ,heard(k))
h._process.kill(); h._process.wait(); v.speak('The backup says this.'); ok('after a crash the backup speaks',words(heard(k))==words('The backup says this'),heard(k))
h._began=-1e9; h.start(); pid=h._process.pid
child="import sys;sys.path.insert(0,r'%s');import natural as N,os;h=N.Helper();h.start();print(h._process.pid,flush=True);os._exit(1)"%(HERE.parent/'engine')
left=subprocess.run([sys.executable,'-c',child],capture_output=True,text=True).stdout.split()[-1]; time.sleep(1)
ok('a crash of Ember leaves no helper',left not in subprocess.run(['tasklist','/FI','PID eq '+left],capture_output=True,text=True).stdout)
h.close(); time.sleep(.5); ok('closing ends the helper',h._process.poll() is not None)
print('ALL PASSED' if not bad else f'{bad} FAILED')
