"""Claude has the screen tools, and remembers the conversation after a restart of the app."""
import sys,time,threading,pathlib,tempfile
sys.path.insert(0,'D:/Projects/jumplite-voice/engine')
from brain import Claude
f=pathlib.Path(tempfile.mkdtemp(dir='D:/ClaudeTemp'))/'c.txt'; asked=[]
def go(c,t):
    s=time.time(); out=[]; cmds=[]
    r=c.run(t,lambda k,d:(out.append(d['text']) if k=='delta' else cmds.append((k,d.get('label'),d.get('ok'),d.get('error')))),lambda n,v,r:(asked.append(n),'allow' if n.endswith('localdive__status') else 'deny')[1],threading.Event())
    print('%.1fs'%(time.time()-s),r,''.join(out),cmds,flush=True); return ''.join(out) if r['ok'] else ''
if len(sys.argv)<2:
  c=Claude(f); go(c,'My favourite colour is teal. Call the localdive status tool once and tell me the localdive version.'); print('asked',asked); c.close()
  c=Claude(f); print('PASS' if 'teal' in go(c,'Which colour did I say I like?').lower() else 'FAIL','remembers after a restart'); c.close()
f.write_text('00000000-0000-4000-8000-000000000000'); c=Claude(f); print('PASS' if go(c,'Say hello.') else 'FAIL','lost conversation starts fresh'); c.close()
