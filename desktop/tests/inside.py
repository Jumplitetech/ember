"""Where the time goes inside the running app: voice alone, with the window, with the microphone. No Claude."""
import sys,time,threading,tempfile,pathlib,os
sys.argv=['talk.py','none']; src=open('D:/Projects/jumplite-voice/tests/talk.py',encoding='utf-8').read().split('ev=a._event')[0]
exec(src)
a.claude.start=lambda:None
import faulthandler
play=[]
def one(tag):
    s=a.session._speaker; h=heard[0]; t=time.time(); first=[0]
    def w():
        while not first[0]:
            if heard[0]-h>.01: first[0]=time.time()-t
            time.sleep(.01)
    threading.Thread(target=w,daemon=True).start(); c=time.process_time(); s.speak('I need your OK on the screen: Ping this computer.'); log(tag,'first %.2f total %.2f, processor %.1f s'%(first[0],time.time()-t,time.process_time()-c)); first[0]=1
def script():
    while not a.session._speaker: time.sleep(.1)
    time.sleep(1); one('window, microphone off'); one('again')
    a.listen(True); time.sleep(3); c=time.process_time(); time.sleep(3); log('idle listening uses %.0f%% of one core'%((time.process_time()-c)/3*100)); one('microphone on')
    a.listen(False); time.sleep(1); c=time.process_time(); time.sleep(3); log('idle, not listening uses %.0f%%'%((time.process_time()-c)/3*100))
    os._exit(0)
a.start(); threading.Thread(target=script,daemon=True).start(); threading.Timer(60,lambda:os._exit(3)).start(); q.exec()
