"""Which outputs and inputs take sound right now. Plays silence only."""
import sys, time, threading, numpy as np, sounddevice as sd
apis=[a['name'] for a in sd.query_hostapis()]
want=sys.argv[1] if len(sys.argv)>1 else ''
for i,d in enumerate(sd.query_devices()):
    if want.lower() not in d['name'].lower() or 'WDM' in apis[d['hostapi']]: continue
    for kind in ('output','input'):
        if not d['max_%s_channels'%kind]: continue
        n=[0]; pk=[0.]
        r=int(d['default_samplerate'])
        try:
            if kind=='output':
                def cb(o,f,t,s): o[:]=0; n[0]+=1
                st=sd.OutputStream(device=i,samplerate=r,channels=min(2,d['max_output_channels']),callback=cb)
            else:
                def cb(x,f,t,s): n[0]+=1; pk[0]=max(pk[0],float(np.abs(x).max()))
                st=sd.InputStream(device=i,samplerate=r,channels=1,callback=cb)
            t=time.time(); st.start(); time.sleep(1.2); 
            print('%-3d %-6s %-20s %-55s calls=%d peak=%.4f'%(i,kind,apis[d['hostapi']],d['name'][:55],n[0],pk[0]),flush=True)
            th=threading.Thread(target=st.abort,daemon=True); th.start(); th.join(2)
        except Exception as e: print(i,kind,apis[d['hostapi']],d['name'][:50],'ERR',str(e)[:90],flush=True)
import os; os._exit(0)
