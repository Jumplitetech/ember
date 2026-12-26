# Measures the microphone on every Windows audio system. Keeps nothing.
import sounddevice as sd, numpy as np
for i,d in enumerate(sd.query_devices()):
    if d['max_input_channels']<1: continue
    api=sd.query_hostapis(d['hostapi'])['name']
    if 'WDM' in api: continue
    for rate in (16000,int(d['default_samplerate'])):
        try:
            a=sd.rec(int(rate*1.0),samplerate=rate,channels=1,dtype='float32',device=i); sd.wait()
            print(i,api,d['name'][:30],rate,'rms %.6f peak %.5f zeros %.0f%%'%(np.sqrt((a**2).mean()),abs(a).max(),100*(a==0).mean()))
        except Exception as e: print(i,api,d['name'][:30],rate,'FAIL',str(e)[:90])
