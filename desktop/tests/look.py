"""Opens the real window with made-up entries, without microphone or Claude, and saves pictures of it."""
import sys, time, tempfile, pathlib
sys.path.insert(0,'D:/Projects/jumplite-voice/engine')
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
import logging; logging.basicConfig(level=logging.INFO)
import app as A
out=pathlib.Path('D:/Projects/jumplite-voice/tests/out'); out.mkdir(exist_ok=True)
q=QApplication(sys.argv); a=A.App(data=pathlib.Path(tempfile.mkdtemp(dir='D:/ClaudeTemp')),hotkeys=False)
a.session.start=lambda:None; a._warm=lambda:None; a.keys={'push_to_talk':'ctrl+alt+j'}
from PySide6.QtCore import Qt; a.window.setAttribute(Qt.WA_ShowWithoutActivating); a.window.move(40,40); a.start(); a.session._thread=None
now=time.time()
def shot(name): a.window.grab().save(str(out/name))
def fill():
    e=lambda i,who,text,**k:a._meta(entry={'id':i,'who':who,'at':now,'text':text,'status':'completed',**k})
    e('1','you','Open Notepad and type hello team',by='voice',status='sent')
    e('2','assistant','Opened Notepad. Typed hello team.',actions=[{'id':'a','label':'Open Notepad','detail':'','kind':'','state':'done'},{'id':'b','label':'Type “hello team”','detail':'hello team','kind':'','state':'done'}])
    e('3','you','Make a short video about strong passwords',by='text',status='sent')
    e('4','assistant','I will start with the script and the pictures.',status='working',actions=[{'id':'c','label':'Use the make-video skill','detail':'','kind':'','state':'done'},{'id':'d','label':'Set up the project folder','detail':'','kind':'','state':'running'}])
    e('5','you','And open the folder when it is ready',by='voice',status='queued')
    a._meta(state={'listening':True,'acting':True,'mic_muted':False},partial='what is the weath')
    a._meta(question={'response_id':'r','prompt':'Set up the project folder','options':['Allow',"Don't allow"],'detail':'python new_video.py passwords ai-ad','voice':False})
    for w in ('you','assistant'): a.bridge.emit_json({'type':'audio','who':w,'rms':0.05})
page=a.window.view.page(); tries=[0]; bad=[]
def js(code,then): page.runJavaScript(code,0,then)
def expect(what,code):
    def got(r):
        print(('ok   ' if r else 'FAIL ')+what,flush=True)
        if not r: bad.append(what)
    js(code,got)
def sound(): [a.bridge.emit_json({'type':'audio','who':w,'rms':0.06}) for w in ('you','assistant')]
OVER="document.documentElement.scrollWidth<=innerWidth"
STEPS=[(800,lambda:(shot('1_empty.png'),expect('the box to type in is there',"!!document.querySelector('textarea,input[type=text]')"))),
 (300,fill),(900,sound),(150,lambda:(shot('2_working.png'),expect('the entries are shown',"document.body.innerText.includes('Typed hello team')"))),
 (300,lambda:a.window.resize(430,720)),(1000,lambda:(shot('3_narrow.png'),expect('nothing sticks out of the narrow window',OVER))),
 (300,lambda:a.window.resize(1120,780)),(300,lambda:js("[...document.querySelectorAll('button')].find(b=>b.innerText.trim()=='Settings').click()",lambda r:None)),
 (900,lambda:(shot('4_settings.png'),expect('nothing sticks out with settings open',OVER))),(500,q.quit)]
def step():
    if STEPS: wait,do=STEPS.pop(0); QTimer.singleShot(wait,lambda:(do(),step()))
def ready(r):
    if r: return step()
    tries[0]+=1
    if tries[0]>150: print('FAIL the window stayed empty',flush=True); bad.append('empty'); return q.quit()
    QTimer.singleShot(200,look)
def look(): js("!!document.body&&document.body.innerText.length>40",ready)
QTimer.singleShot(500,look)
q.exec(); print('ALL PASSED' if not bad else 'FAILED: '+', '.join(bad)); sys.exit(bool(bad))
