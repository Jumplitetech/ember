# Talks to Claude Code the way the app will: one lasting process, approvals answered by us (all refused here).
import subprocess,json,time,os,sys,threading
env={k:v for k,v in os.environ.items() if not k.startswith('CLAUDE') and k!='CLAUDECODE'}
args=[os.path.expanduser('~/.local/bin/claude.exe'),'-p','--verbose','--input-format','stream-json','--output-format','stream-json','--include-partial-messages','--permission-prompt-tool','stdio','--permission-mode','default','--no-session-persistence']+sys.argv[1:]
t=time.time()
p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',cwd='D:/Cerebro2',env=env)
threading.Timer(75,p.kill).start()
def send(o): p.stdin.write(json.dumps(o)+'\n'); p.stdin.flush()
msgs=['Say hello in one short sentence.','Run this exact shell command: mkdir D:/Projects/jumplite-voice/tools/probe_dir']
def say(m): send({'type':'user','message':{'role':'user','content':m}}); print('%.1f >>'%(time.time()-t),m)
say(msgs.pop(0))
for l in p.stdout:
    try: o=json.loads(l)
    except Exception: print('RAW',l[:200]); continue
    k=o.get('type'); s=json.dumps(o)
    if k=='stream_event':
        e=o['event']; 
        if e['type']=='content_block_delta' and e['delta'].get('type')=='text_delta': print('%.1f d'%(time.time()-t),repr(e['delta']['text'][:60]))
        continue
    if k=='system' and o.get('subtype')=='init': print('%.1f init'%(time.time()-t),o['model'],o['permissionMode'],len(o['tools']),'tools',[ (m['name'],m['status']) for m in o['mcp_servers']][:4]); continue
    print('%.1f %s'%(time.time()-t,k),s[:900] if k in('control_request','result') else s[:260])
    if k=='control_request': send({'type':'control_response','response':{'subtype':'success','request_id':o['request_id'],'response':{'behavior':'deny','message':'Probe only'}}})
    if k=='result':
        if msgs: say(msgs.pop(0))
        else: break
p.kill()
