"""Finds which order and sound system the headset copes with. Silence only, everything is closed properly.
python wake.py SYSTEM out-in|in-out ROUNDS"""
import sys,time,threading,sounddevice as sd,os
system,order,rounds=sys.argv[1].replace('_',' '),sys.argv[2],int(sys.argv[3])
api=[a['name'] for a in sd.query_hostapis()]
f=lambda k:next(i for i,d in enumerate(sd.query_devices()) if d['max_%s_channels'%k] and api[d['hostapi']]==system and d['name'].startswith('Headset'))
ex={'extra_settings':sd.WasapiSettings(auto_convert=True)} if 'WASAPI' in system else {}
threading.Timer(28,lambda:(print('   still blocked after 28 s'),sys.stdout.flush(),os._exit(1))).start()
for r in range(rounds):
    row=[]; S=[]
    for k in (('output','input') if order=='out-in' else ('input','output')):
        c=[]; t=time.time()
        def cb(b,n,tm,s,k=k,c=c):
            if k=='output': b[:]=0
            c.append(time.time())
        s=(sd.OutputStream if k=='output' else sd.InputStream)(device=f(k),samplerate=22050 if k=='output' else 16000,channels=1,callback=cb,**ex); s.start(); o=time.time()-t
        while not c and time.time()-t<6: time.sleep(.01)
        row.append('%s open %.2f first sound %s'%(k,o,'%.2f'%(c[0]-t) if c else 'NEVER')); S.append((s,c))
    n=[len(c) for s,c in S]; time.sleep(1); row.append('running '+str([len(c)-m for (s,c),m in zip(S,n)]))
    t=time.time()
    for s,c in reversed(S): s.close()
    row.append('close %.2f'%(time.time()-t)); print('  ',system,order,'|',' | '.join(row),flush=True); time.sleep(.3)
os._exit(0)
