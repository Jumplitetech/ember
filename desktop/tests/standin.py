"""Claude is away: the real local model takes over. The screen is made up, so nothing is clicked. python standin.py"""
import pathlib,sys,tempfile,threading,time
H=pathlib.Path(__file__).resolve().parent; sys.path=[str(H.parent/'engine')]+[p for p in sys.path if pathlib.Path(p or '.').resolve()!=H]
import brain,local_tools as T
bad=0
def ok(n,v):
    global bad; bad+=not v; print('PASS' if v else 'FAIL',n,flush=True)
for t,w in {'Give me the lyrics of Imagine by John Lennon':'Imagine by John Lennon','Ember, can you show me the lyrics to Despacito, please?':'Despacito','What do the lyrics of Imagine mean?':'','Write lyrics for a song about summer':'','Give me the lyrics for a song about summer':''}.items(): ok(f'lyrics: {t}',T.lyrics_of(t)==w)
for t in ("You've hit your limit · resets 3pm",'Claude usage limit reached','API Error: Connection error.','Not logged in · Please run /login'): ok('away: '+t,brain.AWAY.search(t))
ok('a refusal is not away',not brain.AWAY.search("I can't help with that request."))
did=[]; T.run=lambda tool,v,c:(did.append((tool,v)),{'ok':True})[1]
c=brain.Claude(pathlib.Path(tempfile.mkdtemp())/'c.txt'); away=[True]
def claude(text,emit,ask,cancelled):
    if away[0]: raise brain.BrainError("You've hit your limit · resets 3pm")
    emit('delta',{'text':'Hello.'}); return {'ok':True,'code':'done'}
c._claude=claude
def go(text,answer='allow'):
    out,asked=[],[]; t=time.time(); did.clear()
    r=c.run(text,lambda k,d:out.append(d['text']) if k=='delta' else None,lambda n,v,q:(asked.append(n),answer)[1],threading.Event())
    print('   %.0fs'%(time.time()-t),''.join(out),did,flush=True); return r,''.join(out),asked
r,o,a=go('Search the web for the weather in Santa Clarita.'); ok('says that it switched','I switched to Qwen 4B' in o); ok('asks first when autonomy is off',a and a[0].endswith('open')); ok('uses localdive',did and 'google.com' in did[0][1]['what'])
r,o,a=go('Open Notepad.','deny'); ok('a no is a no, and is said',a and not did and o.endswith('You said no, so I did not do that.'))
c.switch.switch(True,300,'test'); r,o,a=go('Open the program Calculator.'); ok('autonomy on: works without asking',did and not a)
T.run=lambda *x:{'ok':False,'error':'not found'}; r,o,a=go('Open the program Paint.'); ok('a failed step is said','the last step was not done' in o)
st=c._local_step({'name':'type_text','arguments':{'text':'/autonomy on'}},lambda *x:None,None,threading.Event()); ok('cannot touch the switch','only the person' in st['content'])
T.run=lambda tool,v,c:(did.append((tool,v)),{'ok':True})[1]
away[0]=False; r,o,a=go('Hello'); ok('says when Claude is back','Claude is back' in o)
def says(*parts,tool=False):
    def f(text,emit,ask,cancelled):
        if tool: emit('command',{'id':'1'})
        for p in parts: emit('delta',{'text':p})
        return {'ok':True,'code':'done'}
    c._claude=f
says("I can\u2019t write out the full lyrics, ",'they are under copyright. It is about peace and harmony.'); r,o,a=go('Write out the words of the song Imagine here.'); ok('declined: switches at once and says so','Claude declined this, so I switched to Qwen 4B' in o); ok('Qwen opens the lyrics and quotes none',did and 'lyrics' in did[0][1]['what'].lower() and 'screen' in o.lower() and 'heaven' not in o.lower() and 'borders' not in o.lower())
for name,parts,tool in (('marked final',("I can't help with that.",'\n[fi','nal]'),False),('illegal',("I can't help with that, it is illegal.",),False),('confidentiality',("I can't share that before you sign the Confidentiality Acknowledgment.",),False),('after real work',("I can't do more here, the file is missing.",),True),('normal answer',('Penguins cannot fly, but they swim well.',),False)):
    says(*parts,tool=tool); r,o,a=go('x'); ok('stays with Claude: '+name,'switched' not in o and '[fi' not in o)
c._claude=lambda t,e,*x:(e('delta',{'text':'See [f'}),{'ok':True})[1]; r,o,a=go('x'); ok('other text is kept',o=='See [f')
print('FAILED' if bad else 'ALL PASSED',bad); print((c.switch.folder/'autonomy-log.md').read_text()); sys.exit(bool(bad))
