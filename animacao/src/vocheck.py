import glob,subprocess,numpy as np,sherpa_onnx,json,os
d='asr/m';g=lambda k:sorted(glob.glob(f'{d}/*{k}*'))[-1]
R=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=g('encoder.int8'),decoder=g('decoder.int8'),tokens=g('tokens'),language='pt',num_threads=4)
O={}
for f in sorted(glob.glob('vo/*.mp3')):
    n=os.path.basename(f)[:-4]
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32)
    e=np.array([np.sqrt((x[i:i+480]**2).mean()) for i in range(0,len(x)-480,480)]);k=np.nonzero(e>e.max()*.04)[0];a,b=max(k[0]-3,0)*480,min((k[-1]+10)*480,len(x));x=x[a:b].copy();x[-960:]*=np.linspace(1,0,960)
    rms=np.sqrt((x**2).mean());np.save(f'vo/{n}.npy',x);O[n]=len(x)/48000
    y=np.interp(np.arange(0,len(x),3),np.arange(len(x)),x).astype(np.float32);s=R.create_stream();s.accept_waveform(16000,np.r_[np.zeros(4000,np.float32),y,np.zeros(8000,np.float32)]);R.decode_stream(s)
    print(f'{n:8s} {len(x)/48000:.2f}s rms {rms:.3f} pk {abs(x).max():.2f}',s.result.text,flush=True)
json.dump(O,open('vo/dur.json','w'))
